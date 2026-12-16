---
name: ferriq-verify
description: Check that a quantum circuit you wrote or changed does what was asked, before you show it to the user. Use when writing, optimizing, transpiling or refactoring a circuit, or when the user asks whether two circuits are the same. Needs the ferriq MCP server with the verify tools.
---

# Verify quantum circuits with Ferriq

Code that runs is not code that is right. A circuit can parse, simulate and
still prepare the wrong state. Before you present a circuit, check it.

## When to use

- You wrote a circuit for a stated goal ("prepare a GHZ state", "implement a
  Toffoli with CNOTs and T gates").
- You simplified, optimized or rewrote a circuit and it should still do the
  same thing.
- The user asks whether two circuits are equivalent.

## How

1. Write the circuit as OpenQASM 2.0. If you have Qiskit code, export it with
   `qiskit.qasm2.dumps(circuit)`.
2. For a target state, call `check_state` with the circuit and the target as
   bit string to amplitude, for example `{"000": 1, "111": 1}`. Qubit 0 is
   the rightmost bit. The target is normalized for you.
3. For a rewrite, call `check_equivalence` with the old and new circuits.
4. If the result is not a match, read the counterexample, fix the circuit
   and check again. Don't present a circuit that failed.

## Reading the results

- `check_equivalence` compares the full unitary up to 10 qubits, so
  `"certain": true` is a proof for those sizes. From 11 to 20 qubits it
  tests random inputs; say so if you report the result.
- `same_probabilities: true` in a counterexample means the circuits differ
  only in phases. That still matters if anything comes after the circuit.
- Equal up to a global phase counts as equivalent. The phase is reported.
- Measurements are not compared; a note says when they differ.

Tell the user what you checked, in a sentence, for example "Checked with
Ferriq: equivalent to the original on all 16 basis states."
