# Fraud Watchlist — Functional Specification v1.0

**Date:** 2026-03-29
**Author:** Ali Khan
**Status:** Draft
**Platform:** FICO Platform / IRIS Design System

---

## 1. Overview & Objectives

### Problem Statement
Financial institutions need to screen incoming applications against known fraud entities in real-time and retrospectively. Current workflows rely on manual list management, rigid matching rules, and lack simulation capabilities — resulting in high false positive rates and missed fraud.

### Objective
Provide a self-service UI for fraud analysts to author, test, and deploy matching strategies that screen incoming applications (defined by BTS) against a Fraud Watchlist using configurable fuzzy matching, weighted scoring, and threshold-based alerting.

### Target Users
| Persona | Role | Primary Use |
|---------|------|-------------|
| **Fraud Analyst** | Configures matching strategies, reviews alerts | Day-to-day strategy authoring, threshold tuning, simulation |
| **Compliance Officer** | Approves strategies, audits decisions | Reviews published strategies, audit trails |
| **Data Operations** | Manages watchlist data, uploads, quality | Bulk uploads, individual record entry, data hygiene |

### Success Metrics
- Reduce false positive rate by 40-60% through configurable thresholds
- Screen incoming applications in <200ms per record
- Enable retrospective screening within minutes of watchlist update
- Self-service strategy authoring (no developer involvement)

---

## 2. Feature Specifications

### F1: Watchlist Management

**Description:** Create, upload, search, edit, and manage Fraud Watchlist records.

#### F1.1: Bulk Upload
- Drag-and-drop CSV/Excel file upload
- Auto-detect columns from file headers
- Column mapping preview before import
- Duplicate detection (warn on matching Name+DOB)
- Import summary: records added, duplicates skipped, errors

#### F1.2: Individual Record Entry
| Field | Type | Required | Validation |
|-------|------|----------|------------|
| First Name | Text | Yes | Min 1 char, max 100 |
| Last Name | Text | Yes | Min 1 char, max 100 |
| Date of Birth | Date | No | Valid date, not future |
| Address | Text | No | Max 500 chars |
| City | Text | No | Max 100 chars |
| Country | Enum | No | ISO 3166-1 alpha-2 |
| ID Number | Text | No | Max 50 chars |
| Phone | Text | No | E.164 format preferred |
| Email | Text | No | Valid email format |
| Risk Level | Enum | Yes | High / Medium / Low |
| Notes | Text | No | Max 2000 chars |
| Source | Text | No | Origin of the record |

#### F1.3: Search & Edit
- Full-text search across all fields
- Filter by Risk Level, Country, Date Added
- Inline edit with save/cancel
- Soft delete with audit trail

#### F1.4: Upload History
- Table: Upload date, filename, record count, uploaded by, status
- Download original file

#### Acceptance Criteria — F1
- **Given** a fraud analyst has a CSV with 500 records, **when** they upload it, **then** all valid records are imported within 30 seconds with a summary of successes/failures
- **Given** a user fills the individual record form, **when** they click "Add to Watchlist", **then** the record appears in the preview table immediately
- **Given** a record exists, **when** a user searches by partial name, **then** matching records appear within 1 second

---

### F2: BTS Field Mapping

**Description:** Map incoming application fields (Business Term Set) to Fraud Watchlist columns.

#### Schema
| BTS Term | Display Name | Type | Example |
|----------|-------------|------|---------|
| bts:firstName | First Name | Text | John |
| bts:lastName | Last Name | Text | Smith |
| bts:dateOfBirth | Date of Birth | Date | 1990-05-15 |
| bts:addressLine1 | Address Line 1 | Text | 123 Main St |
| bts:addressLine2 | Address Line 2 | Text | Apt 4B |
| bts:city | City | Text | New York |
| bts:country | Country | Enum | US |
| bts:nationality | Nationality | Enum | US |
| bts:idCard | ID Card | Text | A12345678 |
| bts:gender | Gender | Enum | M / F |
| bts:phone | Phone | Text | +1-555-0123 |
| bts:email | Email | Text | john@example.com |
| bts:accountNumber | Account Number | Text | 9876543210 |

#### Mapping Rules
- Each BTS term maps to zero or one Watchlist field
- "Required for match" flag per mapping — if checked, this field MUST match for the record to score
- "Apply to all lists" toggle — reuse same mapping across multiple watchlists
- Unmapped BTS terms generate amber warnings (not blocking)

#### Acceptance Criteria — F2
- **Given** a BTS with 13 terms and a Watchlist with 12 columns, **when** the user opens field mapping, **then** all BTS terms are listed with dropdown selectors for watchlist fields
- **Given** a mapping is incomplete, **when** unmapped terms exist, **then** amber warnings are shown but do not block progression

---

### F3: Matching Rules Configuration

**Description:** Configure per-field fuzzy matching algorithms, weights, and cardinality rules.

#### F3.1: Algorithm Selection (per field)
| Algorithm | Best For | Description |
|-----------|----------|-------------|
| Exact Match | IDs, country codes | Byte-for-byte equality |
| Levenshtein Distance | Addresses, general text | Edit distance (insertions, deletions, substitutions) |
| Jaro-Winkler | Names | Weighted for prefix similarity |
| Soundex | Names (English) | Phonetic encoding |
| Double Metaphone | Names (multilingual) | Advanced phonetic for multiple languages |
| N-Gram | Names, addresses | Character subsequence overlap |
| Cosine Similarity | Long text, addresses | Vector-space text comparison |
| Custom Regex | Structured IDs | User-defined pattern matching |

#### F3.2: Field Weights
- Slider per field: 0% to 100%
- Auto-normalize: when one slider moves, others adjust proportionally to total 100%
- Manual mode: user controls all sliders independently (warning if ≠ 100%)
- Default weights: Name 40%, DOB 20%, Country 15%, ID 15%, Address 10%

#### F3.3: Match Cardinality
- **Minimum fields to match**: configurable slider (1 to N mapped fields)
- **Single-element match** (1 field): lower confidence → Review queue
- **Multi-element match** (2+ fields): higher confidence → Alert queue
- Auto-boost: when 3+ fields match, add +10% to overall score

#### Acceptance Criteria — F3
- **Given** 6 mapped fields, **when** the user sets different algorithms per field, **then** each field uses its assigned algorithm during screening
- **Given** weights total 95%, **when** auto-normalize is ON, **then** weights adjust to total 100%
- **Given** minimum fields = 2, **when** only 1 field matches, **then** the result is auto-dismissed regardless of score

---

### F4: Transposition Rules

**Description:** Handle common data entry variations and transpositions.

| Rule | Field | Description | Example |
|------|-------|-------------|---------|
| DD/MM Swap | DOB | Treat 05/15/1990 same as 15/05/1990 | May 15 ↔ 15th May |
| ±N Days | DOB | Fuzzy date tolerance | ±2 days around DOB |
| Year Transposition | DOB | Digit swap in year | 1990 ↔ 1909 |
| First/Last Swap | Name | Reversed name order | "John Smith" ↔ "Smith John" |
| Initial Matching | Name | J. Smith matches John Smith | Initials to full |
| Abbreviation Expansion | Address | St→Street, Ave→Avenue, Blvd→Boulevard | 123 Main St ↔ 123 Main Street |

#### Acceptance Criteria — F4
- **Given** DOB swap is enabled, **when** incoming DOB is 05/15/1990 and watchlist has 15/05/1990, **then** they match with Exact+Swap score
- **Given** initial matching is enabled, **when** "J. Smith" is screened against "John Smith", **then** a match is returned

---

### F5: Threshold & Alert Configuration

**Description:** Define scoring zones that determine the outcome of each screening match.

#### Three Zones
| Zone | Default Range | Action | Color |
|------|--------------|--------|-------|
| Dismiss | 0% – 40% | Auto-clear, no action needed | Green |
| Review | 40% – 80% | Routed to analyst review queue | Yellow/Amber |
| Alert | 80% – 100% | Auto-flagged as potential match | Red |

#### Rules
- Zone boundaries are configurable via draggable markers on a gradient bar
- Multi-element boost: when cardinality ≥ 3, score receives +10% bonus
- Per-list override: different lists can have different thresholds
- Audit: every threshold change is logged with user, timestamp, old/new values

#### Acceptance Criteria — F5
- **Given** thresholds are Dismiss <40, Review 40-80, Alert >80, **when** a match scores 75%, **then** it is routed to Review queue
- **Given** 4 fields match with a raw score of 72%, **when** multi-element boost is enabled, **then** final score is 82% → Alert

---

### F6: Stop Words

**Description:** Ignore common words/titles that add noise to matching.

#### Predefined Lists
| Category | Words | Default |
|----------|-------|---------|
| Titles | Mr, Mrs, Ms, Dr, Prof, Sir, Lord | ON |
| Legal Suffixes | Ltd, Inc, LLC, GmbH, Corp, PLC, SA | ON |
| Common Words | The, Of, And, For, In, At, To | OFF |

#### Custom
- Free-text entry for custom stop words (comma-separated)
- Per-field toggle: apply to Name only, Address only, or All text fields
- Preview panel: shows "before" and "after" stop word removal

#### Acceptance Criteria — F6
- **Given** Titles is ON, **when** "Mr. John Smith" is screened against "John Smith", **then** the title is stripped and names match at 100%

---

### F7: Real-time Screening

**Description:** Screen each incoming application as it arrives against the Fraud Watchlist.

- Triggered automatically on new application intake
- Latency target: <200ms per application
- Results: match score, matched record(s), outcome (Dismiss/Review/Alert)
- Alert routing: alerts appear in analyst review queue with full context

---

### F8: Retrospective Screening

**Description:** Re-screen historical applications against the latest Fraud Watchlist.

#### Lookback Options
| Period | Description |
|--------|-------------|
| 30 days | Last month of applications |
| 60 days | Last 2 months |
| 90 days | Last quarter |
| 1 year | Full year |
| Custom | User-defined date range |

#### Workflow
1. User selects lookback period
2. System shows impact preview: "~X applications will be re-screened, estimated Y alerts"
3. User confirms → batch job runs
4. Results appear in alert queue tagged as "Retrospective"

#### Acceptance Criteria — F8
- **Given** a new entity is added to the Fraud Watchlist today, **when** retrospective screening runs for 90 days, **then** all applications from the last 90 days are screened against the updated watchlist
- **Given** retrospective results, **when** alerts are generated, **then** they are clearly tagged as "Retrospective" in the review queue

---

### F9: Simulation & Testing

**Description:** Test a matching strategy with sample data before publishing.

#### Inputs
- Sample transaction form (manual entry) or JSON paste
- Pre-filled demo transaction available

#### Outputs
- Overall match score with color-coded outcome
- Per-field breakdown: BTS value, Watchlist value, algorithm used, individual score
- Top 3 matched watchlist records
- Estimated metrics: hit rate, false positive rate (based on sample)
- Retrospective preview: estimated re-screening impact

#### Acceptance Criteria — F9
- **Given** a sample transaction, **when** "Run Simulation" is clicked, **then** results appear within 2 seconds showing field-by-field breakdown
- **Given** simulation results, **when** user adjusts thresholds and re-runs, **then** outcomes reflect the new thresholds

---

### F10: Strategy Lifecycle

| Status | Description | Allowed Actions |
|--------|-------------|----------------|
| Draft | Work in progress | Edit, Simulate, Publish, Delete |
| Published | Active in production | Edit (creates new draft version), Archive |
| Archived | Deactivated | Restore to Draft, Delete |

- **Version history**: each publish creates a new version with changelog
- **Export**: download strategy config as JSON for backup/migration
- **Audit trail**: every action logged with user, timestamp, action type

---

## 3. Data Models

### Fraud Watchlist Record
```json
{
  "id": "uuid",
  "firstName": "string",
  "lastName": "string",
  "dateOfBirth": "date",
  "address": "string",
  "city": "string",
  "country": "string (ISO 3166-1)",
  "idNumber": "string",
  "phone": "string",
  "email": "string",
  "riskLevel": "HIGH | MEDIUM | LOW",
  "notes": "string",
  "source": "string",
  "createdAt": "datetime",
  "createdBy": "string",
  "updatedAt": "datetime"
}
```

### Matching Strategy Config
```json
{
  "id": "uuid",
  "name": "string",
  "description": "string",
  "owner": "string",
  "status": "DRAFT | PUBLISHED | ARCHIVED",
  "version": "number",
  "screeningMode": "REALTIME | RETROSPECTIVE | BOTH",
  "retrospectiveLookback": "30D | 60D | 90D | 1Y | CUSTOM",
  "watchlistId": "uuid",
  "fieldMappings": [
    {
      "btsField": "string",
      "watchlistField": "string",
      "required": "boolean",
      "fieldType": "TEXT | DATE | NUMERIC | ENUM"
    }
  ],
  "matchingRules": [
    {
      "btsField": "string",
      "algorithm": "EXACT | LEVENSHTEIN | JARO_WINKLER | SOUNDEX | DOUBLE_METAPHONE | NGRAM | COSINE | REGEX",
      "weight": "number (0-100)",
      "transpositions": {
        "ddMmSwap": "boolean",
        "dayTolerance": "number",
        "yearTransposition": "boolean",
        "nameSwap": "boolean",
        "initialMatching": "boolean",
        "abbreviationExpansion": "boolean"
      }
    }
  ],
  "cardinality": {
    "minimumFieldsToMatch": "number",
    "multiElementBoost": "number (percentage)"
  },
  "thresholds": {
    "dismissBelow": "number (0-100)",
    "reviewBetween": { "min": "number", "max": "number" },
    "alertAbove": "number (0-100)"
  },
  "stopWords": {
    "titles": "boolean",
    "legalSuffixes": "boolean",
    "commonWords": "boolean",
    "custom": ["string"]
  },
  "createdAt": "datetime",
  "updatedAt": "datetime",
  "publishedAt": "datetime"
}
```

### Simulation Result
```json
{
  "overallScore": "number (0-100)",
  "outcome": "DISMISS | REVIEW | ALERT",
  "matchedRecords": [
    {
      "watchlistRecordId": "uuid",
      "score": "number",
      "fieldBreakdown": [
        {
          "btsField": "string",
          "btsValue": "string",
          "watchlistValue": "string",
          "algorithm": "string",
          "fieldScore": "number"
        }
      ]
    }
  ],
  "cardinality": "number (fields matched)",
  "boostApplied": "boolean",
  "processingTimeMs": "number"
}
```

---

## 4. API Contracts

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/v1/watchlists | Create new watchlist |
| POST | /api/v1/watchlists/:id/upload | Bulk upload records (CSV) |
| POST | /api/v1/watchlists/:id/records | Add individual record |
| GET | /api/v1/watchlists/:id/records | Search/list records (paginated) |
| PUT | /api/v1/watchlists/:id/records/:rid | Update record |
| DELETE | /api/v1/watchlists/:id/records/:rid | Soft-delete record |
| GET | /api/v1/watchlists/:id/history | Upload history |
| POST | /api/v1/strategies | Create matching strategy |
| GET | /api/v1/strategies/:id | Get strategy config |
| PUT | /api/v1/strategies/:id | Update strategy |
| POST | /api/v1/strategies/:id/simulate | Run simulation |
| POST | /api/v1/strategies/:id/publish | Publish strategy |
| POST | /api/v1/strategies/:id/archive | Archive strategy |
| POST | /api/v1/strategies/:id/retrospective | Trigger retrospective screening |
| GET | /api/v1/strategies/:id/versions | Version history |
| GET | /api/v1/strategies/:id/export | Export config as JSON |

---

## 5. Non-Functional Requirements

| Requirement | Target |
|-------------|--------|
| Screening latency | <200ms per record (real-time) |
| Bulk upload | 100,000 records in <60 seconds |
| Watchlist capacity | Up to 1M records |
| Retrospective throughput | 100,000 applications/hour |
| Simulation response | <2 seconds |
| Availability | 99.9% uptime |
| Audit trail | Every action logged (immutable) |
| RBAC | Role-based: Analyst (edit), Officer (approve), Admin (manage) |
| Data encryption | AES-256 at rest, TLS 1.3 in transit |
| Compliance | SOC 2 Type II, ISO 27001 |

---

## 6. UI Wireframe Reference

The interactive HTML prototype is at:
`C:\Users\AliKhan\Lookup Table\authoring-matching-strategy-v1.html`

Built with IRIS design tokens, dark mode, fds-icons, Outfit font, 6-step stepper wizard.

---

*© 2026 Fair Isaac Corporation. All rights reserved.*
