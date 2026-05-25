import json
import sys

args = json.loads(sys.stdin.read())
value = args.get("value", 0)
print(json.dumps({"doubled": value * 2}))
