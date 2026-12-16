"""Turning Ferriq results into answers an assistant can read.

Bit strings follow Qiskit's convention: qubit 0 is the rightmost character.
"""

from __future__ import annotations

import cmath
import math

import numpy as np


def label(index: int, n: int) -> str:
    return format(index, f"0{n}b") if n else ""


def top_probabilities(probs, n: int, top: int = 16, floor: float = 1e-9) -> dict[str, float]:
    probs = np.asarray(probs, dtype=float)
    order = np.argsort(-probs, kind="stable")[:top]
    return {label(int(i), n): round(float(probs[i]), 10) for i in order if probs[i] > floor}


def amplitudes(state, n: int, floor: float = 1e-9) -> dict[str, list[float]]:
    """Non-zero amplitudes as `[real, imag]`, rounded."""
    return {
        label(i, n): [round(float(a.real), 10), round(float(a.imag), 10)]
        for i, a in enumerate(state)
        if abs(a) > floor
    }


def parse_amplitude(value) -> complex:
    if isinstance(value, (int, float)):
        return complex(value)
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return complex(float(value[0]), float(value[1]))
    if isinstance(value, dict) and {"re", "im"} <= value.keys():
        return complex(float(value["re"]), float(value["im"]))
    raise ValueError(f"amplitude {value!r} should be a number or [real, imag]")


def phase_text(z: complex) -> str:
    angle = cmath.phase(z)
    for num, den, text in (
        (0, 1, "0"),
        (1, 4, "pi/4"),
        (1, 2, "pi/2"),
        (3, 4, "3pi/4"),
        (1, 1, "pi"),
        (-1, 4, "-pi/4"),
        (-1, 2, "-pi/2"),
        (-3, 4, "-3pi/4"),
    ):
        if math.isclose(angle, num * math.pi / den, abs_tol=1e-9):
            return text
    return f"{angle:.6f} rad"


def total_variation(p: dict[str, float], q: dict[str, float]) -> float:
    keys = set(p) | set(q)
    return 0.5 * sum(abs(p.get(k, 0.0) - q.get(k, 0.0)) for k in keys)
