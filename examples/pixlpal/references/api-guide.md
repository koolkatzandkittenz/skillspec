# PixlPal API — Quick Reference

**Base URL:** `http://localhost:8000` (pass as `base_url` arg to any script)  
**Docs UI:** `http://localhost:8000/docs`  
**Start server:** `uv run uvicorn app.server:app --reload` (in the text2emoji repo)

---

## Scripts in this skill

| Script | Purpose | Required args |
|---|---|---|
| `health_check` | Verify API is alive | _(none)_ |
| `create_pal` | Spawn a new companion | `alias` |
| `chat` | Send message, get text + emoji | `pixlpal_id`, `session_id`, `message` |
| `check_progress` | Token count + next milestone | `pixlpal_id` |
| `get_pal` | Fetch full pal state | `pixlpal_id` |

All scripts accept an optional `base_url` argument (default: `http://localhost:8000`).

---

## Endpoint map

| Method | Path | Script |
|---|---|---|
| `GET` | `/health` | `health_check` |
| `POST` | `/api/pixlpal` | `create_pal` |
| `GET` | `/api/pixlpal/{id}` | `get_pal` |
| `POST` | `/api/pixlpal/{id}/chat` | `chat` |
| `GET` | `/api/pixlpal/{id}/tokens/count` | `check_progress` |

### Stub endpoints (HTTP 501 — Phase 2)

| Method | Path | When available |
|---|---|---|
| `POST` | `/api/pixlpal/{id}/gift` | Token economy (Phase 2) |
| `POST` | `/api/pixlpal/{id}/teach` | Teaching interaction (Phase 2) |
| `PATCH` | `/api/pixlpal/{id}/personality` | Trait/mode update (Phase 2) |
| `GET` | `/api/pixlpal/{id}/history` | Interaction history (Phase 2) |

---

## `create_pal` — full schema

```json
{
  "alias": "Zara",
  "traits": ["curious", "warm", "a little chaotic"],
  "personality_mode": "playful"
}
```

| Field | Type | Default | Notes |
|---|---|---|---|
| `alias` | string | required | 1–64 chars; shown to the LLM verbatim |
| `traits` | string[] | `["playful","curious"]` | Up to ~6; injected into the system prompt |
| `personality_mode` | `"playful"` \| `"witty"` | `"playful"` | Affects temperature and tone |

---

## `chat` — response shape

```json
{
  "session_id": "conv-1",
  "text_response": "Oh, did you know that crows hold grudges?",
  "emoji_translation": "🐦‍⬛😠🧠",
  "classification": "safe",
  "response_mode": "normal"
}
```

| Field | Values | Meaning |
|---|---|---|
| `classification` | `safe` / `mild` / `harmful` | Input safety tier |
| `response_mode` | `normal` / `bland` / `break_character` | Output behaviour |

---

## Token progression milestones

| Tokens | Unlock |
|---|---|
| 1 | `max_output_tokens` 500 → 1000 |
| 3 | Mood swing expression enabled |
| 5 | `max_output_tokens` → 2000 |
| 10 | Witty personality mode unlocked |
| 15 | Trait discovery rolls enabled |

---

## Error reference

| HTTP | When | Body |
|---|---|---|
| 200 | Success | Resource or ChatResponse |
| 201 | PixlPal created | PixlPalResponse |
| 404 | Unknown `pixlpal_id` | `{"detail": "PixlPal not found"}` |
| 422 | Schema error | FastAPI validation array |
| 422 | CRITICAL injection blocked | `{"detail": "Message blocked by safety filter."}` |
| 501 | Stub endpoint | `{"detail": "... not yet implemented"}` |
