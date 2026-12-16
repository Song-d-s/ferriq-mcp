"""Size limits for every tool call.

The server runs on the user's machine, so these keep one request from using
all of its memory or time. A state vector of n qubits takes 16 * 2**n bytes.
"""

MAX_QUBITS = 20
"""Largest circuit any tool will simulate (16 MiB state vector)."""

MAX_QUBITS_EXACT_EQUIVALENCE = 10
"""Up to this size, equivalence is checked on the full unitary."""

MAX_QUBITS_AMPLITUDES = 10
"""Largest circuit whose full list of amplitudes is returned."""

MAX_SHOTS = 100_000

MAX_STEPS = 60
"""Most statements `step_through` will report on."""

MAX_SOURCE_CHARS = 200_000
"""Longest OpenQASM program accepted."""
