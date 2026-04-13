# API KNOWLEDGE BASE: litellm

> **Base URL:** ``
> **Version:** 1.0.0
> **Auth:** Unknown via `See API documentation`
> **Source:** /path/to/python/venv/lib/python3.11/site-packages/litellm/proxy/openapi.json
> **Generated:** 2026-02-18T15:51:00Z
> **Aliases:** LiteLLM, LLM Gateway

---

## Chat

### Create chat completion for 100+ LLM APIs

* **Endpoint:** `POST /chat/completions`
* **Auth:** None
* **Request Body:**
```json
{
  "model": "string \u2014 ID of the model to use",
  "messages": [
    {
      "role": "string \u2014 The role of the message's author",
      "content": "string \u2014 The contents of the message",
      "name": "string \u2014 The name of the author of the message",
      "function_call": {}
    }
  ],
  "functions": [
    {
      "name": "string \u2014 The name of the function to be called",
      "description": "string \u2014 A description explaining what the function does",
      "parameters": {},
      "function_call": "string \u2014 Controls how the model responds to function calls"
    }
  ],
  "temperature": 0.0,
  "top_p": 0.0,
  "n": 0,
  "stream": true,
  "stop": [
    "string \u2014 value"
  ],
  "max_tokens": 0,
  "presence_penalty": 0.0,
  "frequency_penalty": 0.0,
  "logit_bias": {},
  "user": "string \u2014 A unique identifier representing your end-user"
}
```

* **Response (success):**
```json
{
  "choices": [
    {
      "finish_reason": "string \u2014 value",
      "index": 0,
      "message": {
        "role": "string \u2014 value",
        "content": "string \u2014 value"
      }
    }
  ],
  "created": "string \u2014 value",
  "model": "string \u2014 value",
  "usage": {
    "prompt_tokens": 0,
    "completion_tokens": 0,
    "total_tokens": 0
  }
}
```

---

## Completions

### Create completion

* **Endpoint:** `POST /completions`
* **Auth:** None
---

## Models

### Get models

* **Endpoint:** `GET /models`
* **Auth:** None
---

## Ollama Logs

### Retrieve server logs for ollama models

* **Endpoint:** `GET /ollama_logs`
* **Auth:** None
---

## 

### Home

* **Endpoint:** `GET /`
* **Auth:** None
---
