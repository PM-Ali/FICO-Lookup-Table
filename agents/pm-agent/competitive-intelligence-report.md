# Decision Intelligence Platform — Competitive & Trend Report

**Generated:** 2026-05-23
**Source:** GitHub (120 repos analyzed via PM-Ali account)
**Traced:** Arize AX (project: fico-pm-agent)

---

## Key Findings

### 1. Real-Time Fraud Decisioning is Going Open-Source

**Marble** (checkmarble/marble, 525 stars) is the most direct open-source competitor to FICO's North Star platform:
- Real-time decision engine for **fraud and AML**
- Self-hosted, no-code rule engine
- Topics: fraud-detection, rule-engine, real-time, financial-services, compliance
- **Zero open issues** — actively maintained and polished
- Key community pain: Authentication/auth setup (similar to FICO NSIAM issues)

**Implication for FICO:** Enterprise customers evaluating alternatives now have a credible open-source option for rule-based fraud decisioning. FICO's moat is in the feature calculation engine (aggregation, time-windows, entity resolution) — not in the rule engine itself.

---

### 2. Feature Stores Are Table Stakes

**Feast** (feast-dev/feast, 7,049 stars) dominates the open-source feature store space:
- 353 open issues = massive community engagement
- Python-native, integrates with every ML platform
- Topics overlap directly with nsa-feature-management: feature-store, big-data, data-engineering

**Key community issues in Feast:**
- Real-time serving latency
- Feature freshness/staleness
- Streaming ingestion reliability
- Schema evolution

**Implication for FICO:** These are the same problems NSAFM-3329 (AMPS batching) and nsa-fm-cache solve. FICO's differentiation is **sub-millisecond in-process calculation** vs Feast's network-based serving. But FICO has no public story for this — customers don't know.

---

### 3. DMN Engines Face Scaling Challenges

**Common.DMN.Engine** (96 stars, C#) — the open-source DMN engine community reveals:
- **Memory leaks** in execution context (14 comments) — similar to FICO's concerns about slab allocators
- **Array/list inputs** highly requested (19 comments) — FICO already supports this via EntityKeyset
- **DMN 1.3 standard support** demanded — standards compliance matters to enterprise buyers

**Implication for FICO:** FICO's composition engine (TRAC) handles what DMN engines cannot — streaming aggregation + real-time entity resolution. But FICO doesn't position against DMN explicitly.

---

### 4. Chinese Market Has Strong Rule Engine Alternatives

**Radar** (wfh45678/radar, 1,601 stars) — Java-based real-time risk engine:
- Spring Boot + real-time rules
- Anti-fraud focused
- Active Chinese-language community
- Security vulnerability reported (open issue)

**Implication:** FICO faces competition in APAC from local open-source engines that are purpose-built for fraud rules.

---

### 5. Decision AI (RL-based) Is a Future Threat

**DI-engine** (opendilab/DI-engine, 3,618 stars) — reinforcement learning for decision-making:
- Autonomous decisioning via RL, not rules
- Covers what FICO calls "adaptive models" but fully automated
- 26 open issues, calling for contributors

**Implication:** The next generation of decisioning isn't rule-based — it's learned. FICO should watch this space for when RL models become production-safe enough for regulated industries.

---

## Competitive Landscape Map

| Competitor/Tool | Category | Stars | FICO Equivalent | FICO Advantage |
|----------------|----------|-------|-----------------|----------------|
| Marble | Fraud decision engine | 525 | TRAC + Rules | Enterprise scale, compliance |
| Feast | Feature store | 7,049 | nsa-feature-management | In-process, sub-ms latency |
| Radar | Risk engine (Java) | 1,601 | Rules/Scoring | Regulatory certifications |
| DI-engine | RL decisioning | 3,618 | Adaptive models | Production safety, auditability |
| Gandalf | Scoring tables | 103 | Feature authoring | Enterprise UX, permissions |
| DMN Engine | Rule tables | 96 | TRAC conditions | Streaming + entity resolution |

---

## Community Pain Points = FICO Opportunities

| Pain Point (from external repos) | Frequency | FICO Already Has | Gap |
|----------------------------------|-----------|------------------|-----|
| Auth/identity setup complexity | High | ForgeRock IAM | Better docs needed |
| Real-time feature freshness | High | AMPS pub/sub | Need to publish benchmarks |
| Memory leaks in execution | Medium | SlabAllocator (NSAFM-3363) | In progress |
| Rule versioning/rollback | Medium | Asset Store publishing | Not visible externally |
| Streaming ingestion reliability | High | AMPS + nsa-amps-support | NSAFM-3329 still unstable |
| No-code rule authoring | High | Feature authoring UI | UI maturity unclear |
| Self-hosted deployment | Growing | Helm/CBA | In progress (F1NFRA-8350) |

---

## Recommendations for North Star PM

1. **Publish FICO benchmarks** — Feast community argues about latency; FICO's in-process sub-ms is a differentiator nobody knows about
2. **Position against DMN** — FICO solves problems DMN engines can't (streaming aggregation, entity resolution). Write a comparison doc.
3. **Watch Marble closely** — 525 stars, zero issues, active development. If it hits 2K stars, enterprise buyers will evaluate it.
4. **Feature freshness story** — Feast's biggest issue is staleness. FICO's AMPS real-time pub/sub is the answer — but NSAFM-3329 must land first.
5. **RL/Adaptive decisioning roadmap** — DI-engine shows the direction. FICO needs a story for "what comes after rules."

---

## Data Sources

| Source | Method | Items |
|--------|--------|-------|
| GitHub Search API | PM-Ali token | 120 repos |
| Competitor deep-dive | Issue analysis | 6 repos, 50+ issues |
| Arize Tracing | OTLP HTTP | Spans exported |

---
*Cached at ~/.claude/pm-agent-cache/ for delta processing*
