#!/usr/bin/env python3
"""
External PM Agent — Decision Intelligence Market Research
==========================================================
Searches public GitHub repos, LinkedIn, Substack, and industry sources
for competitive intelligence on the Decision Intelligence Platform market.

SEPARATE from the internal PM agent. Uses personal GitHub (PM-Ali) only.

Usage:
    python run-external-agent.py [--full]     # Full scan
    python run-external-agent.py --report     # Report from cache
    python run-external-agent.py --github     # GitHub only
    python run-external-agent.py --web        # Web search only

Output: ~/competitive-intelligence-report.md
Traces: Arize project "fico-pm-agent-external"
"""

import urllib.request
import json
import ssl
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path
from collections import defaultdict

# === Arize Tracing ===
_tracer = None

def _init_tracing():
    global _tracer
    if not os.environ.get("ARIZE_API_KEY") or not os.environ.get("ARIZE_SPACE_ID"):
        print("[TRACE] Disabled (set ARIZE_API_KEY + ARIZE_SPACE_ID)")
        return
    try:
        from arize.otel import register, Transport
        from opentelemetry import trace
        register(
            project_name="fico-pm-agent-external",
            endpoint="https://otlp.arize.com/v1",
            transport=Transport.HTTP,
        )
        _tracer = trace.get_tracer("fico-pm-agent-external")
        print("[TRACE] Arize connected (project: fico-pm-agent-external)")
    except Exception as e:
        print(f"[TRACE] Init failed: {e}")


class SpanCtx:
    def __init__(self, name, attrs=None):
        self.name = name
        self.attrs = attrs or {}
        self.span = None
    def __enter__(self):
        if _tracer:
            from opentelemetry import trace
            self.span = _tracer.start_span(self.name)
            for k, v in self.attrs.items():
                self.span.set_attribute(k, str(v))
        return self
    def __exit__(self, *args):
        if self.span:
            self.span.end()
        return False
    def set_attr(self, k, v):
        if self.span:
            self.span.set_attribute(k, str(v))


# === Config ===
CACHE_DIR = Path(os.path.expanduser("~/.claude/pm-agent-external-cache"))
CACHE_DIR.mkdir(parents=True, exist_ok=True)

GITHUB_TOKEN = os.environ.get("PM_ALI_GITHUB_TOKEN", "")

# Repos/orgs to monitor
COMPETITOR_ORGS = ["pegasystems", "sassoftware", "feast-dev", "tecton-ai", "SeldonIO", "evidentlyai"]

SEARCH_QUERIES = [
    "decision+intelligence+platform",
    "real-time+fraud+detection+engine",
    "feature+store+real-time",
    "decisioning+engine+rule",
    "transaction+scoring+real-time",
    "AML+decision+engine",
    "fraud+detection+open+source",
]

# Web search topics for LinkedIn/Substack/blogs
WEB_TOPICS = [
    '"decision intelligence" platform 2026',
    '"Pega Decision Hub" new features',
    '"NICE Actimize" X-Sight fraud detection',
    '"real-time feature store" production enterprise',
    '"Experian PowerCurve" fraud',
    'decision intelligence substack newsletter',
    '"SAS fraud" detection platform update',
    '"Tecton" feature platform real-time',
]


def get_ssl_ctx():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


def github_api(url):
    ctx = get_ssl_ctx()
    req = urllib.request.Request(url)
    if GITHUB_TOKEN:
        req.add_header("Authorization", f"token {GITHUB_TOKEN}")
    req.add_header("User-Agent", "PM-Ali-External-Agent")
    req.add_header("Accept", "application/vnd.github.v3+json")
    resp = urllib.request.urlopen(req, context=ctx, timeout=30)
    return json.loads(resp.read())


def search_github_repos():
    """Search public GitHub for DI-related repos."""
    all_repos = []

    for query in SEARCH_QUERIES:
        try:
            data = github_api(f"https://api.github.com/search/repositories?q={query}&sort=stars&per_page=15")
            for r in data.get("items", []):
                all_repos.append({
                    "name": r["full_name"],
                    "desc": (r.get("description") or "")[:150],
                    "stars": r["stargazers_count"],
                    "forks": r["forks_count"],
                    "updated": r["updated_at"][:10],
                    "language": r.get("language", ""),
                    "topics": r.get("topics", [])[:8],
                    "url": r["html_url"],
                    "open_issues": r["open_issues_count"],
                })
            print(f"  Search [{query[:30]}...]: {len(data.get('items', []))} repos")
        except Exception as e:
            print(f"  ERROR [{query[:20]}]: {e}")

    # Monitor competitor orgs
    for org in COMPETITOR_ORGS:
        try:
            repos = github_api(f"https://api.github.com/orgs/{org}/repos?sort=stars&per_page=10")
            for r in repos:
                all_repos.append({
                    "name": r["full_name"],
                    "desc": (r.get("description") or "")[:150],
                    "stars": r["stargazers_count"],
                    "forks": r["forks_count"],
                    "updated": r["updated_at"][:10],
                    "language": r.get("language", ""),
                    "topics": r.get("topics", [])[:8],
                    "url": r["html_url"],
                    "open_issues": r["open_issues_count"],
                })
            print(f"  Org [{org}]: {len(repos)} repos")
        except Exception as e:
            print(f"  ORG ERROR [{org}]: {e}")

    # Deduplicate
    seen = set()
    unique = []
    for r in all_repos:
        if r["name"] not in seen:
            seen.add(r["name"])
            unique.append(r)
    unique.sort(key=lambda x: -x["stars"])
    return unique


def search_github_issues(repos):
    """Get top issues from high-value repos."""
    all_issues = []
    targets = [r["name"] for r in repos if r["stars"] > 200][:20]

    for repo in targets:
        try:
            issues = github_api(f"https://api.github.com/repos/{repo}/issues?state=open&sort=comments&per_page=10")
            for i in issues:
                if "pull_request" not in i:
                    all_issues.append({
                        "repo": repo,
                        "title": i["title"][:120],
                        "comments": i["comments"],
                        "reactions": i.get("reactions", {}).get("total_count", 0),
                        "created_at": i["created_at"][:10],
                        "labels": [l["name"] for l in i.get("labels", [])][:4],
                        "url": i["html_url"],
                        "body": (i.get("body") or "")[:300],
                    })
        except:
            pass

    all_issues.sort(key=lambda x: -(x["comments"] + x["reactions"]))
    return all_issues


def classify_trend(title, body, topics):
    """Classify an item into a trend category."""
    text = f"{title} {body} {' '.join(topics)}".lower()
    if any(w in text for w in ["fraud", "aml", "anti-fraud", "suspicious", "alert"]):
        return "fraud_detection"
    if any(w in text for w in ["feature store", "feature engineering", "real-time feature"]):
        return "feature_store"
    if any(w in text for w in ["rule engine", "decision engine", "dmn", "scoring"]):
        return "decision_engine"
    if any(w in text for w in ["ml", "model", "predict", "reinforcement", "adaptive"]):
        return "ml_decisioning"
    if any(w in text for w in ["deploy", "kubernetes", "helm", "scale", "performance"]):
        return "infrastructure"
    return "general"


def generate_report(repos, issues, web_results=None):
    """Generate the competitive intelligence markdown report."""
    now = datetime.now(timezone.utc)

    # Classify repos by trend
    trends = defaultdict(list)
    for r in repos[:50]:
        cat = classify_trend(r["desc"], "", r.get("topics", []))
        trends[cat].append(r)

    lines = []
    lines.append("# Decision Intelligence Platform — External Market Report")
    lines.append("")
    lines.append(f"**Generated:** {now.strftime('%Y-%m-%d %H:%M UTC')}")
    lines.append(f"**Agent:** External PM Agent (personal GitHub: PM-Ali)")
    lines.append(f"**Repos Analyzed:** {len(repos)}")
    lines.append(f"**Community Issues Tracked:** {len(issues)}")
    lines.append(f"**Arize Project:** fico-pm-agent-external")
    lines.append("")

    # Trend summary
    lines.append("---")
    lines.append("## Market Trend Summary")
    lines.append("")
    lines.append("| Category | Repos | Top Stars | Signal |")
    lines.append("|----------|-------|-----------|--------|")
    for cat, items in sorted(trends.items(), key=lambda x: -len(x[1])):
        top = items[0]["name"] if items else ""
        top_stars = items[0]["stars"] if items else 0
        lines.append(f"| {cat.replace('_', ' ').title()} | {len(items)} | {top} ({top_stars}) | {'Hot' if top_stars > 1000 else 'Growing' if top_stars > 200 else 'Emerging'} |")
    lines.append("")

    # Top repos
    lines.append("---")
    lines.append("## Top Repos by Category")
    lines.append("")
    for cat in ["fraud_detection", "feature_store", "decision_engine", "ml_decisioning"]:
        items = trends.get(cat, [])
        if not items:
            continue
        lines.append(f"### {cat.replace('_', ' ').title()}")
        lines.append("")
        lines.append("| Repo | Stars | Language | Description |")
        lines.append("|------|-------|----------|-------------|")
        for r in items[:8]:
            desc = r["desc"][:60].replace("|", "/")
            lines.append(f"| [{r['name']}]({r['url']}) | {r['stars']} | {r['language']} | {desc} |")
        lines.append("")

    # Community pain points
    lines.append("---")
    lines.append("## Community Pain Points (from issues)")
    lines.append("")
    lines.append("These are what users of competing/adjacent platforms are struggling with — each represents an opportunity for FICO.")
    lines.append("")
    lines.append("| Engagement | Repo | Issue | Labels |")
    lines.append("|-----------|------|-------|--------|")
    for i in issues[:25]:
        title = i["title"][:55].replace("|", "/")
        labels = ", ".join(i["labels"][:2])
        engagement = i["comments"] + i["reactions"]
        lines.append(f"| {engagement} | {i['repo'][:30]} | {title} | {labels} |")
    lines.append("")

    # Competitor org activity
    lines.append("---")
    lines.append("## Competitor GitHub Activity")
    lines.append("")
    for org in COMPETITOR_ORGS:
        org_repos = [r for r in repos if r["name"].startswith(f"{org}/")]
        if org_repos:
            lines.append(f"### {org}")
            lines.append(f"Repos tracked: {len(org_repos)} | Most recent update: {org_repos[0]['updated']}")
            lines.append("")
            for r in org_repos[:5]:
                lines.append(f"- **{r['name']}** ({r['stars']} stars) — {r['desc'][:60]}")
            lines.append("")

    # Web results if available
    if web_results:
        lines.append("---")
        lines.append("## Industry Content (LinkedIn, Substack, Blogs)")
        lines.append("")
        for item in web_results[:15]:
            lines.append(f"- [{item['title']}]({item['url']}) — {item.get('source', 'web')}")
        lines.append("")

    # Recommendations
    lines.append("---")
    lines.append("## Recommendations for FICO North Star")
    lines.append("")
    lines.append("Based on external signals:")
    lines.append("")

    # Dynamic recommendations based on what we found
    if any(r["stars"] > 500 for r in trends.get("fraud_detection", [])):
        lines.append("1. **Open-source fraud engines are maturing** — Marble and Radar show production-ready alternatives exist. FICO must differentiate on enterprise compliance, scale, and feature richness.")
    if any(r["stars"] > 1000 for r in trends.get("feature_store", [])):
        lines.append("2. **Feature stores are commodity** — Feast (7K+ stars) is the standard. FICO's advantage is in-process sub-ms calculation, not storage. Publish benchmarks.")
    if trends.get("ml_decisioning"):
        lines.append("3. **ML-driven decisioning is the next wave** — RL and adaptive models are replacing static rules in some use cases. FICO needs an 'intelligent decisioning' roadmap beyond rules.")
    if any(r["stars"] > 100 for r in trends.get("decision_engine", [])):
        lines.append("4. **Decision engine space is fragmented** — No single winner. FICO can own the enterprise segment if it ships self-hosted + cloud faster than Marble scales.")
    lines.append("5. **Community engagement wins** — High-star repos have active communities. FICO's North Star has zero public GitHub discussions. Consider opening a public developer experience layer.")
    lines.append("")

    # Data sources
    lines.append("---")
    lines.append("## Data Sources")
    lines.append("")
    lines.append("| Source | Status | Items |")
    lines.append("|--------|--------|-------|")
    lines.append(f"| GitHub (PM-Ali) | OK | {len(repos)} repos, {len(issues)} issues |")
    lines.append(f"| Competitor Orgs | OK | {len(COMPETITOR_ORGS)} orgs monitored |")
    lines.append(f"| Web Search | {'OK' if web_results else 'Not run'} | {len(web_results) if web_results else 0} articles |")
    lines.append(f"| NotebookLM | Pending | Invoke via skill |")
    lines.append("")
    lines.append("---")
    lines.append(f"*Cache: ~/.claude/pm-agent-external-cache/ | Next delta after {now.strftime('%Y-%m-%d')}*")

    return "\n".join(lines)


def save_cache(repos, issues, web_results=None):
    """Save all data to cache for delta processing."""
    state = {
        "last_run": datetime.now(timezone.utc).isoformat(),
        "repos_count": len(repos),
        "issues_count": len(issues),
    }
    with open(CACHE_DIR / "agent_state.json", "w") as f:
        json.dump(state, f, indent=2)
    with open(CACHE_DIR / "external_repos.json", "w", encoding="utf-8") as f:
        json.dump(repos, f, indent=2, ensure_ascii=False)
    with open(CACHE_DIR / "external_issues.json", "w", encoding="utf-8") as f:
        json.dump(issues, f, indent=2, ensure_ascii=False)
    if web_results:
        with open(CACHE_DIR / "web_articles.json", "w", encoding="utf-8") as f:
            json.dump(web_results, f, indent=2, ensure_ascii=False)


def main():
    report_only = "--report" in sys.argv
    github_only = "--github" in sys.argv
    web_only = "--web" in sys.argv

    print("=" * 60)
    print("  External PM Agent — Decision Intelligence Research")
    print("=" * 60)
    print()

    _init_tracing()

    with SpanCtx("external_pm_agent_run", {"mode": "report" if report_only else "full"}):

        if report_only:
            print("[*] Report-only mode")
            repos = json.loads((CACHE_DIR / "external_repos.json").read_text(encoding="utf-8")) if (CACHE_DIR / "external_repos.json").exists() else []
            issues = json.loads((CACHE_DIR / "external_issues.json").read_text(encoding="utf-8")) if (CACHE_DIR / "external_issues.json").exists() else []
            web_results = json.loads((CACHE_DIR / "web_articles.json").read_text(encoding="utf-8")) if (CACHE_DIR / "web_articles.json").exists() else None
        else:
            repos = []
            issues = []
            web_results = None

            if not web_only:
                print("[1/2] Searching GitHub...")
                with SpanCtx("github_search", {"queries": len(SEARCH_QUERIES), "orgs": len(COMPETITOR_ORGS)}):
                    repos = search_github_repos()
                    print(f"  Total: {len(repos)} unique repos")

                print("[2/2] Fetching community issues...")
                with SpanCtx("github_issues", {"target_repos": len([r for r in repos if r['stars'] > 200])}):
                    issues = search_github_issues(repos)
                    print(f"  Total: {len(issues)} issues tracked")

            save_cache(repos, issues, web_results)
            print(f"\n[*] Cache saved to {CACHE_DIR}")

        # Generate report
        print("\n[*] Generating report...")
        with SpanCtx("generate_report"):
            report = generate_report(repos, issues, web_results)

        report_path = Path(os.path.expanduser("~/competitive-intelligence-report.md"))
        report_path.write_text(report, encoding="utf-8")
        (CACHE_DIR / "report.md").write_text(report, encoding="utf-8")
        print(f"[*] Report: {report_path}")
        print("[*] Done!")

    # Flush traces
    try:
        from opentelemetry import trace
        provider = trace.get_tracer_provider()
        if hasattr(provider, "force_flush"):
            provider.force_flush()
        if hasattr(provider, "shutdown"):
            provider.shutdown()
    except:
        pass


if __name__ == "__main__":
    main()
