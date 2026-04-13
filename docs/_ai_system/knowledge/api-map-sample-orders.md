# API KNOWLEDGE BASE: sample-orders

> **Base URL:** `https://api.sample.local/v1`
> **Version:** 1.0.0
> **Auth:** Bearer token via `Authorization: Bearer {token}`
> **Source:** docs/_ai_system/knowledge/specs/openapi-3.0-sample.json
> **Generated:** 2026-02-18T15:51:00Z
> **Aliases:** Orders API, Sample Orders

---

## Orders

### Create order

* **Endpoint:** `POST /orders`
* **Auth:** Required
* **Request Body:**
```json
{
  "customer_id": "string \u2014 Customer identifier",
  "amount": 0.0
}
```

* **Response (success):**
```json
{
  "id": "string \u2014 value",
  "status": "string \u2014 value"
}
```

---

### Get order by ID

* **Endpoint:** `GET /orders/{order_id}`
* **Auth:** Required
* **Parameters:**
  | Name | In | Type | Required | Description |
  |------|----|------|----------|-------------|
  | order_id | path | string | Yes | Order identifier |

* **Response (success):**
```json
{
  "id": "string \u2014 value",
  "status": "string \u2014 value"
}
```

---
