"""Spawn a new PixlPal companion.

stdin  (JSON): {
  "alias":            string,            -- the pal's name (1-64 chars)
  "traits"?:          list[string],      -- personality traits, default ["playful", "curious"]
  "personality_mode"?: "playful"|"witty" -- playful=0.8 temp, witty=1.0 temp; default "playful"
  "base_url"?:        string             -- default "http://localhost:8000"
}
stdout (JSON): {
  "id":               string,  -- UUID — save this for all subsequent calls
  "alias":            string,
  "traits":           list[string],
  "personality_mode": string,
  "token_count":      int,
  "created_at":       string,
  "updated_at":       string
}
"""

import json
import sys
import urllib.error
import urllib.request

args = json.loads(sys.stdin.read())
base_url = args.get("base_url", "http://localhost:8000").rstrip("/")

if "alias" not in args:
    print(json.dumps({"error": "Missing required argument: alias"}))
    sys.exit(1)

payload = {
    "alias": args["alias"],
    "traits": args.get("traits", ["playful", "curious"]),
    "personality_mode": args.get("personality_mode", "playful"),
}

data = json.dumps(payload).encode()
req = urllib.request.Request(
    f"{base_url}/api/pixlpal",
    data=data,
    headers={"Content-Type": "application/json"},
    method="POST",
)

try:
    with urllib.request.urlopen(req, timeout=10) as resp:
        print(resp.read().decode())
except urllib.error.HTTPError as e:
    body = e.read().decode()
    print(json.dumps({"error": f"HTTP {e.code}", "detail": json.loads(body)}))
    sys.exit(1)
except urllib.error.URLError as e:
    print(json.dumps({"error": f"API unreachable: {e.reason}"}))
    sys.exit(1)
