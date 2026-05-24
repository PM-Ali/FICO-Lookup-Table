# FICO North Star Platform — PM Agent

Automated Product Management agent that analyzes GitHub repos, JIRA projects, Confluence, and Grafana to produce prioritized PM reports.

## Setup

### Prerequisites
- Python 3.14+
- Git repos cloned at `~/Git- FICO/`
- Atlassian MCP authenticated (run `/mcp` in Claude Code)

### Install Dependencies
```bash
pip install arize-otel opentelemetry-api opentelemetry-sdk
```

### Configure Arize Tracing
```bash
export ARIZE_API_KEY="your-api-key"
export ARIZE_SPACE_ID="your-space-id"
# For corporate proxy (Zscaler):
export SSL_CERT_FILE="$HOME/.claude/fico/zscaler-cert.pem.cer"
export REQUESTS_CA_BUNDLE="$HOME/.claude/fico/zscaler-cert.pem.cer"
```

## Usage

```bash
# Full analysis (GitHub + Git commits + cache)
python run-pm-agent.py --full

# Delta mode (changes since last run)
python run-pm-agent.py

# Report from cache only (no API calls)
python run-pm-agent.py --report
```

## Data Sources

| Source | Method | Auth |
|--------|--------|------|
| GitHub Issues/PRs | REST API | Git credential manager |
| JIRA (NSAFM, NSHOT, TRAC) | Atlassian MCP | OAuth via `/mcp` |
| Git Commits (90d) | Local repos | N/A |
| Confluence | Atlassian MCP | OAuth via `/mcp` |
| Grafana | Python urllib | Service token (VPN required) |
| Arize Tracing | OTLP HTTP | API key env var |

## Output

- `pm-report.md` — Prioritized report with P0-P3 scoring
- Cache at `~/.claude/pm-agent-cache/`

## Arize Project

- Project: `fico-pm-agent`
- Transport: HTTP (works through Zscaler)
- Endpoint: `https://otlp.arize.com/v1`
