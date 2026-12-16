"""Replay every reference call against a running ferriq-mcp server over stdio.

This checks the server, not an agent: same calls, same answers, within the
latency budgets. Run it first, so that a failure in an agent run can't be the
server's fault.

    python evals/replay.py                      # starts `ferriq-mcp --tools all`
    python evals/replay.py --command "uvx ferriq-mcp --tools all"
    python evals/replay.py --only load          # one category
"""

from __future__ import annotations

import argparse
import json
import shlex
import time
from pathlib import Path

import anyio
from mcp import StdioServerParameters
from mcp.client import Client

HERE = Path(__file__).parent

# Outputs that depend on random draws: compare structure, not exact values.
RANDOM_TOOLS = {"sample", "run_noisy"}


def close(a, b, tol: float) -> bool:
    if isinstance(a, bool) or isinstance(b, bool):
        return a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= tol
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(close(a[k], b[k], tol) for k in a)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b, strict=True))
    return a == b


async def call(client, tool: str, args: dict) -> tuple[dict | None, str | None, float]:
    start = time.perf_counter()
    result = await client.call_tool(tool, args)
    secs = time.perf_counter() - start
    text = result.content[0].text if result.content else ""
    if result.is_error:
        return None, text, secs
    return json.loads(text), None, secs


async def main(args) -> int:
    cases = [json.loads(line) for line in (HERE / "cases.jsonl").open()]
    if args.only:
        cases = [c for c in cases if c["category"] == args.only]
    parts = shlex.split(args.command)
    params = StdioServerParameters(command=parts[0], args=parts[1:])
    failures, slow = [], []
    async with Client(params) as client:
        for c in cases:
            spent = 0.0
            for e in c["expected_calls"]:
                out, err, secs = await call(client, e["tool"], e["reference_args"])
                spent += secs
                where = f"{c['id']} {c['subcategory']} {e['tool']}"
                if "expected_error_contains" in e:
                    if err is None or e["expected_error_contains"] not in err:
                        failures.append(
                            f"{where}: wanted error {e['expected_error_contains']!r}, got {err or out!r}"[
                                :300
                            ]
                        )
                elif err is not None:
                    failures.append(f"{where}: unexpected error {err!r}"[:300])
                elif "reference_output" in e and e["tool"] not in RANDOM_TOOLS:
                    if not close(out, e["reference_output"], max(c["tolerance"], 1e-9)):
                        failures.append(f"{where}: output differs from reference")
            if spent > c["latency_budget_s"]:
                slow.append(f"{c['id']} {c['subcategory']}: {spent:.2f}s > {c['latency_budget_s']}s")
    print(f"{len(cases)} cases replayed, {len(failures)} failures, {len(slow)} over budget")
    for line in failures + slow:
        print(" -", line)
    return 1 if failures or slow else 0


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--command", default="ferriq-mcp --tools all")
    p.add_argument("--only", choices=["single_tool", "workflow", "edge_case", "load", "grounding"])
    raise SystemExit(anyio.run(main, p.parse_args()))
