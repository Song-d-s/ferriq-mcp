# ferriq-mcp

An MCP server that lets AI assistants run and check quantum circuits with
[Ferriq](https://github.com/glanzz/ferriq), an exact state-vector simulator
written in Rust.

Assistants write quantum code that runs but gives the wrong answer. With
this server they can check their own work: compare a circuit with the one
it replaces, confirm the state it prepares, preview hardware noise, and turn
expected behaviour into unit tests. Everything runs locally; no circuit
leaves your machine.

## Install

ferriq-mcp needs Python 3.10 or later. With [uv](https://docs.astral.sh/uv/):

```bash
uvx ferriq-mcp --help
```

Then add it to your assistant.

Claude Code:

```bash
claude mcp add ferriq -- uvx ferriq-mcp
```

Claude Desktop, Cursor and other clients that read an `mcpServers` file:

```json
{
  "mcpServers": {
    "ferriq": {
      "command": "uvx",
      "args": ["ferriq-mcp"]
    }
  }
}
```

VS Code (`.vscode/mcp.json`):

```json
{
  "servers": {
    "ferriq": {
      "command": "uvx",
      "args": ["ferriq-mcp"]
    }
  }
}
```

## Tool groups

Too many tools make assistants choose badly, so tools come in groups and
only two load by default.

| Group | Tools | Loaded by default |
|---|---|---|
| verify | `check_equivalence`, `check_state` | yes |
| simulate | `run_circuit`, `sample`, `expectation`, `inspect_circuit` | yes |
| hardware | `list_devices`, `run_noisy` | no |
| tutor | `step_through`, `explain_gate` | no |
| unit-tests | `check_expectations`, `write_test` | no |

Choose groups with `--tools` or the `FERRIQ_MCP_TOOLS` variable:

```bash
claude mcp add ferriq -- uvx ferriq-mcp --tools verify,simulate,unit-tests
```

`--tools all` loads all 12 tools.

## Skills

The `skills/` folder has one skill per group. A skill tells the assistant
when to reach for its tools and how to read the answers. To use them with
Claude Code, copy the folders into `~/.claude/skills/` (for all projects)
or `.claude/skills/` in a project:

```bash
cp -r skills/* ~/.claude/skills/
```

Other agents that read `SKILL.md` files can use the same folders.

## Conventions

- Circuits are OpenQASM 2.0 text. From Qiskit, use `qiskit.qasm2.dumps`.
- Bit strings and Pauli strings put qubit 0 on the right, as Qiskit does.
- `check_equivalence` is exact up to 10 qubits. From 11 to 20 qubits it
  runs both circuits on random inputs and says so.
- Noisy runs support one- and two-qubit gates.

## Limits

Each call handles up to 20 qubits (8 for `step_through`), 100,000 shots
and programs up to 200,000 characters. The tools read circuits as data and
never run code from a request. `write_test` returns test code as text for
you to review and save.

## Development

```bash
pip install -e ".[test]"
pytest
```

Until Ferriq 0.2.0 is on PyPI, install Ferriq from its repository first:

```bash
pip install "ferriq @ git+https://github.com/glanzz/ferriq.git#subdirectory=ferriq-py"
pip install mcp numpy pytest anyio
pip install --no-deps -e .
```

## License

MIT or Apache-2.0, at your option.
