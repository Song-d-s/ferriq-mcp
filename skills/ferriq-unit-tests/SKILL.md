---
name: ferriq-unit-tests
description: Write unit tests for quantum circuits in a Python project, and check expectations before writing them. Use when the user adds or changes circuit code, asks for tests, or wants a regression check on a quantum routine. Needs the ferriq MCP server with the unit-tests tools (--tools unit-tests).
---

# Unit tests for quantum circuits with Ferriq

A circuit is code, and code without tests breaks quietly.

## How

1. Decide what the circuit must do, as checkable facts:
   - `probabilities`: exact outcome probabilities.
   - `never`: outcomes that must not happen.
   - `state`: the final state up to global phase.
   - `expectation`: the value of an observable.
   - `equivalent_to`: same unitary as a reference circuit (checked now,
     not written into the test file).
2. Call `check_expectations` with the circuit and the list. Fix the circuit
   or the expectations until all pass.
3. Call `write_test` with the same list. It returns a pytest file that needs
   only `ferriq` and `numpy`.
4. Save the file in the project's tests folder and run the project's test
   command.

## Tips

- Qubit 0 is the rightmost bit in every bit string and Pauli string.
- Test the property the user cares about, not every amplitude. A Grover
  search test should assert the marked item's probability, not the whole
  state.
- Use a tolerance that fits: exact simulation gives about 1e-12, so the
  default 1e-6 is safe.
