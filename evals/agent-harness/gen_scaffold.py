"""Split cases.jsonl into one prompt file per case (prompt text only, no answer key).

Writes $OUT/prompts/<id>.txt and prints the batch list. Run before dispatching agents.
"""
import json, os
from _paths import CASES, PROMPTS

os.makedirs(PROMPTS, exist_ok=True)
rows = [json.loads(l) for l in open(CASES)]
for r in rows:
    with open(os.path.join(PROMPTS, r["id"] + ".txt"), "w") as f:
        f.write(r["prompt"])

print(f"wrote {len(rows)} prompt files to {PROMPTS}")
for i in range(0, len(rows), 30):
    b = rows[i:i + 30]
    print(f"batch {i // 30 + 1}: {b[0]['id']}..{b[-1]['id']} ({len(b)})")
