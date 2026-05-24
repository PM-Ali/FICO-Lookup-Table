---
name: hotlist-agents
description: Use when running hotlist management tests with Agent A and/or Agent B, creating hotlist entries, or testing the hotlist API on the FICO EX (exusw2-d-nsci-0004) environment. Triggers on "hotlist agent", "Agent A", "Agent B", "hotlist test", "create hotlist entry", "run hotlist agents".
---

# Hotlist Agents

Run hotlist management API tests using two service accounts (Agent A and Agent B) against the FICO Platform EX environment.

## Credentials

| | Agent A | Agent B |
|---|---|---|
| **Username** | `Hotlist-Agent-A` | `Hotlist-Agent-B` |
| **Password** | `fCkLm5ew4qsoqlg39tUKm4dgHCZJV5P5DD3B6UnNu7MjVrBhvlEDmFgI8IEyUkQ9` | `JF9RexlIIxIkVatEntflw0Ak7TUZw761B3y0EJC2zOOWDXD4uxrBhx3hZfRrqD73` |

## Endpoints

| Purpose | URL |
|---|---|
| **Token** | `https://openam-fico-usw2-staging.id.forgerock.io/am/oauth2/alpha/access_token` |
| **Hotlist BFF** | `https://hotlist-management-ui-exftr-exusw2-d-nsci-0004.us-1-dev.aws.ficosoftware.com` |
| **Entries API** | `{BFF}/api/hotlistmanagement/v1/{hotlistId}/entries` |
| **Default Hotlist** | `SuspectIP_1779284853553` |

## Workflow

### Step 1: Get Access Token

```bash
curl -sk -X POST \
  'https://openam-fico-usw2-staging.id.forgerock.io/am/oauth2/alpha/access_token' \
  -H 'Content-Type: application/x-www-form-urlencoded' \
  -d 'grant_type=client_credentials&scope=default' \
  -d 'client_id=<USERNAME>' \
  -d 'client_secret=<PASSWORD>'
```

Response contains `access_token` (valid for 1 hour).

### Step 2: Create Hotlist Entry

**Important:** Auth is via `Cookie` header, NOT `Authorization: Bearer`.

```bash
curl -sk -X POST \
  'https://hotlist-management-ui-exftr-exusw2-d-nsci-0004.us-1-dev.aws.ficosoftware.com/api/hotlistmanagement/v1/SuspectIP_1779284853553/entries' \
  -H 'Content-Type: application/json' \
  -H 'Cookie: access_token=<TOKEN>' \
  -d '{
    "key": "100101",
    "active": false,
    "validFrom": "2026-05-20T16:00:00Z",
    "validTo": "2026-12-01T09:34:36Z",
    "values": ["IN", "US"],
    "comments": "e1 new"
  }'
```

## Running Both Agents (Test Mode)

When running a test with both agents:

1. Get token for Agent A
2. Get token for Agent B
3. Run both in parallel (or sequential) creating entries with unique keys
4. Verify both entries created successfully

Use unique keys per agent to avoid conflicts (e.g., Agent A: `A_<timestamp>`, Agent B: `B_<timestamp>`).

## Validation Rules

- `validFrom` must be in the future (not past)
- `validFrom` must be before `validTo`
- `values` must not be empty or exceed 3000 characters
- `key` must be unique within the hotlist

## Common Errors

| Error | Cause | Fix |
|---|---|---|
| `{"status":"Unauthorized"}` | Used Bearer header instead of Cookie | Pass token as `Cookie: access_token=<token>` |
| `Invalid date range` | `validFrom` is in the past | Use a future datetime |
| `409 Conflict` | Key already exists | Use a unique key |
