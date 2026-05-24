# PM Report Template

Use this structure for every PM Agent report. Each section is mandatory.

---

## Section 1: Header

```markdown
# FICO North Star Platform — PM Report

**Generated:** [YYYY-MM-DD HH:MM UTC]
**Mode:** [Full Analysis | Delta (since YYYY-MM-DD)]
**Repos Analyzed:** 7 (FICO-1ES org)
**JIRA Projects:** NSAFM, NSHOT, TRAC
**Data Points:** [N] commits | [N] PRs | [N] GitHub issues | [N] JIRA issues
```

---

## Section 2: Executive Summary

One table showing priority distribution and a 2-3 sentence narrative.

```markdown
## Executive Summary

| Priority | Count | Signal |
|----------|-------|--------|
| **P0** | N | [top categories] |
| **P1** | N | [top categories] |
| **P2** | N | [top categories] |
| **P3** | N | [top categories] |

**Key Narrative:** [2-3 sentences summarizing the platform state — what's going well, what's at risk, what needs attention]
```

---

## Section 3: Top Pain Points

Limit to 5-8 items. Each MUST follow this structure:

```markdown
## Top Pain Points

### 1. [Clear Problem Title — not a JIRA key]
**JIRA:** [KEY-123] (Priority Level) | **Owner:** [Name] | **Status:** [Status]

**Context:** [What is this? Explain in 1-2 sentences so someone unfamiliar can understand. No acronyms without expansion.]

**Problem:** [Why does this matter? What's the business impact? Who is affected? What breaks if this isn't resolved?]

**Signal:** [Evidence supporting priority — number of commits, time in progress, dependencies blocked, PRs waiting, customer impact]

**Recommendation:** [Concrete, actionable next step. Not "fix it" but "Assign a dedicated engineer to establish acceptance criteria and define a rollback plan before the next attempt."]
```

### Quality Standards for Pain Points

- **No jargon without explanation** — "AMPS batching" should be "message bus write batching (AMPS)"
- **Quantify impact** — "blocks 3 repos" not "blocks things"
- **Be specific about risk** — "AMPS outage causes silent data loss for fraud scoring" not "reliability concern"
- **Name owners** — accountability drives resolution
- **Include timeline** — "in progress since March 2026 (3 months)" not "been a while"

---

## Section 4: High-Priority JIRA Items

Split into P1 (Resolve Immediately) and P2 (High Attention):

```markdown
## High-Priority JIRA Items

### P1 — Resolve Immediately
| Key | Summary | Status | Owner |
|-----|---------|--------|-------|

### P2 — High Attention (top 15)
| Key | Type | Summary | Status | Owner |
|-----|------|---------|--------|-------|
```

---

## Section 5: Performance & Deployment

```markdown
## Performance & Deployment Analysis

### Active Performance Work
| Ticket | What It Does (plain language) | Status | Risk Level |
|--------|------------------------------|--------|------------|

### Deployment Pipeline Status
| Area | Status | Details |
|------|--------|---------|

### Known Risks
Numbered list, each with: **Risk** — explanation — likelihood/impact
```

---

## Section 6: Feature Asks & Ideas

Two sub-sections:

```markdown
## Feature Asks & Ideas

### Active Feature Work (from JIRA)
| Key | Type | Summary | Priority | Owner |
|-----|------|---------|----------|-------|

### Backlog Epics (future roadmap)
| Key | Summary | Owner |
|-----|---------|-------|

### Ideas from Analysis
Numbered list of synthesized recommendations based on patterns observed in commits, PRs, and recurring issues. Each should include:
- What to build
- Why (evidence from data)
- Expected impact
```

---

## Section 7: Open Defects

```markdown
## Open Defects
| Key | Summary | Status | Owner |
|-----|---------|--------|-------|
```

---

## Section 8: Open PRs Needing Review

Only human-authored PRs (exclude bots/renovate):

```markdown
## Open PRs Requiring Review
| Repo | PR | Author | Title | Theme |
|------|-----|--------|-------|-------|
```

---

## Section 9: Data Sources

```markdown
## Data Sources
| Source | Status | Items | Notes |
|--------|--------|-------|-------|
| GitHub Issues | OK/BLOCKED | N | |
| GitHub PRs | OK/BLOCKED | N | |
| Git Commits (90d) | OK | N across M tickets | |
| JIRA (direct) | CONNECTED/BLOCKED | N | |
| Grafana | OK/BLOCKED | | Requires VPN |
| Confluence | OK/BLOCKED | | |
```

---

## Section 10: Footer

```markdown
---
*Cache location: `~/.claude/pm-agent-cache/`*
*Next delta run will process changes since [timestamp]*
*To re-run: ask "Run the PM agent" or execute the script directly*
```

---

## Writing Guidelines

1. **Plain language first** — Write for a VP of Engineering, not the person who wrote the code
2. **Context before detail** — Always explain WHAT before diving into specifics
3. **Quantify everything** — Numbers, dates, counts, percentages
4. **Attribute ownership** — Every item has an owner (or "Unassigned" which itself is a signal)
5. **Actionable recommendations** — Not "should fix" but "assign [person] to [action] by [date]"
6. **Highlight gaps** — Missing data is itself a finding (no perf pipeline = risk)
7. **Cross-reference** — Link JIRA tickets to commits to PRs to show the full picture
