---
name: ferriq-tutor
description: Teach quantum computing with real circuits, showing the state after each gate. Use when the user is learning, asks why a circuit works, or asks what a gate does. Needs the ferriq MCP server with the tutor tools (--tools tutor).
---

# Teach with Ferriq

People learn quantum circuits faster when they see the state change one
gate at a time.

## How

1. Start small: two or three qubits. `step_through` takes up to 8.
2. Call `step_through` on the circuit. Each step lists the statement and the
   amplitudes after it, as `[real, imag]`, with qubit 0 rightmost.
3. Explain each step in a sentence or two, pointing at what changed: which
   basis states appeared, which signs flipped, when qubits became entangled.
4. For a gate the learner hasn't seen, call `explain_gate` and show the
   matrix.
5. Close with a question that makes them predict the next step, then run it
   to check.

## Tips

- A sign or phase change doesn't change probabilities. Show both the
  amplitudes and the probabilities so the learner sees why interference
  needs phases.
- Entanglement shows up as amplitudes that can't be split into one qubit
  times another, such as only `00` and `11` present.
- Keep the vocabulary plain until the learner uses the terms themselves.
