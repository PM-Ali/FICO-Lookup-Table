# Priority Scoring Logic

## Scoring Algorithm

Each item receives a composite score based on multiple weighted signals:

```
score = (category_weight * 10)
      + (comments * 0.5)
      + (reactions * 1.0)
      + recency_bonus
      + activity_bonus
```

## Category Weights

| Category | Weight | Detection Keywords |
|----------|--------|-------------------|
| Security | 4x | security, sca, vulnerability, cve, blackduck, secret scan |
| Bug | 3x | bug, fix, broken, error, crash, fail, regression, defect |
| Performance | 3x | perf, performance, latency, tps, throughput, benchmark, slow |
| Deployment | 2x | deploy, helm, k8s, cba, namespace, pod, container, image, tekton |
| Feature | 1x | feature, add, implement, new, support, enable |
| Other | 0.5x | Everything else |

## Recency Bonus

Items updated within the last 30 days get a freshness bonus:

```
recency_bonus = (30 - days_since_update) * 0.1
```

Maximum bonus: 3.0 (updated today)
Zero bonus: items older than 30 days

## Activity Bonus

| Signal | Bonus |
|--------|-------|
| Has an open PR | +5 |
| 5+ commits in last 90 days | +3 |
| Multiple repos affected | +2 |

## Priority Tiers

| Tier | Score Range | Meaning | Action |
|------|-------------|---------|--------|
| P0 | >= 40 | Critical | Requires immediate action. Blocking delivery or causing risk. |
| P1 | 25-39 | High | Resolve this sprint. Significant impact on velocity or quality. |
| P2 | 15-24 | Medium | Planned work. Important but not blocking. |
| P3 | < 15 | Low | Backlog. Nice to have, tech debt, or future consideration. |

## JIRA Priority Mapping

JIRA priorities map directly to report priority influence:

| JIRA Priority | Score Influence |
|---------------|-----------------|
| 1 - Resolve Immediately | Minimum P0 (floor at 40) |
| 2 - High Attention | Minimum P1 (floor at 25) |
| 3 - Normal | No floor (scored normally) |
| 4 - Low | Cap at P2 (ceiling at 24) |

## Cross-Source Correlation

When the same ticket appears across multiple data sources, merge signals:

1. JIRA issue provides: priority, type, status, assignee, labels
2. GitHub PR provides: review comments, merge status, CI status
3. Git commits provide: activity volume, recency, contributors
4. Grafana provides: runtime impact evidence (latency spikes, error rates)

The highest score from any source wins, then add cross-source bonuses:
- Found in 2+ sources: +3
- Found in 3+ sources: +5

## Example Scoring

**NSAFM-3329 (AMPS Batching)**:
- Category: Performance (3x) = 30
- JIRA Priority: "1 - Resolve Immediately" = floor 40
- Commits: 13 (> 5) = +3
- Multiple repos: nsa-nshot + nsa-feature-management = +2
- Open PR: yes = +5
- Recency: updated today = +3
- **Final Score: 53 → P0**

**NSHOT-777 (Hotlist UI page issues)**:
- Category: Bug (3x) = 30
- JIRA Priority: "4 - Low" = ceiling 24
- Commits: 0 = +0
- Recency: old = +0
- **Final Score: 24 (capped) → P2**
