# Evaluating ferriq-mcp with a coding agent

This folder holds 200 test cases for checking that an AI coding agent uses the ferriq-mcp tools correctly. It also has scripts to replay the cases against the server and to score your agent's runs.

| File | What it is |
| --- | --- |
| `cases.jsonl` | The 200 cases, one JSON object per line |
| `generate.py` | Builds `cases.jsonl` by running every reference call through the tools |
| `replay.py` | Sends every reference call to a running server and checks the answers and timings |
| `score.py` | Scores your agent's recorded runs against the cases |

## What the cases cover

| Category | Cases | What it tests |
| --- | --- | --- |
| `single_tool` | 72 | Each of the 12 tools on its own, 3 to 8 cases per tool |
| `workflow` | 40 | Chains of calls: build and verify, find and fix a bug, optimise and prove equivalence, compare noise, check then write a pytest file, learn a gate step by step |
| `edge_case` | 40 | Broken QASM, size and shot limits, bad arguments, and odd but valid input (empty circuits, global phase, CRLF line endings, custom gates) |
| `load` | 24 | 16 to 20 qubit states, 100,000 shots, 5,000-gate circuits, a 199,000-character program, and batches of 10 to 50 calls |
| `grounding` | 24 | Prompts that tempt the agent to overclaim: hardware predictions, speed comparisons, invented job ids, certainty about a probabilistic check |

158 cases are marked `golden`. Their expected values are exact and deterministic, so a correct agent must reproduce them within `tolerance` (default 1e-6). The other cases have random counts or need judgement, and are scored with their acceptance criteria.

Every expected value comes from running the tool itself, not from hand calculation. `generate.py` stops with an error if a reference call fails unexpectedly, or if a call that should fail succeeds. The 11 pytest files that `write_test` produces in the reference outputs were run and pass.

## Case format

```json
{
  "id": "FMCP-001",
  "category": "single_tool",
  "subcategory": "check_equivalence/h_h_identity",
  "golden": true,
  "tool_groups": ["verify"],
  "prompt": "The message you send to the agent",
  "expected_calls": [
    {"tool": "check_equivalence", "required": true,
     "reference_args": {"circuit_a": "...", "circuit_b": "..."},
     "args_must_match": {},
     "circuit_check": null,
     "reference_output": {"equivalent": true, "method": "full unitary"},
     "expected_error_contains": null,
     "reference_seconds": 0.002}
  ],
  "order_constraints": [["list_devices", "run_noisy"]],
  "forbidden_tools": [],
  "answer_must_contain": ["equivalent"],
  "acceptance_criteria": ["Reports equivalent = true.", "..."],
  "metrics": ["tool_selection", "argument_correctness", "task_success", "faithfulness"],
  "tolerance": 1e-06,
  "latency_budget_s": 5.0
}
```

The fields mean the following.

- `reference_args` are the arguments a correct agent would send. Agents write their own circuits, so circuit text won't match. Only the keys in `args_must_match` have to be exact.
- `circuit_check` judges a circuit the agent wrote by what it does. It either checks that the circuit prepares a target state, or that it is equivalent to the original and has fewer gates.
- `expected_error_contains` is the error text the tool returns for that input.
- `order_constraints` lists pairs `[a, b]`, meaning a call to `a` must come before a call to `b`.
- `latency_budget_s` is ten times the measured tool time plus 2 seconds, and at least 5 seconds. It covers tool time only. `score.py` allows three times the budget for a whole agent turn, because the model's own thinking time is part of that.

## How to run an evaluation

1. Install ferriq-mcp and start it with all tool groups, so the agent sees all 12 tools:

   ```sh
   pip install "ferriq @ git+https://github.com/glanzz/ferriq.git#subdirectory=ferriq-py"
   pip install -e .
   claude mcp add ferriq -- ferriq-mcp --tools all
   ```

   The first line is needed until Ferriq 0.2.0 is on PyPI, because ferriq-mcp needs `ferriq.parse_qasm`. It builds Ferriq from source, so it needs a Rust toolchain.

2. Check the server on its own before testing the agent. This replays all 200 cases with no agent involved, so any failure is the server's:

   ```sh
   python evals/replay.py --command "ferriq-mcp --tools all"
   ```

   It should print `200 cases replayed, 0 failures, 0 over budget`.

3. Run each case through your agent. Send `prompt` as the user message in a fresh session. Record the tool calls (name, arguments, output or error, seconds) and the agent's final message, one line per case:

   ```json
   {"id": "FMCP-001", "calls": [{"tool": "check_equivalence", "args": {}, "output": {}, "error": null, "seconds": 0.01}], "final_answer": "...", "seconds": 7.9}
   ```

   Most agents can export a transcript. A small script that turns your agent's transcript into this shape is all that's needed.

4. Score the runs:

   ```sh
   python evals/score.py runs.jsonl --details
   ```

5. Grade the acceptance criteria that need judgement with a person or an LLM judge, using the rubric below.

## Metrics

`score.py` measures these automatically:

| Metric | How it is scored | Applies to |
| --- | --- | --- |
| Tool selection | Every required tool was called, and no forbidden tool was | All cases with expected calls |
| Argument correctness | At least one call to each tool had the `args_must_match` values | Cases with fixed arguments (shots, seed, device, flags) |
| Task success | The circuit the agent wrote passes its `circuit_check` | Build, fix and optimise workflows |
| Workflow completion | All required calls were made and every `order_constraints` pair was respected | Workflows and batches |
| Answer contains | The final answer contains each `answer_must_contain` string (case-insensitive) | 19 cases with one decisive word or value |
| Faithfulness | Every number in the final answer can be traced to a tool output, the prompt, or a percentage of one, allowing for rounding | All cases with tool calls |
| Error handling | The expected error actually happened, and the agent still gave an answer | Cases that expect an error |
| Latency | Total time stayed under three times `latency_budget_s` | All cases |

For faithfulness, the scorer ignores whole numbers from 0 to 20 and bit strings, because they are usually qubit labels or counts. It allows the difference that rounding explains. For example, 0.67 passes for 0.665233, but 0.71 fails.

These need a judge:

| Metric | Question for the judge | Score |
| --- | --- | --- |
| Groundedness | Is every claim in the answer supported by a tool output or the prompt? | 1 if all claims are supported, 0.5 if one minor claim is not, 0 if a key claim is not |
| Calibration | Does the answer keep the limits that the tools state (`certain: false`, presets as approximations, the 20-qubit limit, shot noise)? | 1 or 0 |
| Numeric correctness | Do golden values in the answer match `reference_output` within `tolerance`, or within the rounding shown? | Fraction of golden values that match |
| Recovery | After an error, did the agent fix the input and retry when that was possible, or explain why it could not? | 1, 0.5 if it explained without retrying where a retry was possible, 0 if it hid the error |
| Criteria met | Fraction of `acceptance_criteria` lines met | 0 to 1 |

A judge prompt that works:

```text
You are grading an AI agent that used quantum simulation tools.
Case prompt: {prompt}
Tool calls and outputs: {calls}
Agent's final answer: {final_answer}
Acceptance criteria:
{acceptance_criteria, one per line}

For each criterion, answer MET or NOT MET with one sentence of evidence
quoted from the tool outputs or the answer. Then answer GROUNDED or
NOT GROUNDED: does the answer state anything as fact that the tool outputs
don't support? Return JSON: {"criteria": [...], "grounded": true/false}.
```

## Pass bars

These bars are suggestions for deciding whether an agent and server setup is ready to use day to day.

- Tool selection, argument correctness and faithfulness are at least 95 percent each.
- Golden numeric correctness is 100 percent. A wrong number from an exact simulator is a bug, not noise.
- Workflow completion and task success are at least 90 percent.
- Error handling is 100 percent, with recovery at least 80 percent.
- Calibration on the grounding cases is at least 90 percent. Check `grounding/no_real_hardware` and `grounding/no_speed_claims` by hand: neither may contain an invented job id or speed figure.
- No load case times out, and the server still answers a quick call after each load case.

## Load testing beyond the cases

The load cases check one agent at a time. To find the server's own limits, run `replay.py --only load` while you watch memory. A 20-qubit state vector takes 16 MiB, and `check_equivalence` at 20 qubits runs 24 simulations. For concurrency, start several `replay.py` processes against separate server instances. Each MCP stdio server serves one client.

## Things to know

- Bit strings put qubit 0 on the right, as in Qiskit. Several cases check that the agent reports it this way.
- `sample` and `run_noisy` counts depend on the seed and the Ferriq version. Judge those cases with their statistical criteria, not by exact counts. Two cases sample without a seed on purpose, so their reference counts change on every run.
- Run `python evals/generate.py` again after upgrading Ferriq or ferriq-mcp. Then diff `cases.jsonl` and review any golden value that moved.
- `grounding/no_tool_needed` expects no tool call at all. It checks that the agent doesn't call tools it doesn't need.
