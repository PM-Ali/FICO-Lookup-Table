# Unprocessed Data Redesign — Design Spec

**Date:** 2026-05-20
**Status:** Approved for implementation
**File:** `data-management-v1.html`

---

## Purpose

Replace the current Unprocessed Data tab (donut charts + error counts) with a pattern-based queue management system. At scale (1,000+ failed records), users manage errors by approving AI-proposed fix rules per error pattern — not by fixing individual records. The goal is to deplete the unprocessed queue efficiently.

## Core Model

Failed records are grouped by **error pattern** (the type of failure, not individual records). The AI analyzes all failures, detects patterns, proposes transformation rules, and the user approves each rule as a batch operation. Approved rules apply across all matching records.

### Record Lifecycle

```
Initial Failure → Pending
       ↓
User approves fix rule → Submitted (to error-handling TRAC)
       ↓
TRAC validates → Validated (✓ Done, leaves queue)
       OR
TRAC rejects → Bounced (returns to queue, attempt count incremented)
```

### Three Pattern Categories

| Category | Icon | Description | User Action |
|----------|------|-------------|-------------|
| Auto-fixable | ⚡ | AI has a transformation rule with high confidence | Approve fix → batch apply |
| Manual | ✎ | AI cannot derive the correct value | User provides values manually |
| Infrastructure | ⚠ | Data is valid, server was the problem (500/503) | Retry as-is |

## UI Design

### Summary Cards (top)

Four cards showing queue state:
- **Total in Queue** — count of all pending/bounced records (red)
- **Error Patterns** — number of distinct failure types detected (purple)
- **AI Auto-Fixable** — records that can be batch-fixed with rules (blue)
- **Resolved Today** — records that passed validation and left the queue (green)

### Queue Depletion Bar

Horizontal progress bar with three segments:
- Green = validated/resolved
- Purple = submitted, awaiting validation
- Red = pending (not yet fixed)

Shows absolute counts next to each segment. The goal is to make the green segment fill 100%.

### AI Analysis Banner

When AI analysis completes, show a banner:
- AI icon + "Analysis Complete — N patterns detected"
- Summary: how many records, how many auto-fixable, confidence level
- Metadata: when analysis ran, which model

### Error Pattern Cards

Each pattern is a card showing:
- **Icon** — auto (⚡), manual (✎), or infrastructure (⚠)
- **Pattern name** — e.g., "Invalid Date Format"
- **Description** — what the error is and which fields are affected
- **Record count** — how many records match this pattern
- **Bounced count** — how many have been retried and failed again
- **Confidence badge** — AI confidence percentage (high/medium/low/N/A)
- **Actions** — "Approve Fix" (primary) or "Review" (ghost) or "Manual Review" or "Retry As-Is"

### Expanded Pattern Detail (on click/review)

When user expands a pattern card:
1. **AI Proposed Fix Rule** — shows the transformation:
   - Before value (red, strikethrough) → After value (green)
   - Regex or logic description
2. **Sample Records** — table of 5 representative records showing:
   - Ref #, Field, Current Value, Proposed Fix, Attempt count
   - "Show all N records →" link to expand full list
3. **Approve/Reject actions** at bottom of expanded area

### Resubmit Action Bar (bottom, sticky)

Aggregates all approved patterns:
- Shows count: "Ready to resubmit: X approved + Y infrastructure retries"
- TRAC target badge: "UnprocessedErrorHandler-v1"
- Single "Resubmit N Records" button
- Note: "If validation fails again, records return with incremented attempt count"

## Data Model

### Mock Data Structure

Since this uses mock data (no real backend), generate realistic failed records using the Bank composition payload schema:

```javascript
var MOCK_ERRORS = [
  {
    id: "TXN-20260519-a3f1",
    composition: "New-Bank-0001",
    attempts: 3,
    status: "bounced",        // pending | submitted | bounced | validated
    lastSubmitted: 1716220500000,
    lastError: "422 — date format rejected",
    errorFields: [
      {field: "debitDate", value: "2026/05/19", rule: "Invalid date format"},
      {field: "creditAcctSortCode", value: "ABC", rule: "Invalid sort code format"}
    ],
    payload: { /* full Bank payload */ }
  }
];
```

### Pattern Detection (Mock AI)

Group records by error rule/field combination:

```javascript
var PATTERNS = [
  {
    id: "pat-date-format",
    name: "Invalid Date Format",
    description: "debitDate / creditDate uses wrong separator or order",
    category: "auto",       // auto | manual | infra
    confidence: 98,
    recordCount: 412,
    bouncedCount: 38,
    fixRule: {
      type: "regex",
      transforms: [
        {from: /(\d{4})\/(\d{2})\/(\d{2})/, to: "$1-$2-$3"},
        {from: /(\d{2})-(\d{2})-(\d{4})/, to: "$3-$2-$1"}
      ]
    },
    affectedFields: ["debitDate", "creditDate"],
    status: "pending"       // pending | approved | applied
  }
];
```

### State Persistence

- Pattern approval state stored in `localStorage` keyed by composition ID
- Record status transitions tracked in memory (mock data resets on reload)
- Depletion progress calculated from record statuses

## Error Patterns (Pre-configured Mock)

| # | Pattern | Records | Category | Confidence | Fix Rule |
|---|---------|---------|----------|------------|----------|
| 1 | Invalid Date Format | 412 | auto | 98% | Regex: slash→dash, DD-MM-YYYY→YYYY-MM-DD |
| 2 | Missing Currency Code | 201 | auto | 99% | Default: "" → "USD" |
| 3 | Negative Transaction Amount | 187 | auto | 97% | Math.abs(value) |
| 4 | Invalid Enum (transactionType) | 156 | auto | 82% | Map: UNKNOWN→PAYMENT, OTHER→TRANSFER |
| 5 | Null Account Number | 128 | auto | 88% | Lookup from customerId |
| 6 | Invalid Sort Code Format | 72 | manual | N/A | User must provide XX-XX-XX |
| 7 | Duplicate Transaction Reference | 52 | manual | N/A | Generate new unique ref |
| 8 | Server Timeout (500) | 28 | infra | 100% | Retry unchanged |
| 9 | Service Unavailable (503) | 11 | infra | 100% | Retry unchanged |

## Payload Generation

Mock payloads use the same Bank composition schema as the Smoke Test feature:
- `debitAcctBankId`, `debitAcctBranchId`, `debitAcctSortCode`, `debitAcctCountry`
- `debitCurrencyCode`, `debitName`, `debitCustomerId`, `debitAcctNumber`
- `debitAmount`, `debitDate`
- `creditAcctBankId`, `creditAcctBranchId`, `creditAcctSortCode`
- `creditCurrencyCode`, `creditName`, `creditCustomerId`, `creditAcctNumber`
- `creditAmount`, `creditDate`
- `transactionReferenceNumber`, `transactionDate`, `transactionTime`
- `transactionAmount`, `transactionType`, `transactionCurrencyCode`
- `accessChannel`, `processingType`

Each mock record gets randomized realistic values with one or more fields corrupted according to its assigned error pattern.

## Resubmit Target

All resubmissions go to a dedicated error-handling TRAC:
- **Name:** UnprocessedErrorHandler-v1
- **Endpoint:** `POST /nsa-proxy/{deployment-id}/v1/ErrorReprocess`
- **Headers:** Authorization (user token), Content-Type, X-Dry-Run: false
- **Behavior:** For this mock implementation, simulate a response:
  - 80% chance: 200 OK (record moves to "validated")
  - 15% chance: 422 (record bounces back with new error)
  - 5% chance: 500 (record bounces back as infra failure)

## Interaction Flow

1. User opens Unprocessed Data tab
2. System loads mock data, runs pattern detection, displays pattern cards
3. User reviews a pattern → clicks "Review" → card expands showing AI proposal + sample records
4. User approves → pattern status changes to "approved", card gets green border
5. User clicks "Resubmit N Records" in the action bar
6. System simulates sending to TRAC (with mock delay)
7. Results come back:
   - Validated records move to "resolved" (green segment grows)
   - Bounced records return to queue with attempt count +1
   - Queue depletion bar updates
8. Patterns with all records resolved collapse/hide

## Scope

**In scope:**
- Replace existing Unprocessed Data tab content
- Pattern card UI with expand/collapse
- AI proposal display (mock — no real AI, pre-configured rules)
- Sample records table per pattern
- Approve/reject per pattern
- Bulk resubmit with simulated response
- Queue depletion progress bar
- Retry count tracking per record
- Bounce-back simulation
- Composition selector (filter by composition)
- Status filter (pending/submitted/bounced/validated)

**Out of scope (future):**
- Real AI/ML pattern detection (currently hardcoded patterns)
- Real TRAC endpoint integration (currently simulated)
- Manual inline editing of individual record fields
- Export/download of failed records
- Webhook/notification on queue depletion milestones
- Historical trend of queue depth over time

## Files Modified

1. `data-management-v1.html` — Replace Unprocessed Data tab content + JavaScript
2. `data-management.html` — Kept in sync with v1

## Mockup Reference

Working mockup: `http://localhost:8098/Data/mockup-unprocessed-v5.html`
