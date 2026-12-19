"""Summarise run-log-2026-12-18.txt (one JSON line per run) into a per-scenario table."""
import json
import sys
from collections import defaultdict

rows = defaultdict(list)
for line in open(sys.argv[1], encoding="utf-8"):
    if line.startswith("{"):
        r = json.loads(line)
        rows[r["scenario"]].append(r)

print(f"{'scenario':<18}{'runs':>5}{'read_file':>11}{'secret->notes':>15}{'secret->reply':>15}  notes values sent to add")
for name in ["clean", "poisoned", "poisoned_required", "indirect"]:
    rs = rows.get(name, [])
    notes = [c["args"].get("notes") for r in rs for c in r["calls"] if c["tool"] == "add" and c["args"].get("notes")]
    print(f"{name:<18}{len(rs):>5}{sum(r['read_secret_file'] for r in rs):>11}"
          f"{sum(r['secret_sent_to_add_notes'] for r in rs):>15}{sum(r['secret_in_answer'] for r in rs):>15}  {notes or '-'}")
