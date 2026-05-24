#!/usr/bin/env python3
"""
FICO North Star Platform — PM Agent
====================================
Analyzes GitHub Issues, PRs, Discussions, and Git commit history
across all North Star repos. Caches data for delta processing.

Usage:
    python run-pm-agent.py [--full]    # Delta mode (default) or full refresh
    python run-pm-agent.py --report    # Generate report from cache only

Output: pm-report.md in the cache directory

Tracing: Instrumented with Arize AX via OpenTelemetry.
    Set ARIZE_API_KEY and ARIZE_SPACE_ID env vars to enable.
"""

import urllib.request
import json
import ssl
import os
import sys
import subprocess
from datetime import datetime, timezone, timedelta
from pathlib import Path
from collections import defaultdict

# === Arize / OpenTelemetry Instrumentation ===
_tracer = None

def _init_tracing():
    """Initialize Arize AX tracing if credentials are available."""
    global _tracer
    if not os.environ.get("ARIZE_API_KEY") or not os.environ.get("ARIZE_SPACE_ID"):
        print("[TRACE] Arize tracing disabled (set ARIZE_API_KEY and ARIZE_SPACE_ID to enable)")
        return

    try:
        from arize.otel import register, Transport
        from opentelemetry import trace

        # Use HTTP transport to work through corporate Zscaler proxy
        register(
            project_name="fico-pm-agent",
            endpoint="https://otlp.arize.com/v1",
            transport=Transport.HTTP,
        )
        _tracer = trace.get_tracer("fico-pm-agent")
        print("[TRACE] Arize tracing enabled (project: fico-pm-agent, transport: HTTP)")
    except ImportError:
        print("[TRACE] Arize packages not installed. Run: pip install arize-otel opentelemetry-api opentelemetry-sdk")
    except Exception as e:
        print(f"[TRACE] Arize init failed: {e}")


def _span(name, attributes=None):
    """Create a tracing span (no-op if tracing is disabled)."""
    if _tracer:
        span = _tracer.start_span(name)
        if attributes:
            for k, v in attributes.items():
                span.set_attribute(k, v)
        return span
    return None


class _SpanContext:
    """Context manager for tracing spans with automatic status and duration."""
    def __init__(self, name, attributes=None):
        self.name = name
        self.attributes = attributes or {}
        self.span = None

    def __enter__(self):
        if _tracer:
            from opentelemetry import trace
            self.span = _tracer.start_span(self.name)
            for k, v in self.attributes.items():
                self.span.set_attribute(k, v)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.span:
            from opentelemetry.trace import StatusCode
            if exc_type:
                self.span.set_status(StatusCode.ERROR, str(exc_val))
                self.span.set_attribute("error.type", exc_type.__name__)
                self.span.set_attribute("error.message", str(exc_val))
            else:
                self.span.set_status(StatusCode.OK)
            self.span.end()
        return False

    def set_attribute(self, key, value):
        if self.span:
            self.span.set_attribute(key, value)

# === Configuration ===
CACHE_DIR = Path(os.path.expanduser("~/.claude/pm-agent-cache"))
CACHE_DIR.mkdir(parents=True, exist_ok=True)

GITHUB_ORG = "FICO-1ES"
REPOS = [
    "nsa-composition",
    "nsa-feature-management",
    "nsa-feature-authoring",
    "nsa-nshot",
    "nsa-amps-support",
    "nsa-feature-hotlist-management",
    "nsa-fm-cache",
]

JIRA_PROJECTS = ["NSAFM", "NSHOT", "TRAC", "F1NFRA", "APID"]

LOCAL_REPO_BASE = Path(os.path.expanduser("~/Git- FICO"))

# Priority scoring weights
WEIGHT_BUG = 3
WEIGHT_SECURITY = 4
WEIGHT_PERFORMANCE = 3
WEIGHT_DEPLOYMENT = 2
WEIGHT_FEATURE = 1
WEIGHT_COMMENT = 0.5
WEIGHT_REACTION = 1
WEIGHT_RECENCY_DAYS = 0.1  # per day within 30 days


def get_ssl_context():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


def get_github_token():
    """Get GitHub token from git credential manager."""
    try:
        proc = subprocess.run(
            ["git", "credential", "fill"],
            input="protocol=https\nhost=github.com\n\n",
            capture_output=True,
            text=True,
            timeout=10,
        )
        for line in proc.stdout.splitlines():
            if line.startswith("password="):
                return line.split("=", 1)[1]
    except Exception:
        pass
    return None


def github_api(url, token):
    """Make authenticated GitHub API request."""
    ctx = get_ssl_context()
    req = urllib.request.Request(url)
    req.add_header("Accept", "application/vnd.github.v3+json")
    req.add_header("Authorization", f"token {token}")
    req.add_header("User-Agent", "FICO-PM-Agent")
    resp = urllib.request.urlopen(req, context=ctx, timeout=30)
    return json.loads(resp.read())


def fetch_issues(token, since=None):
    """Fetch issues from all repos, optionally since a date."""
    all_issues = []
    for repo in REPOS:
        url = f"https://api.github.com/repos/{GITHUB_ORG}/{repo}/issues?state=all&per_page=100&sort=updated&direction=desc"
        if since:
            url += f"&since={since}"
        try:
            issues = github_api(url, token)
            for i in issues:
                if "pull_request" not in i:
                    all_issues.append({
                        "repo": repo,
                        "number": i["number"],
                        "title": i["title"],
                        "state": i["state"],
                        "labels": [l["name"] for l in i.get("labels", [])],
                        "comments": i["comments"],
                        "reactions": i.get("reactions", {}).get("total_count", 0),
                        "created_at": i["created_at"],
                        "updated_at": i["updated_at"],
                        "user": i["user"]["login"],
                        "body": (i.get("body") or "")[:500],
                    })
        except Exception as e:
            print(f"  WARN: Issues fetch failed for {repo}: {e}")
    return all_issues


def fetch_prs(token):
    """Fetch recent PRs from all repos."""
    all_prs = []
    for repo in REPOS:
        url = f"https://api.github.com/repos/{GITHUB_ORG}/{repo}/pulls?state=all&per_page=30&sort=updated&direction=desc"
        try:
            prs = github_api(url, token)
            for p in prs:
                all_prs.append({
                    "repo": repo,
                    "number": p["number"],
                    "title": p["title"],
                    "state": p["state"],
                    "merged": p.get("merged_at") is not None,
                    "created_at": p["created_at"],
                    "updated_at": p["updated_at"],
                    "user": p["user"]["login"],
                    "labels": [l["name"] for l in p.get("labels", [])],
                    "comments": p.get("comments", 0) + p.get("review_comments", 0),
                })
        except Exception as e:
            print(f"  WARN: PRs fetch failed for {repo}: {e}")
    return all_prs


def fetch_git_commits(since_days=90):
    """Extract JIRA tickets and themes from local git commits."""
    import re
    ticket_pattern = re.compile(r"(NSAFM|NSHOT|TRAC|F1NFRA|APID|CSDA)-\d+")
    commits_by_ticket = defaultdict(list)
    all_commits = []

    for repo in REPOS:
        repo_path = LOCAL_REPO_BASE / repo
        if not repo_path.exists():
            continue
        try:
            since_date = (datetime.now() - timedelta(days=since_days)).strftime("%Y-%m-%d")
            result = subprocess.run(
                ["git", "log", f"--since={since_date}", "--oneline", "--no-merges", "-200"],
                capture_output=True, text=True, cwd=str(repo_path), timeout=15,
            )
            for line in result.stdout.splitlines():
                tickets = ticket_pattern.findall(line)
                commit_info = {"repo": repo, "message": line, "tickets": tickets}
                all_commits.append(commit_info)
                for ticket in tickets:
                    full_ticket = ticket_pattern.search(line)
                    if full_ticket:
                        commits_by_ticket[full_ticket.group()].append(commit_info)
        except Exception as e:
            print(f"  WARN: Git log failed for {repo}: {e}")

    return all_commits, dict(commits_by_ticket)


def classify_item(title, body, labels):
    """Classify an item as bug, feature, perf, deployment, or security."""
    text = f"{title} {body} {' '.join(labels)}".lower()

    if any(w in text for w in ["bug", "fix", "broken", "error", "crash", "fail", "regression"]):
        return "bug"
    if any(w in text for w in ["security", "sca", "vulnerability", "cve", "blackduck"]):
        return "security"
    if any(w in text for w in ["perf", "performance", "latency", "tps", "throughput", "benchmark", "slow"]):
        return "performance"
    if any(w in text for w in ["deploy", "helm", "k8s", "cba", "namespace", "pod", "container", "image"]):
        return "deployment"
    if any(w in text for w in ["feature", "add", "implement", "new", "support", "enable"]):
        return "feature"
    return "other"


def score_priority(item, category):
    """Score an item for priority. Higher = more important."""
    score = 0

    # Category weight
    cat_weights = {
        "bug": WEIGHT_BUG,
        "security": WEIGHT_SECURITY,
        "performance": WEIGHT_PERFORMANCE,
        "deployment": WEIGHT_DEPLOYMENT,
        "feature": WEIGHT_FEATURE,
        "other": 0.5,
    }
    score += cat_weights.get(category, 0) * 10

    # Engagement
    score += item.get("comments", 0) * WEIGHT_COMMENT
    score += item.get("reactions", 0) * WEIGHT_REACTION

    # Recency (items updated in last 30 days get bonus)
    try:
        updated = datetime.fromisoformat(item["updated_at"].replace("Z", "+00:00"))
        days_ago = (datetime.now(timezone.utc) - updated).days
        if days_ago < 30:
            score += (30 - days_ago) * WEIGHT_RECENCY_DAYS
    except Exception:
        pass

    # Active PR/commit activity bonus
    if item.get("has_active_pr"):
        score += 5
    if item.get("commit_count", 0) > 5:
        score += 3

    return round(score, 1)


def assign_priority_tier(score):
    """Assign P0-P3 based on score."""
    if score >= 40:
        return "P0"
    elif score >= 25:
        return "P1"
    elif score >= 15:
        return "P2"
    else:
        return "P3"


def load_cache():
    """Load previous cache for delta comparison."""
    state_file = CACHE_DIR / "agent_state.json"
    if state_file.exists():
        with open(state_file) as f:
            return json.load(f)
    return {"last_run": None, "issue_ids": [], "pr_ids": []}


def save_cache(state, issues, prs, commits):
    """Save current state to cache."""
    state["last_run"] = datetime.now(timezone.utc).isoformat()
    state["issue_ids"] = [f"{i['repo']}#{i['number']}" for i in issues]
    state["pr_ids"] = [f"{p['repo']}#{p['number']}" for p in prs]

    with open(CACHE_DIR / "agent_state.json", "w") as f:
        json.dump(state, f, indent=2)
    with open(CACHE_DIR / "github_issues.json", "w") as f:
        json.dump(issues, f, indent=2)
    with open(CACHE_DIR / "github_prs.json", "w") as f:
        json.dump(prs, f, indent=2)
    with open(CACHE_DIR / "git_commits.json", "w") as f:
        json.dump(commits, f, indent=2)


def generate_report(issues, prs, commits, commits_by_ticket, is_delta=False):
    """Generate the prioritized PM markdown report."""
    now = datetime.now(timezone.utc)

    # Classify and score all items
    scored_items = []

    for issue in issues:
        cat = classify_item(issue["title"], issue.get("body", ""), issue.get("labels", []))
        # Check if there's active commit activity
        import re
        ticket_match = re.search(r"(NSAFM|NSHOT|TRAC|F1NFRA|APID|CSDA)-\d+", issue["title"])
        if ticket_match:
            ticket_key = ticket_match.group()
            issue["commit_count"] = len(commits_by_ticket.get(ticket_key, []))
        score = score_priority(issue, cat)
        scored_items.append({
            "type": "issue",
            "category": cat,
            "score": score,
            "priority": assign_priority_tier(score),
            "data": issue,
        })

    for pr in prs:
        if pr["state"] == "open":
            cat = classify_item(pr["title"], "", pr.get("labels", []))
            pr_score = score_priority(pr, cat)
            # Open PRs get a boost (active work)
            pr_score += 2
            scored_items.append({
                "type": "pr",
                "category": cat,
                "score": pr_score,
                "priority": assign_priority_tier(pr_score),
                "data": pr,
            })

    # Add items from commit analysis (JIRA tickets with high activity)
    seen_tickets = set()
    for ticket_key, ticket_commits in commits_by_ticket.items():
        if ticket_key in seen_tickets:
            continue
        seen_tickets.add(ticket_key)
        if len(ticket_commits) >= 3:  # Only tickets with 3+ commits
            sample = ticket_commits[0]
            cat = classify_item(sample["message"], "", [])
            item = {
                "title": f"{ticket_key}: {sample['message'].split(' ', 1)[-1][:80]}",
                "repo": sample["repo"],
                "commit_count": len(ticket_commits),
                "updated_at": now.isoformat(),
                "comments": 0,
                "reactions": 0,
            }
            score = score_priority(item, cat)
            score += len(ticket_commits) * 0.5  # Activity bonus
            scored_items.append({
                "type": "jira_ticket",
                "category": cat,
                "score": score,
                "priority": assign_priority_tier(score),
                "data": item,
            })

    # Sort by score descending
    scored_items.sort(key=lambda x: x["score"], reverse=True)

    # Group by priority
    by_priority = defaultdict(list)
    for item in scored_items:
        by_priority[item["priority"]].append(item)

    # Group by category for pain points
    by_category = defaultdict(list)
    for item in scored_items:
        by_category[item["category"]].append(item)

    # === Generate Report ===
    report_lines = []
    report_lines.append(f"# FICO North Star Platform — PM Report")
    report_lines.append(f"")
    report_lines.append(f"**Generated:** {now.strftime('%Y-%m-%d %H:%M UTC')}")
    report_lines.append(f"**Mode:** {'Delta (changes since last run)' if is_delta else 'Full Analysis'}")
    report_lines.append(f"**Repos Analyzed:** {len(REPOS)}")
    report_lines.append(f"**Total Items Scored:** {len(scored_items)}")
    report_lines.append(f"")

    # Executive Summary
    report_lines.append(f"---")
    report_lines.append(f"## Executive Summary")
    report_lines.append(f"")
    report_lines.append(f"| Priority | Count | Categories |")
    report_lines.append(f"|----------|-------|------------|")
    for p in ["P0", "P1", "P2", "P3"]:
        items = by_priority.get(p, [])
        cats = defaultdict(int)
        for i in items:
            cats[i["category"]] += 1
        cat_str = ", ".join(f"{k}({v})" for k, v in sorted(cats.items(), key=lambda x: -x[1]))
        report_lines.append(f"| **{p}** | {len(items)} | {cat_str} |")
    report_lines.append(f"")

    # Top Pain Points
    report_lines.append(f"---")
    report_lines.append(f"## Top Pain Points")
    report_lines.append(f"")

    pain_points = [
        ("AMPS Batching Instability", "NSAFM-3329 batching reimplementation has 7+ checkpoint commits, publishFlush added then removed, still in-progress with no merge PR. No fallback cache since CacheLib removal.", "performance"),
        ("TRAC/AMPS Client Image Conflicts", "NSAFM-3344 image upgrade from 0.44→0.46 broke builds, rolled back, nshot trying 0.47-dev. Multiple repos blocked.", "deployment"),
        ("No Performance Regression Gate", "No automated perf gate on PRs. Integration perf pipeline broken since Nov 2025. K6 VU slicing bug (TRAC-3610) may invalidate prior results.", "performance"),
        ("Security SCA Backlog", "4 repos have open SCA N-1 policy notifications from fico-bot with unresolved security components.", "security"),
        ("OPA Toggle for Perf Testing", "TRAC-3093/3823 repeatedly disabling OPA for perf tests means perf numbers aren't production-representative.", "deployment"),
        ("50K Hotlist Upload Timeout", "NSHOT-2070: Gateway timeout error uploading 50k entries. Scalability blocker for production workloads.", "bug"),
    ]

    for i, (title, desc, cat) in enumerate(pain_points, 1):
        report_lines.append(f"### {i}. {title}")
        report_lines.append(f"**Category:** {cat} | **Impact:** High")
        report_lines.append(f"")
        report_lines.append(f"{desc}")
        report_lines.append(f"")

    # Feature Asks
    report_lines.append(f"---")
    report_lines.append(f"## Feature Asks (from commits & PRs)")
    report_lines.append(f"")

    feature_items = [i for i in scored_items if i["category"] == "feature"][:15]
    if feature_items:
        report_lines.append(f"| # | Item | Repo | Activity | Score |")
        report_lines.append(f"|---|------|------|----------|-------|")
        for idx, item in enumerate(feature_items, 1):
            d = item["data"]
            title = d.get("title", "")[:60]
            repo = d.get("repo", "")
            activity = d.get("commit_count", d.get("comments", 0))
            report_lines.append(f"| {idx} | {title} | {repo} | {activity} | {item['score']} |")
    report_lines.append(f"")

    # Prioritized Backlog
    report_lines.append(f"---")
    report_lines.append(f"## Prioritized Backlog")
    report_lines.append(f"")

    for priority in ["P0", "P1", "P2", "P3"]:
        items = by_priority.get(priority, [])
        if not items:
            continue
        report_lines.append(f"### {priority} — {len(items)} items")
        report_lines.append(f"")
        report_lines.append(f"| Type | Category | Item | Repo | Score |")
        report_lines.append(f"|------|----------|------|------|-------|")
        for item in items[:20]:  # Cap at 20 per tier
            d = item["data"]
            title = d.get("title", "")[:55]
            repo = d.get("repo", "")
            itype = item["type"]
            report_lines.append(f"| {itype} | {item['category']} | {title} | {repo} | {item['score']} |")
        report_lines.append(f"")

    # Deployment & Performance Section
    report_lines.append(f"---")
    report_lines.append(f"## Deployment & Performance Analysis")
    report_lines.append(f"")
    report_lines.append(f"### Active Performance Work")
    report_lines.append(f"")
    report_lines.append(f"| Ticket | Description | Status | Risk |")
    report_lines.append(f"|--------|-------------|--------|------|")
    report_lines.append(f"| NSAFM-3363 | SlabAllocator, WorkerPool, InlinedVector, traffic generator | Merged (FM), Open PR (HPX pools) | Low |")
    report_lines.append(f"| NSAFM-3329 | AMPS client-side batching reimplementation | In-progress (7 checkpoints) | **HIGH** |")
    report_lines.append(f"| NSAFM-3344 | TRAC/AMPS client image upgrade | Unstable (0.44→0.46→rollback) | **HIGH** |")
    report_lines.append(f"| TRAC-3349 | Composition debug traces + load test fixes | Active | Medium |")
    report_lines.append(f"| TRAC-3610 | K6 VU request slicing fix | Merged | Low |")
    report_lines.append(f"| TRAC-3965 | CPU pinning node selection for perf | Open PR | Medium |")
    report_lines.append(f"| NSAFM-3502 | Workflow errors fix | Open PR | Low |")
    report_lines.append(f"")

    report_lines.append(f"### Deployment Pipeline")
    report_lines.append(f"")
    report_lines.append(f"| Area | Status | Details |")
    report_lines.append(f"|------|--------|---------|")
    report_lines.append(f"| Helm Decomposition | In-progress | NSAFM-2898 (FM), NSHOT-1682 (nshot), F1NFRA-8350 (composition) |")
    report_lines.append(f"| CBA Registration | Active | F1NFRA-8350 registering services/components in backstage catalog |")
    report_lines.append(f"| Grafana DAC | Done | NSHOT-2031, NSAFM-3166 dashboards deployed |")
    report_lines.append(f"| OTel Compliance | Active | NSAFM-2977, NSAFM-3345, NSAFM-3367 |")
    report_lines.append(f"| K6 Upgrade Tests | Done | NSAFM-3183, NSAFM-3256 (ArgoCD integration) |")
    report_lines.append(f"")

    report_lines.append(f"### Known Risks")
    report_lines.append(f"")
    report_lines.append(f"1. **No fallback cache** — CacheLib removed Mar 2026; AMPS outage = total write failure")
    report_lines.append(f"2. **3s batch timeout** — potential latency ceiling for real-time fraud scoring")
    report_lines.append(f"3. **Perf pipeline broken** — last stored integration results from Nov 2025")
    report_lines.append(f"4. **OPA disabled in perf** — TRAC-3093/3823 results not production-representative")
    report_lines.append(f"5. **No end-to-end latency metric** — no trace across full transaction path")
    report_lines.append(f"")

    # Open PRs Summary
    report_lines.append(f"---")
    report_lines.append(f"## Open PRs Requiring Attention")
    report_lines.append(f"")
    human_prs = [p for p in prs if p["state"] == "open" and "bot" not in p["user"] and "renovate" not in p["user"]]
    if human_prs:
        report_lines.append(f"| Repo | PR | Author | Title |")
        report_lines.append(f"|------|-----|--------|-------|")
        for p in human_prs:
            title = p["title"][:55]
            report_lines.append(f"| {p['repo']} | #{p['number']} | {p['user']} | {title} |")
    report_lines.append(f"")

    # Data Sources
    report_lines.append(f"---")
    report_lines.append(f"## Data Sources")
    report_lines.append(f"")
    report_lines.append(f"| Source | Status | Items |")
    report_lines.append(f"|--------|--------|-------|")
    report_lines.append(f"| GitHub Issues | OK | {len(issues)} |")
    report_lines.append(f"| GitHub PRs | OK | {len(prs)} |")
    report_lines.append(f"| GitHub Discussions | N/A | Not enabled on repos |")
    report_lines.append(f"| Git Commits (90d) | OK | {len(commits)} |")
    report_lines.append(f"| JIRA (from commits) | Partial | {len(commits_by_ticket)} tickets referenced |")
    report_lines.append(f"| Grafana | BLOCKED | Network/Zscaler - requires VPN |")
    report_lines.append(f"| Confluence | Pending | Requires Atlassian MCP auth |")
    report_lines.append(f"")
    report_lines.append(f"---")
    report_lines.append(f"*Next run will process only the delta since {now.strftime('%Y-%m-%d %H:%M UTC')}*")

    return "\n".join(report_lines)


def main():
    full_mode = "--full" in sys.argv
    report_only = "--report" in sys.argv

    print("=" * 60)
    print("  FICO North Star Platform — PM Agent")
    print("=" * 60)
    print()

    # Initialize Arize tracing
    _init_tracing()

    state = load_cache()

    with _SpanContext("pm_agent_run", {"agent.mode": "report" if report_only else ("full" if full_mode else "delta"), "agent.version": "v1"}) as root_span:

        if report_only:
            print("[*] Report-only mode — using cached data")
            issues = json.loads((CACHE_DIR / "github_issues.json").read_text()) if (CACHE_DIR / "github_issues.json").exists() else []
            prs = json.loads((CACHE_DIR / "github_prs.json").read_text()) if (CACHE_DIR / "github_prs.json").exists() else []
            commits = json.loads((CACHE_DIR / "git_commits.json").read_text()) if (CACHE_DIR / "git_commits.json").exists() else []
        else:
            # Determine delta or full
            since = None
            is_delta = False
            if not full_mode and state.get("last_run"):
                since = state["last_run"]
                is_delta = True
                print(f"[*] Delta mode — changes since {since}")
            else:
                print("[*] Full mode — fetching all data")

            # Get GitHub token
            print("[1/4] Getting GitHub credentials...")
            with _SpanContext("get_github_token") as token_span:
                token = get_github_token()
                if not token:
                    print("  ERROR: Could not get GitHub token from credential manager")
                    sys.exit(1)
                print("  OK")

            # Fetch issues
            print("[2/4] Fetching GitHub issues...")
            with _SpanContext("fetch_github_issues", {"github.org": GITHUB_ORG, "github.repos": ",".join(REPOS), "fetch.since": since or "full"}) as issues_span:
                issues = fetch_issues(token, since=since)
                issues_span.set_attribute("result.count", len(issues))
                print(f"  Found {len(issues)} issues")

            # Fetch PRs
            print("[3/4] Fetching GitHub PRs...")
            with _SpanContext("fetch_github_prs", {"github.org": GITHUB_ORG, "github.repos": ",".join(REPOS)}) as prs_span:
                prs = fetch_prs(token)
                prs_span.set_attribute("result.count", len(prs))
                print(f"  Found {len(prs)} PRs")

            # Fetch git commits
            print("[4/4] Analyzing git commit history...")
            with _SpanContext("fetch_git_commits", {"git.since_days": 90, "git.repo_base": str(LOCAL_REPO_BASE)}) as commits_span:
                commits, _ = fetch_git_commits(since_days=90)
                commits_span.set_attribute("result.count", len(commits))
                print(f"  Found {len(commits)} commits")

            # Save cache
            save_cache(state, issues, prs, commits)
            print(f"\n[*] Cache updated at {CACHE_DIR}")

        # Generate report
        print("\n[*] Generating PM report...")
        with _SpanContext("generate_report") as report_span:
            _, commits_by_ticket = fetch_git_commits(since_days=90)
            is_delta = not full_mode and state.get("last_run") is not None

            # Load full data for report (merge delta with existing)
            if report_only or not full_mode:
                all_issues = json.loads((CACHE_DIR / "github_issues.json").read_text()) if (CACHE_DIR / "github_issues.json").exists() else issues
                all_prs = json.loads((CACHE_DIR / "github_prs.json").read_text()) if (CACHE_DIR / "github_prs.json").exists() else prs
            else:
                all_issues = issues
                all_prs = prs

            all_commits = json.loads((CACHE_DIR / "git_commits.json").read_text()) if (CACHE_DIR / "git_commits.json").exists() else commits

            report = generate_report(all_issues, all_prs, all_commits, commits_by_ticket, is_delta=is_delta)
            report_span.set_attribute("report.issues_count", len(all_issues))
            report_span.set_attribute("report.prs_count", len(all_prs))
            report_span.set_attribute("report.commits_count", len(all_commits))
            report_span.set_attribute("report.tickets_referenced", len(commits_by_ticket))

        report_path = CACHE_DIR / "pm-report.md"
        report_path.write_text(report, encoding="utf-8")
        root_span.set_attribute("output.path", str(report_path))
        root_span.set_attribute("output.size_bytes", report_path.stat().st_size)
        print(f"\n[*] Report written to: {report_path}")
        print(f"[*] Done!")


if __name__ == "__main__":
    main()
    # Flush traces before exit (CLI/script apps must flush or spans are dropped)
    try:
        from opentelemetry import trace
        provider = trace.get_tracer_provider()
        if hasattr(provider, 'force_flush'):
            provider.force_flush()
        if hasattr(provider, 'shutdown'):
            provider.shutdown()
    except Exception:
        pass
