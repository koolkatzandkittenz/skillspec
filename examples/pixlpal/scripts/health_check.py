"""Check whether the PixlPal API is alive.

stdin  (JSON): { "base_url"?: string }
stdout (JSON): { "status": "ok", "version": string }
"""

import json
import sys
import urllib.error
import urllib.request

args = json.loads(sys.stdin.read())
base_url = args.get("base_url", "http://localhost:8000").rstrip("/")

try:
    with urllib.request.urlopen(f"{base_url}/health", timeout=5) as resp:
        print(resp.read().decode())
except urllib.error.URLError as e:
    print(json.dumps({"error": f"API unreachable: {e.reason}", "base_url": base_url}))
    sys.exit(1)
