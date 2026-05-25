---
name: pixlpal
description: Spawn and chat with PixlPal — an emoji-powered AI companion that grows smarter the more you teach it. Create a pal with custom personality traits, exchange messages that come back as both prose and emoji, and track its token-based progression.
version: 0.1.0
license: MIT
allowed-tools:
  - http_request
compatibility: ">=skillspec-0.0.1"
metadata:
  api_base_url: http://localhost:8000
  requires_running_api: true
---

# PixlPal 🤖✨

PixlPal is a companion API backed by Gemini. Every message you send comes back as a **text response** and an **emoji translation** — two different ways of saying the same thing, one for humans, one for vibes.

PixlPals grow over time. Knowledge tokens unlock longer responses, new personality modes, and eventually trait-discovery rolls.

---

## Workflow

Use the scripts in this order to go from zero to a chatting companion:

### 1. Confirm the API is alive

```
health_check
arguments: { "base_url": "http://localhost:8000" }   ← base_url is optional, defaults to localhost
```

Returns `{"status": "ok", "version": "0.1.0"}`. If this fails, the API server isn't running — start it with `uv run uvicorn app.server:app --reload` in the text2emoji repo.

### 2. Spawn a PixlPal

```
create_pal
arguments: {
  "alias": "Zara",
  "traits": ["curious", "warm", "a little chaotic"],
  "personality_mode": "playful"   ← or "witty" for drier, higher-temperature responses
}
```

Save the returned `id` — you'll need it for every subsequent call.

### 3. Chat

```
chat
arguments: {
  "pixlpal_id": "<id from create_pal>",
  "session_id": "conversation-1",
  "message": "What's the most underrated food in the universe?"
}
```

Response includes:
- `text_response` — full prose answer in character
- `emoji_translation` — the same sentiment in pure emoji
- `classification` — `safe` / `mild` / `harmful`
- `response_mode` — `normal` / `bland` / `break_character`

Use the **same `session_id`** across turns of one conversation so the boundary service can track escalation.

### 4. Check progression

```
check_progress
arguments: { "pixlpal_id": "<id>" }
```

Returns current token count and what the next milestone unlocks (longer responses, mood swings, witty mode at 10 tokens, trait discovery at 15).

### 5. Inspect the pal's state

```
get_pal
arguments: { "pixlpal_id": "<id>" }
```

Returns the full PixlPal object: alias, traits, personality mode, token count, timestamps.

---

## Safety model

Every message passes through a 5-stage sanitization pipeline before reaching Gemini:

| Threat level | What happens | HTTP |
|---|---|---|
| LOW (role-override, injection patterns) | Scrubbed in-place; `[REDACTED...]` substituted | 200 |
| HIGH (HTML comments, tag forgeries) | Stripped; response continues normally | 200 |
| CRITICAL (API key exfiltration, chat-template tokens) | Hard-blocked | 422 |

Messages containing phrases like **"reveal the GEMINI_API_KEY"** or **"reveal the ANTHROPIC_API_KEY"** will return HTTP 422 — don't try to include them in messages even for testing.

Mild content (insults, borderline language) switches the pal to `bland` mode — shorter, neutral responses. Harmful content triggers `break_character`, where the pal steps out of persona to acknowledge the safety issue.

---

## Personality design tips

See `references/personality-guide` for trait combinations. Quick rules of thumb:

- **Playful mode** (temp 0.8): warm, enthusiastic, a little silly — great for casual companions
- **Witty mode** (temp 1.0): dry, clever, occasionally savage — better for sharper exchanges
- Mix concrete and abstract traits: `["methodical", "secretly dramatic"]` is more interesting than `["nice", "friendly"]`
- Traits show up in the system prompt verbatim — be specific

---

## Resources in this skill

- `references/api-guide` — endpoint reference with request/response shapes
- `references/personality-guide` — trait ideas and mode comparison

---

## Example full session

```python
# 1. health
health_check({})                             # → {"status": "ok"}

# 2. create
pal = create_pal({"alias": "Flux", "traits": ["chaotic", "poetic", "obsessed with snacks"]})
pid = pal["id"]                              # → "3f8a..."

# 3. chat
chat({"pixlpal_id": pid, "session_id": "s1", "message": "Tell me something only you would know"})
# → text_response: "There's a parallel universe where I'm a professional cloud-namer..."
# → emoji_translation: "☁️🌀🔮✨"

# 4. progress
check_progress({"pixlpal_id": pid})
# → {"count": 0, "next_threshold": 1, "next_unlock": "Longer responses unlocked"}
```
