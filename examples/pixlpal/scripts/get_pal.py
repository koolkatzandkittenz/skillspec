"""Fetch a PixlPal's current state.

stdin  (JSON): {
  "pixlpal_id": string,   -- UUID from create_pal
  "base_url"?:  string    -- default "http://localhost:8000"
}
stdout (JSON): {
  "id":               string,
  "alias":            string,
  "traits":           list[string],
  "personality_mode": "playful" | "witty",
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

if "pixlpal_id" not in args:
    print(json.dumps({"error": "Missing required argument: pixlpal_id"}))
    sys.exit(1)

try:
    with urllib.request.urlopen(f"{base_url}/api/pixlpal/{args['pixlpal_id']}", timeout=10) as resp:
        print(resp.read().decode())
except urllib.error.HTTPError as e:
    body = e.read().decode()
    if e.code == 404:
        print(json.dumps({"error": "PixlPal not found", "pixlpal_id": args["pixlpal_id"]}))
    else:
        print(json.dumps({"error": f"HTTP {e.code}", "detail": json.loads(body)}))
    sys.exit(1)
except urllib.error.URLError as e:
    print(json.dumps({"error": f"API unreachable: {e.reason}"}))
    sys.exit(1)
