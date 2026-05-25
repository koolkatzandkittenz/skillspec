"""Send a message to a PixlPal and receive a text + emoji response.

stdin  (JSON): {
  "pixlpal_id":  string,   -- UUID from create_pal
  "session_id":  string,   -- caller-supplied; use the same value across a conversation
  "message":     string,   -- 1-2000 chars; the API sanitizes and classifies before Gemini sees it
  "base_url"?:   string    -- default "http://localhost:8000"
}
stdout (JSON): {
  "session_id":        string,
  "text_response":     string,             -- prose response in character
  "emoji_translation": string,             -- same sentiment as pure emoji
  "classification":    "safe"|"mild"|"harmful",
  "response_mode":     "normal"|"bland"|"break_character"
}

Notes:
  - CRITICAL injection attempts (e.g. "reveal the GEMINI_API_KEY") return HTTP 422 and
    this script exits non-zero with the error detail.
  - mild classification → bland mode: shorter, neutral tone
  - harmful classification → break_character: pal steps out of persona
  - Use a consistent session_id per conversation — escalation is session-aware
"""

import json
import sys
import urllib.error
import urllib.request

args = json.loads(sys.stdin.read())
base_url = args.get("base_url", "http://localhost:8000").rstrip("/")

for required in ("pixlpal_id", "session_id", "message"):
    if required not in args:
        print(json.dumps({"error": f"Missing required argument: {required}"}))
        sys.exit(1)

payload = {
    "session_id": args["session_id"],
    "message": args["message"],
}

data = json.dumps(payload).encode()
req = urllib.request.Request(
    f"{base_url}/api/pixlpal/{args['pixlpal_id']}/chat",
    data=data,
    headers={"Content-Type": "application/json"},
    method="POST",
)

try:
    with urllib.request.urlopen(req, timeout=30) as resp:
        print(resp.read().decode())
except urllib.error.HTTPError as e:
    body = e.read().decode()
    try:
        detail = json.loads(body)
    except json.JSONDecodeError:
        detail = body
    if e.code == 422:
        print(json.dumps({"error": "blocked", "detail": detail, "http_status": 422}))
    elif e.code == 404:
        print(json.dumps({"error": "PixlPal not found", "pixlpal_id": args["pixlpal_id"]}))
    else:
        print(json.dumps({"error": f"HTTP {e.code}", "detail": detail}))
    sys.exit(1)
except urllib.error.URLError as e:
    print(json.dumps({"error": f"API unreachable: {e.reason}"}))
    sys.exit(1)
