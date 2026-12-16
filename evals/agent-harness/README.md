# agent-harness

`replay.py` in the parent folder sends the *reference* calls to the server and checks the
server's own answers. This harness goes one layer up: it runs an **assistant** through the
same cases, so you measure whether a model can choose the right tool, pass the right
arguments, and report the result honestly, not just whether the server is correct.

Use it as a regression gate. When a tool description, skill, or server behaviour changes,
run the cases through an assistant and compare the scores against the last recorded run. A
drop points at the change. Keep the run outputs in the results repo, not here; this folder
is the framework only.

## The loop

Scripts read `../cases.jsonl` and write a run's working files to an output directory
(`$FERRIQ_EVAL_OUT`, default `./_out`, git-ignored). The solving and judging steps need an
agent runner with the ferriq MCP tools attached; that part is driven by your orchestrator,
not scripted here.

1. `python gen_scaffold.py` splits the cases into `$OUT/prompts/<id>.txt` and prints the
   batch list.
2. For each case, run an assistant on `AGENT_INSTRUCTIONS.md` with that case id. It uses
   only the ferriq tools, runs any provided input as-given first, and writes its report to
   `$OUT/reports/<id>.json`.
3. `python build_final.py` assembles the reports into `$OUT/runs.jsonl`.
4. `python ../score.py $OUT/runs.jsonl --details` prints the automatic scores (tool choice,
   arguments, circuit correctness, call order, required words, number traceability).
5. `python gen_judge.py` writes `$OUT/judge_inputs/<id>.json`, pairing each case with its
   run and reference values.
6. For each case, run a judge on `JUDGE_INSTRUCTIONS.md`; it writes `$OUT/verdicts/<id>.json`.
7. `python aggregate_judge.py` writes `$OUT/judge_verdicts.jsonl` and prints the judge-rubric
   means plus every failing case.

## Recording a run

Copy `$OUT/runs.jsonl`, `$OUT/judge_verdicts.jsonl`, a short report, and (for provenance)
`$OUT/prompts`, `$OUT/reports`, `$OUT/verdicts` into a new snapshot in the results repo,
named for the model and date. The scores in the report are what later runs are compared
against.

## Notes

- `AGENT_INSTRUCTIONS.md` and `JUDGE_INSTRUCTIONS.md` use `<OUT>` where the per-run output
  directory goes; your runner substitutes the real path.
- Recorded `seconds` are 0: ferriq returns no timing and a backgrounded agent's individual
  calls cannot be timed from outside, so the latency check passes trivially. Use `replay.py`
  for real server timing.
- `score.py` needs `ferriq_mcp` importable (`pip install -e ..`).
