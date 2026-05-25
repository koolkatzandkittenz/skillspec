"""Check a PixlPal's token count and next progression milestone.

stdin  (JSON): {
  "pixlpal_id": string,   -- UUID from create_pal
  "base_url"?:  string    -- default "http://localhost:8000"
}
stdout (JSON): {
  "count":          int,          -- knowledge tokens earned so far
  "next_threshold": int | null,   -- token count for the next unlock (null = all unlocked)
  "next_unlock":    string | null -- human-readable description of what unlocks next
}

Token milestone reference:
   1 token  → max_output_tokens jumps from 500 → 1000 (longer responses)
   3 tokens → mood swing expression enabled
   5 tokens → max_output_tokens jumps to 2000
  10 tokens → witty personality mode unlocked
  15 tokens → trait discovery rolls enabled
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
    url = f"{base_url}/api/pixlpal/{args['pixlpal_id']}/tokens/count"
    with urllib.request.urlopen(url, timeout=10) as resp:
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
