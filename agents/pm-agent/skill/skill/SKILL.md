---
name: pm-agent
description: This skill should be used when the user asks to "run the PM agent", "generate a PM report", "analyze North Star issues", "what are the top pain points", "show me the backlog", "what's happening in NSAFM/NSHOT/TRAC", "run platform analysis", "update the PM report", or needs a prioritized view of FICO North Star Platform health across GitHub, JIRA, Confluence, and Grafana. Also triggers on "PM agent", "product report", "backlog analysis", "platform health", "deployment issues", "performance issues".
---

# FICO North Star Platform — PM Agent

Analyze the FICO North Star Decision Management Platform across all data sources (GitHub, JIRA, Confluence, Grafana) and produce a prioritized PM report with clear problem context, pain points, feature asks, and deployment/performance analysis.

## When to Use

- Generating periodic PM reports for the North Star platform
- Investigating current pain points, blockers, or risks
- Understanding what's actively being worked on across repos
- Prioritizing the backlog (P0-P3) with scoring rationale
- Analyzing deployment and performance health
- Identifying feature gaps and new ideas

## Platform Context

The North Star Feature Management platform consists of 7 repos under `FICO-1ES`:

| Repo | Language | Role |
|------|----------|------|
| `nsa-composition` | C++20 | Transactional composition execution engine |
| `nsa-feature-management` | C++20 | Real-time feature calculation engine |
| `nsa-feature-authoring` | Java 17 | Feature definition REST/gRPC service |
| `nsa-nshot` | C++20 | Hotlist entry storage/lookup engine |
| `nsa-amps-support` | C++20 | AMPS message bus connectivity |
| `nsa-feature-hotlist-management` | Java 17 | Hotlist entry management REST API |
| `nsa-fm-cache` | C++20 | In-memory caching layer |

**JIRA Projects:** NSAFM, NSHOT, TRAC, F1NFRA, APID

## Execution Workflow

### Phase 1: Data Collection (Parallel)

Gather data from all sources simultaneously. Use the `scripts/collect-data.py` script or execute manually:

1. **GitHub** — Fetch issues, PRs, and discussions from all 7 repos via GitHub API (authenticated via git credential manager)
2. **JIRA** — Query open issues using JQL across NSAFM, NSHOT, TRAC projects:
   - `project IN (NSAFM, NSHOT, TRAC) AND status NOT IN (Closed, Done) AND updated >= -30d ORDER BY updated DESC`
   - `project IN (NSAFM, NSHOT, TRAC) AND priority IN ("1 - Resolve Immediately", "2 - High Attention") AND status NOT IN (Closed, Done)`
   - `project IN (NSAFM, NSHOT, TRAC) AND (summary ~ "performance" OR summary ~ "latency" OR summary ~ "perf")`
   - `project IN (NSAFM, NSHOT, TRAC) AND type = Defect AND status NOT IN (Closed, Done)`
3. **Git Commits** — Analyze last 90 days of commits from local repos at `~/Git- FICO/`
4. **Confluence** — Search for architecture decisions, deployment guides, and release notes
5. **Grafana** — Query TPS, latency, error rates, pod restarts (when VPN connected)

### Phase 2: Analysis & Scoring

Score each item using weighted criteria:

| Factor | Weight | Rationale |
|--------|--------|-----------|
| Security vulnerability | 4x | Compliance/legal risk |
| Bug (production impact) | 3x | Customer-facing impact |
| Performance regression | 3x | Real-time fraud scoring SLA |
| Deployment blocker | 2x | Team velocity impact |
| Feature request | 1x | Growth/capability |
| Comment/activity count | 0.5x per | Community signal |
| Reaction/upvote count | 1x per | Demand signal |
| Recency (within 30d) | 0.1x per day | Freshness |
| Active PR/commits | +5 | Work in progress |

Assign priority tiers:
- **P0** (score >= 40): Critical — requires immediate action
- **P1** (score >= 25): High — resolve this sprint
- **P2** (score >= 15): Medium — planned work
- **P3** (score < 15): Low — backlog

### Phase 3: Report Generation

Generate a markdown report with these sections (see `references/report-template.md`):

1. **Executive Summary** — Priority counts, top themes
2. **Top Pain Points** — Each with: Context (what), Problem (why it matters), Impact (who/how), Recommendation (what to do)
3. **High-Priority Items** — P0/P1 table with JIRA links
4. **Performance & Deployment** — Active perf work, deployment pipeline status, known risks
5. **Feature Asks** — From JIRA epics, PRs, commit patterns
6. **Open Defects** — UI/API bugs affecting users
7. **Open PRs Needing Review** — Human-authored PRs awaiting merge
8. **Ideas & Recommendations** — Synthesized from patterns
9. **Data Sources** — What was queried, what's missing

### Phase 4: Caching (Delta Processing)

Cache all data to `~/.claude/pm-agent-cache/`:
- `github_issues.json`, `github_prs.json`, `git_commits.json`
- `jira_data.json`, `confluence_data.json`
- `agent_state.json` (tracks last run timestamp)

Subsequent runs fetch only items updated since `agent_state.json.last_run`.

## Writing Style for Reports

Each pain point MUST follow this structure:

```markdown
### N. [Clear Problem Title]
**JIRA:** [KEY-123] (Priority) | **Owner:** [Name] | **Status:** [Status]
**Context:** [1-2 sentences explaining what this is in plain language]
**Problem:** [Why this matters — business impact, risk, or blocker]
**Signal:** [Evidence — commit count, PR activity, time stuck, dependencies]
**Recommendation:** [Concrete next step]
```

Avoid jargon without explanation. A VP of Engineering should understand every pain point without reading the code.

## Arize Instrumentation

The agent script is instrumented with OpenTelemetry via Arize AX. To enable:

```bash
export ARIZE_API_KEY="your-key"
export ARIZE_SPACE_ID="your-space-id"
pip install arize-otel opentelemetry-api opentelemetry-sdk
```

Traces capture: run mode, data source latency, item counts, report generation time.

## Key Files

- **Script:** `scripts/collect-data.py` — Standalone Python data collector
- **Report Template:** `references/report-template.md` — Full report structure
- **Scoring Reference:** `references/scoring-logic.md` — Priority algorithm details
- **Cache:** `~/.claude/pm-agent-cache/` — Persistent data store

## Running the Agent

```bash
# Full analysis (all sources, fresh data)
"/c/Program Files/Python314/python.exe" ~/.claude/pm-agent-cache/run-pm-agent.py --full

# Delta mode (only changes since last run)
"/c/Program Files/Python314/python.exe" ~/.claude/pm-agent-cache/run-pm-agent.py

# Report from cache (no API calls)
"/c/Program Files/Python314/python.exe" ~/.claude/pm-agent-cache/run-pm-agent.py --report
```

Or ask Claude: "Run the PM agent" / "Generate a PM report" / "What are the current North Star pain points?"

## Atlassian Connection

The Atlassian MCP server must be authenticated. If JIRA queries fail:
1. Run `/mcp` in Claude Code to re-authenticate
2. CloudId: `fico-prod.atlassian.net`
3. Available scopes: `read:jira-work`, `write:jira-work`, `read:page:confluence`, `search:confluence`
