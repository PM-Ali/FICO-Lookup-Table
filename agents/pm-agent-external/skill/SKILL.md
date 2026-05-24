---
name: pm-agent-external
description: This skill should be used when the user asks to "run the external PM agent", "search external repos", "competitive intelligence", "what are competitors doing", "DI trends", "decision intelligence research", "search LinkedIn for DI", "check Substack", "external analysis", "market research", "competitor analysis for North Star", "add to my DI notebook", "update research notebook", or needs external market/competitive intelligence for the FICO Decision Intelligence Platform. Does NOT handle internal FICO data (use pm-agent for that).
---

# External PM Agent — Decision Intelligence Market Research

Gather, analyze, and synthesize external market intelligence for the FICO Decision Intelligence Platform. Searches public GitHub repos, LinkedIn, Substack, and industry sources. Feeds findings into a NotebookLM research notebook.

**This agent is SEPARATE from the internal PM agent.** It uses the personal GitHub account (PM-Ali) and public web sources — never touches FICO-1ES repos or corporate JIRA.

## Scope

| Source | Method | What It Finds |
|--------|--------|---------------|
| GitHub (public) | PM-Ali token + GitHub API | Competitor repos, community issues, feature trends |
| LinkedIn | WebSearch | Posts from Pega, SAS, NICE Actimize, Experian product leaders |
| Substack | WebFetch | DI newsletters, fraud/fintech analysis |
| Industry blogs | WebSearch + WebFetch | Analyst reports, product launches, architecture posts |
| NotebookLM | notebooklm skill | Research notebook with auto-added sources |

## Competitors Tracked

| Company | Focus | Signal Sources |
|---------|-------|----------------|
| Pega | Decision Hub, Blueprint, CDH | GitHub (pegasystems), LinkedIn, pega.com/blog |
| SAS | Fraud & Security Intelligence | GitHub (sassoftware), LinkedIn, blogs.sas.com |
| NICE Actimize | X-Sight, fraud detection | LinkedIn, niceactimize.com |
| Experian | PowerCurve, CrossCore | LinkedIn, experian.com/blogs |
| Featurebyte | Feature platform | GitHub, LinkedIn |
| Tecton | Real-time feature store | GitHub (tecton-ai), LinkedIn, tecton.ai/blog |
| Databricks | Feature engineering | GitHub, LinkedIn |

## Execution Workflow

### Phase 1: GitHub Intelligence

Search public repos using PM-Ali personal account:

```python
# Topics to search
searches = [
    "decision+intelligence+platform",
    "real-time+fraud+detection",
    "feature+store+real-time",
    "rule+engine+fraud",
    "transaction+scoring",
    "AML+decision+engine",
]

# Competitor orgs to monitor
orgs = ["pegasystems", "sassoftware", "feast-dev", "tecton-ai", "featurebyte"]
```

For each repo with 100+ stars:
- Pull top issues (sorted by comments)
- Identify pain points and feature requests
- Track star velocity (growth signal)

### Phase 2: LinkedIn & Substack Search

Use WebSearch to find recent posts:

```
Search queries:
- "decision intelligence" site:linkedin.com 2026
- "Pega Decision Hub" new features 2026
- "real-time fraud detection" platform launch
- "feature store" enterprise production
- "NICE Actimize" product update
- decision intelligence substack newsletter
```

For each result, use WebFetch to extract key content.

### Phase 3: NotebookLM Integration

Use the `notebooklm` skill to:
1. Create/update a notebook called "DI Market Research"
2. Add found articles, repo READMEs, and reports as sources
3. Generate summaries of key findings

### Phase 4: Report Generation

Produce `~/competitive-intelligence-report.md` with:

1. **Market Signals** — What competitors shipped this month
2. **Community Pain Points** — What users are asking for (FICO opportunity)
3. **Architecture Trends** — How the industry is solving real-time decisioning
4. **Feature Gap Analysis** — What competitors have that FICO doesn't (and vice versa)
5. **Recommendations** — Concrete actions for North Star PM

## Arize Instrumentation

Traces go to project `fico-pm-agent-external` (separate from internal):

```python
from arize.otel import register, Transport
register(
    project_name="fico-pm-agent-external",
    endpoint="https://otlp.arize.com/v1",
    transport=Transport.HTTP,
)
```

## Authentication

| Service | Credential | Storage |
|---------|-----------|---------|
| GitHub (external) | PM-Ali PAT | Git remote in FICO-PM---Ali-Khan |
| Arize | API key + Space ID | Environment variables |
| NotebookLM | Google auth via skill | Interactive |
| LinkedIn/Web | No auth needed | Public WebSearch |

## Cache & Delta

Cache at `~/.claude/pm-agent-external-cache/`:
- `external_repos.json` — Tracked repos and metadata
- `external_issues.json` — Community issues from competitor repos
- `web_articles.json` — Scraped articles and summaries
- `agent_state.json` — Last run timestamp for delta

## Running

Ask Claude: "Run the external PM agent" / "What are competitors doing?" / "DI market research"

Or invoke directly:
```bash
export ARIZE_API_KEY="..." ARIZE_SPACE_ID="..."
"/c/Program Files/Python314/python.exe" ~/.claude/pm-agent-external-cache/run-external-agent.py
```

## Key Principles

- **Never mix with internal data** — This agent has zero access to FICO-1ES, JIRA, Confluence
- **Personal account only** — All GitHub activity uses PM-Ali, not corporate credentials
- **Public sources only** — No scraping behind auth walls (LinkedIn API requires partnership)
- **Cite everything** — Every finding links to source URL
- **Feed NotebookLM** — All discovered content gets added to the research notebook
