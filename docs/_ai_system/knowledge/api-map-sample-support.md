# API KNOWLEDGE BASE: sample-support

> **Base URL:** `https://support.sample.local/api`
> **Version:** 2.0.0
> **Auth:** API Key (X-API-Key) via `X-API-Key: {api_key}`
> **Source:** docs/_ai_system/knowledge/specs/openapi-3.1-sample.json
> **Generated:** 2026-02-18T15:51:00Z
> **Aliases:** Support API, Sample Support

---

## Tickets

### List tickets

* **Endpoint:** `GET /tickets`
* **Auth:** Required
* **Parameters:**
  | Name | In | Type | Required | Description |
  |------|----|------|----------|-------------|
  | priority | query | string | No | Optional priority filter |

* **Response (success):**
```json
{
  "items": [
    {
      "ticket_id": "string \u2014 value",
      "subject": "string \u2014 value",
      "priority": "string \u2014 value"
    }
  ]
}
```

---
