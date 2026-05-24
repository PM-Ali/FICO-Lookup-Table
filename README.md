# FICO PM Portfolio — Ali Khan

Product Management workspace for North Star Platform. Version-controlled designs, specs, datasets, and tooling.

## Structure

| Folder | What's Here |
|--------|-------------|
| `agents/` | Hotlist testing agents, PM report agent, external competitive intelligence agent |
| `data-management/` | Data Management dashboard, mockups, QA scripts, composition datasets |
| `audit-governance/` | Platform governance dashboard, asset explorer, audit scripts |
| `lookup-table/` | Matching strategy designs (v1-v9), IRIS table mockups, UI prototypes |
| `research/` | Internal PM reports, external competitive intelligence |
| `prds/` | Product Requirements Documents and feature specs |
| `presentations/` | PowerPoint decks and visual materials |
| `datasets/` | Test data, sample payloads, dummy datasets |
| `archive/` | Old 1ES enablement demo (exercises, helm charts, Dockerfile) |

## Versioning

This repo uses **Git tags** to mark milestones:

```bash
git tag data-mgmt-v1.0 -m "Initial dashboard with composition metrics"
git tag audit-v2.0 -m "Added live tracker + asset lineage"
```

View all versions: `git tag -l`

## Quick Reference

- **Account:** AliKhan_fico (FICO-1ES)
- **Commits:** Must be signed (SSH key configured)
- **Workflow:** Push to branch → PR to main (0 approvals needed, Jira check required)
