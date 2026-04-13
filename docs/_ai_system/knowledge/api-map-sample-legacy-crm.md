# API KNOWLEDGE BASE: sample-legacy-crm

> **Base URL:** `https://legacy-crm.sample.local/v2`
> **Version:** 0.9.0
> **Auth:** API Key (X-API-Key) via `X-API-Key: {api_key}`
> **Source:** docs/_ai_system/knowledge/specs/swagger-2.0-sample.json
> **Generated:** 2026-02-18T15:51:00Z
> **Aliases:** Legacy CRM, CRM API

---

## Contacts

### Create contact

* **Endpoint:** `POST /contacts`
* **Auth:** Required
* **Parameters:**
  | Name | In | Type | Required | Description |
  |------|----|------|----------|-------------|
  | body | body | object | Yes |  |

* **Request Body:**
```json
{
  "first_name": "string \u2014 value",
  "last_name": "string \u2014 value",
  "email": "string \u2014 value"
}
```

* **Response (success):**
```json
{
  "id": "string \u2014 value",
  "email": "string \u2014 value"
}
```

---
