# FICO North Star Platform — PM Report

**Generated:** 2026-05-23 01:05 UTC
**Mode:** Full Analysis (GitHub + JIRA + Git Commits)
**Repos Analyzed:** 7 (FICO-1ES org)
**JIRA Projects:** NSAFM, NSHOT, TRAC
**Data Points:** 835 commits | 210 PRs | 16 GitHub issues | 150 JIRA issues

---

## Executive Summary

| Priority | Count | Signal |
|----------|-------|--------|
| **P0** | 8 | Critical bugs, P1 JIRA items blocking delivery |
| **P1** | 14 | High-attention deployment/perf/security items |
| **P2** | 22 | Active features, CBA migration, observability |
| **P3** | 52 | Backlog: UI defects, low-priority features, tech debt |

---

## Top Pain Points

### 1. AMPS Batching Instability — CRITICAL
**JIRA:** NSAFM-3329 (P1 - Resolve Immediately) | **Owner:** Ujwal Ranganeni
**Status:** Accepted (no merge after 13+ commits, 7 checkpoints)

`publishFlush` added May 6, removed May 13, still iterating. No fallback cache since CacheLib removal in Mar 2026. AMPS outage = total write failure with silent data loss via null-connection fallback.

**Recommendation:** Escalate. Define acceptance criteria. Establish rollback plan before next attempt.

---

### 2. TRAC Deployment Failures on CBA
**JIRA:** TRAC-3818 (P2 - High Attention) | **Owner:** Daniel Levy
**Also:** TRAC-3835 (SIGSEGV crashes), TRAC-3884 (Tekton pipeline failure), TRAC-3742 (ingestion eventually fails)

Deployment not working on cba0006. TRAC service crashes with libtcmalloc missing (TRAC-3839). The AMPS client image conflict (NSAFM-3344: 0.44→0.46→rollback) blocks multiple repos.

**Recommendation:** Stabilize CBA deployment before adding features. Image version alignment needed across repos.

---

### 3. No Performance Regression Gate
**JIRA:** TRAC-742 (P2 - Epic), NSAFM-3375 (Investigate performance issues)
**Git Signal:** Integration perf pipeline broken since Nov 2025

No automated perf gate on PRs. K6 VU slicing bug (TRAC-3610) may invalidate prior results. OPA repeatedly disabled for perf tests (TRAC-3093/3823) — results not production-representative.

**Recommendation:** Fix K6 pipeline, establish baseline TPS/latency with OPA enabled, add PR gate.

---

### 4. Security SCA Backlog
**GitHub:** 4 open SCA N-1 policy notifications (fico-bot) across nsa-composition, nsa-feature-management, nsa-feature-authoring, nsa-feature-hotlist-management
**JIRA:** TRAC-2862 (Fix/upgrade security issues)

Unresolved security components flagged by automated scans. No owner driving resolution.

**Recommendation:** Assign dedicated sprint to clear SCA backlog. Track as release gate.

---

### 5. Composition API Auth Issue
**JIRA:** TRAC-3899 (P2) | **Status:** Defined, Unassigned
The TRAC Composition API Endpoint honors the wrong token.

**Recommendation:** Security bug — assign immediately. Potential auth bypass.

---

### 6. 50K Hotlist Upload Timeout
**JIRA:** NSHOT-2070 | **Git:** Commit in nsa-feature-hotlist-management
Gateway timeout error uploading 50,000 hotlist entries. Scalability blocker for production fraud workloads.

**Recommendation:** Investigate streaming/chunked upload. Critical for enterprise customers.

---

## High-Priority JIRA Items (P1/P2)

### P1 — Resolve Immediately

| Key | Summary | Status | Owner |
|-----|---------|--------|-------|
| NSAFM-3329 | Re-implement Client Side Batching in AMPS | Accepted | Ujwal Ranganeni |

### P2 — High Attention (30 items, top 15 shown)

| Key | Type | Summary | Status | Owner |
|-----|------|---------|--------|-------|
| NSHOT-1539 | Story | Define AMPS EBS Snapshot Strategy & DB Sizing | Accepted | Brant Peuser-Lunday |
| TRAC-3409 | Story | Assess GTS RHEL 10 Base Image for TRAC | In Progress | Timothy Banks |
| TRAC-3961 | SR | build-trac TaskRun fails intermittently (sccache) | Defined | Unassigned |
| NSAFM-3114 | Story | FeatureValueBoolean BTS change causing composition to fail | Accepted | Joe Seda |
| TRAC-3818 | SR | Deployment not working in cba0006 | Accepted | Daniel Levy |
| TRAC-3148 | Task | TRAC Auth - Standardize Helm Decomposition | In Progress | Himanshu Ranjan |
| NSAFM-3021 | Story | NSAFM Authoring - Standardize Helm Decomposition | In Test | Manoj Gupta |
| TRAC-2916 | Story | Remediate identity propagation for NSIAM AuthN | Accepted | Mudit Gupta |
| NSAFM-3340 | SR | Honor x-user-id | Accepted | Girish Bhadhara |
| NSAFM-3121 | Epic | Implement Resource Tagging Standard v2.5 | Accepted | Rajesh K. |
| TRAC-881 | Story | TRAC Handling of Multiple Asset Operations | In Progress | Rob Zumwalt |
| TRAC-742 | Epic | Transactional Fraud latency optimization test | In Progress | Daniel Levy |
| TRAC-3742 | SR | Deploying composition with ingestion eventually fails | Accepted | Daniel Levy |
| TRAC-3702 | Story | [PT2] Update K6 to run generated payloads from file | Accepted | Suprakash Das |
| NSAFM-3375 | Spike | Investigate performance issues | Accepted | Joe Seda |

---

## Performance-Specific Backlog

| Key | Summary | Status | Owner |
|-----|---------|--------|-------|
| TRAC-3966 | [PT4] Grafana Dashboard for Deployment Identity | In Progress | Yevhen Pustovit |
| TRAC-3616 | [PT4] Grafana Dashboard for Perf Test Runs | In Progress | Yevhen Pustovit |
| TRAC-3969 | [PT4] Documentation & Navigation for Perf Tests | Defined | Unassigned |
| TRAC-3968 | [PT4] Grafana Dashboard for Test Outcome | Defined | Unassigned |
| TRAC-3967 | [PT4] Grafana Dashboard for Test Correlation | Defined | Unassigned |
| TRAC-3608 | Phase 4 Performance Testing | Ready | Rob Zumwalt |
| NSAFM-3447 | Support Ongoing TRAC Performance Testing | In Progress | Joao Cruz |
| NSAFM-3446 | Collaborative perf testing with TRAC Execution (M1) | In Progress | Sachin Kulkarni |
| TRAC-3929 | Fix K6 perf test cases for BFF | Defined | Rakesh Kumar |
| TRAC-3933 | Create Agent to run/fix failed Perf K6 tests | Defined | Rakesh Kumar |

### Active Performance Work (from Git)

| Ticket | Description | Commits | Risk |
|--------|-------------|---------|------|
| NSAFM-3363 | SlabAllocator, WorkerPool, InlinedVector, traffic generator | 16 | Low (merged) |
| NSAFM-3329 | AMPS client-side batching reimplementation | 13 | **HIGH** |
| TRAC-3349 | Composition debug traces + load test fixes | 77 | Medium |
| TRAC-3093 | OPA disable for perf testing + Dapr configs | 33 | Medium |
| NSAFM-3344 | TRAC/AMPS client image upgrade | 8 | **HIGH** |

---

## Feature Asks & New Ideas

### From JIRA (Open Epics & Stories)

| Key | Type | Summary | Priority | Owner |
|-----|------|---------|----------|-------|
| NSAFM-3236 | Epic | Custom Event integration with TRAC phase 2 | Normal | Alex Tomlinson |
| NSAFM-3302 | Epic | FM QA - M1 Execution / Platform GA | Normal | James Moon |
| TRAC-3782 | Epic | Keyboard Shortcut Set for canvas operations | None | Unassigned |
| NSAFM-3400 | Story | Features gRPC APIs for new conceptual model | Normal | Girish Bhadhara |
| TRAC-3870 | Story | BE - gRPC client for feature service | None | Kunal Choukse |
| TRAC-3936 | Story | Expression MFE integration with code editor | None | Aman Gupta |
| TRAC-3955 | Story | Cutting over to CBA environment | None | Daniel Levy |
| NSHOT-2094 | Story | Onboard new MLC environments; Merge refactored branch | None | Sergey Leonovich |
| NSAFM-3418 | Story | FM: Onboard new MLC environments | None | Sergey Leonovich |
| NSAFM-3488 | Story | Allow NSAFM_DB_TYPE_OVERRIDE | Normal | Joe Seda |

### From JIRA Backlog (Future Features)

| Key | Type | Summary | Owner |
|-----|------|---------|-------|
| TRAC-1270 | Epic | Define conditional looping in a composition | Davis Varghese |
| TRAC-25 | Epic | Create a Transactional Composition Template | Davis Varghese |
| TRAC-28 | Epic | Share a Transactional Composition | Davis Varghese |
| TRAC-29 | Epic | Bring Your Own Stages | Davis Varghese |
| TRAC-1255 | Epic | Execution support of localization | Onyinye Airemen |
| NSHOT-55 | Epic | Design Data Sharing across Organization (OU) | Unassigned |
| NSHOT-96 | Epic | Enable metering for billing | Dmytro Sydorchenko |
| NSAFM-3153 | Story | Replace spinlock mechanism with queue | Ujwal Ranganeni |
| NSAFM-1248 | Story | One-shot readonly features | Kishore Kumar V. |
| NSAFM-3251 | Story | Define optimal thread/connection pool config | Alex Tomlinson |
| NSAFM-3250 | Story | Composition-scoped thread/connection pools | Alex Tomlinson |
| NSAFM-539 | Story | Allow composite entities in EntityKeyset | Joe Seda |

### Ideas from Analysis

Based on commit patterns, PR activity, and gaps:

1. **Automated Perf Regression Agent** (TRAC-3933 already defined) — K6 agent that runs on every deployment and auto-creates defects
2. **AMPS Connection Pool Abstraction** — Repeated reconnection rewrites (NSHOT-541, 1128, NSAFM-1680, 3146) suggest need for stable connection pool library
3. **Feature Value Caching Layer** — nsa-fm-cache (TieredCache) is actively being built (NSAFM-3061, 47 commits) but not yet integrated into production path
4. **Cross-Repo Image Alignment Tool** — NSAFM-3344 pain shows need for automated version alignment across repos sharing TRAC base image
5. **End-to-End Transaction Tracing** — OTel work is active (NSAFM-3367, 2977, 3345) but no single dashboard showing full transaction latency path

---

## Open Defects

| Key | Summary | Status | Owner |
|-----|---------|--------|-------|
| TRAC-3946 | Minimap position wrong when bottom panel expanded | In Test | Shashidhar Pattar |
| TRAC-2992 | Features Tab not auto-selected when selecting feature | Accepted | Debanjan Saha |
| TRAC-2732 | Message mismatch in CBA Env for no endpoint found | Accepted | Debanjan Saha |
| NSHOT-777 | Issues with Hotlist Management UI page | Accepted | Ayush Thakur |
| TRAC-2362 | BFF not propagating request/response BTC transformation | Accepted | Saurabh Yadav |
| NSHOT-1262 | Long values text hides other column values | Accepted | Anilkumar Kapala |
| NSHOT-1123 | Hotlist Entry UI filter not working for to/from only | Accepted | Anilkumar Kapala |
| NSHOT-970 | Metering event - toggle logged as updated | Accepted | Gaurav Shukla |

---

## Deployment Pipeline Status

| Area | Status | Details |
|------|--------|---------|
| Helm Decomposition | **In Progress** | NSAFM-3021 (In Test), TRAC-3148 (In Progress), NSHOT-1753 (In Test) |
| CBA Registration | Active | F1NFRA-8350, TRAC-3193 (IDP Catalog update) |
| RHEL 10 Base Image | In Progress | TRAC-3409 assessing GTS RHEL 10 for TRAC |
| Grafana DAC | Done | NSHOT-2031, NSAFM-3166 dashboards deployed |
| OTel Compliance | Active | NSAFM-3252, NSAFM-3345, NSAFM-3367 |
| K6 Perf Testing (PT4) | In Progress | 5 stories defined (TRAC-3966-3969) |
| Identity/Auth | In Progress | TRAC-2916 (NSIAM), NSAFM-3340 (x-user-id) |
| CBA Environment | Blocked | TRAC-3818 (deploy not working), TRAC-3835 (SIGSEGV) |

---

## Open PRs Requiring Human Review

| Repo | PR | Author | Title | Theme |
|------|-----|--------|-------|-------|
| nsa-composition | #718 | Sergey L. | TRAC-3965: CPU-pinning nodegroup | Perf |
| nsa-composition | #696 | Kishore V. | NSAFM-3344: Use latest amps-client workaround | Deployment |
| nsa-feature-management | #1087 | John Finley | NSAFM-3363: HPX Worker Pools | Perf |
| nsa-feature-management | #1085 | Huy Nguyen | NSAFM-3502: fix workflow errors | CI |
| nsa-feature-management | #1079 | Joe Seda | NSAFM-3488: DB override | Feature |
| nsa-feature-management | #1064 | Medlyn Chen | NSAFM-3367: otel submod | Observability |
| nsa-feature-management | #1059 | Lalit Gangwar | NSHOT-1657: Hotlist Custom Resource generation | Feature |
| nsa-feature-management | #986 | Sergey L. | NSAFM-2898: CBA Helm chart refactor | Deployment |
| nsa-feature-authoring | #516 | Girish B. | NSAFM-3400: gRPC APIs for new model | Feature |
| nsa-nshot | #452 | Huy Nguyen | Fail WF on amps probe | CI |
| nsa-nshot | #368 | Sergey L. | NSHOT-1682: CBA Helm chart refactor | Deployment |
| nsa-nshot | #438 | Kishore V. | NSAFM-3344: update submodule | Deployment |

---

## Known Risks

| # | Risk | Likelihood | Impact | Mitigation |
|---|------|-----------|--------|------------|
| 1 | AMPS outage = total write failure (no cache) | Medium | Critical | Implement fallback or restore CacheLib |
| 2 | 3s batch timeout ceiling for fraud scoring | High | High | NSAFM-3329 batching work (in progress) |
| 3 | Perf results invalid (OPA disabled, K6 bug) | High | Medium | Fix K6, test with OPA enabled |
| 4 | CBA deployment instability | High | High | Stabilize TRAC-3818/3835 before new features |
| 5 | Wrong token honored on API endpoint | Medium | Critical | Fix TRAC-3899 (auth bypass risk) |
| 6 | TRAC image version fragmentation | High | Medium | Cross-repo alignment automation |

---

## Data Sources

| Source | Status | Items |
|--------|--------|-------|
| GitHub Issues | OK | 16 |
| GitHub PRs | OK | 210 (35 open) |
| GitHub Discussions | N/A | Not enabled on repos |
| Git Commits (90d) | OK | 835 across 182 JIRA tickets |
| JIRA (direct) | **CONNECTED** | 150 issues (50 recent + 30 P2 + 20 perf + 20 defects + 30 features) |
| Grafana | BLOCKED | Network/Zscaler (requires VPN) |
| Confluence | Available | Authenticated, not yet queried |

---

## How to Re-Run

```bash
# Full refresh (GitHub + caches JIRA snapshot)
"/c/Program Files/Python314/python.exe" ~/.claude/pm-agent-cache/run-pm-agent.py --full

# Delta mode (only changes since last run)
"/c/Program Files/Python314/python.exe" ~/.claude/pm-agent-cache/run-pm-agent.py

# Report from cache only (no API calls)
"/c/Program Files/Python314/python.exe" ~/.claude/pm-agent-cache/run-pm-agent.py --report
```

For JIRA refresh, ask Claude: "Run the PM agent with JIRA refresh"

---

*Next run will process only the delta. Cache location: `~/.claude/pm-agent-cache/`*
