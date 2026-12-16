---
name: ferriq-simulate
description: Run a quantum circuit and read its result (probabilities, amplitudes, measurement counts, expectation values). Use when the user wants to know what a circuit outputs, or when you need numbers to answer a question about a circuit. Needs the ferriq MCP server with the simulate tools.
---

# Simulate quantum circuits with Ferriq

Ferriq simulates circuits exactly on the user's machine, up to 20 qubits
through this server.

## Which tool

| Question | Tool |
|---|---|
| What state does this circuit make? | `run_circuit` (add `include_amplitudes` for up to 10 qubits) |
| What would a measurement give? | `sample`, with `shots` and a `seed` for repeatable counts |
| What is the energy or another observable? | `expectation`, with Pauli strings and coefficients |
| How big is it, what does it look like? | `inspect_circuit` (no simulation) |

## Conventions

- Circuits are OpenQASM 2.0 text.
- Bit strings and Pauli strings put qubit 0 on the right, as Qiskit does. So
  `"IZ"` is Z on qubit 0.
- `sample` counts over the program's classical bits when it has `measure`
  statements, and over all qubits otherwise.

## Good habits

- Prefer `run_circuit` probabilities over `sample` when you need exact
  numbers; sampling adds noise.
- Pass a `seed` when you show counts, so the user can reproduce them.
- For a result the user will rely on, also use the verify tools.
