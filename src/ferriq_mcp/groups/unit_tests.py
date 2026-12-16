"""Turn expected behaviour into checks and pytest files."""

from __future__ import annotations

import re

import ferriq
import numpy as np

from ..qasm import ToolError, load
from ..states import parse_amplitude
from .simulate import expectation as _expectation
from .verify import check_equivalence, check_state

KINDS = ("probabilities", "state", "never", "expectation", "equivalent_to")

EXPECTATIONS_HELP = """Each expectation is an object with a "kind":
- {"kind": "probabilities", "values": {"00": 0.5, "11": 0.5}}: these bit strings have these probabilities; others are 0.
- {"kind": "never", "bitstrings": ["01", "10"]}: these outcomes have probability 0.
- {"kind": "state", "values": {"00": 0.7071, "11": [0, 0.7071]}}: the final state, up to global phase.
- {"kind": "expectation", "observable": [{"pauli": "ZZ", "coeff": 1}], "value": 1.0}
- {"kind": "equivalent_to", "circuit": "OPENQASM 2.0; ..."} (check_expectations only)
Any of them can take "tolerance" (default 1e-6). Qubit 0 is the rightmost bit."""


def _probabilities(program) -> np.ndarray:
    return np.asarray(ferriq.Simulator().run(program.circuit).probabilities, dtype=float)


def _check_one(circuit: str, program, exp: dict) -> dict:
    kind = exp.get("kind")
    tol = float(exp.get("tolerance", 1e-6))
    n = program.circuit.num_qubits
    if kind == "probabilities":
        probs = _probabilities(program)
        want = np.zeros_like(probs)
        for key, p in exp.get("values", {}).items():
            want[_index(key, n)] = float(p)
        worst = float(np.max(np.abs(probs - want)))
        return {"kind": kind, "passed": worst <= tol, "largest_difference": round(worst, 10)}
    if kind == "never":
        probs = _probabilities(program)
        seen = {k: round(float(probs[_index(k, n)]), 10) for k in exp.get("bitstrings", [])}
        bad = {k: p for k, p in seen.items() if p > tol}
        return {"kind": kind, "passed": not bad, "nonzero": bad}
    if kind == "state":
        r = check_state(circuit, exp.get("values", {}), tolerance=tol)
        return {"kind": kind, "passed": r["matches"], "fidelity": r["fidelity"]}
    if kind == "expectation":
        r = _expectation(circuit, exp.get("observable", []))
        got = r["expectation"]
        want = float(exp.get("value"))
        return {"kind": kind, "passed": abs(got - want) <= tol, "value": got, "expected": want}
    if kind == "equivalent_to":
        r = check_equivalence(circuit, exp.get("circuit", ""), tolerance=tol)
        return {"kind": kind, "passed": r["equivalent"], "details": r}
    raise ToolError(f"Unknown kind '{kind}'. Kinds: {', '.join(KINDS)}.")


def _index(key: str, n: int) -> int:
    key = str(key).replace(" ", "")
    if len(key) != n or set(key) - {"0", "1"}:
        raise ToolError(f"'{key}' is not a {n}-bit string.")
    return int(key, 2)


def check_expectations(circuit: str, expectations: list[dict]) -> dict:
    """Check a circuit against a list of expected behaviours, like a unit test.

    Args:
        circuit: OpenQASM 2.0.
        expectations: See below.

    """
    program = load(circuit)
    if not expectations:
        raise ToolError("Pass at least one expectation.")
    results = [_check_one(circuit, program, e) for e in expectations]
    return {"all_passed": all(r["passed"] for r in results), "results": results}


check_expectations.__doc__ += EXPECTATIONS_HELP


def write_test(circuit: str, expectations: list[dict], test_name: str = "test_circuit") -> dict:
    """Write a pytest file that checks a circuit with Ferriq.

    The file needs only `ferriq` and `numpy`, so it can live in the user's
    own test suite. It is returned as text; nothing is written to disk.

    Args:
        circuit: OpenQASM 2.0, embedded in the test.
        expectations: Same format as check_expectations, without "equivalent_to".
        test_name: Name for the test function.
    """
    program = load(circuit)
    n = program.circuit.num_qubits
    name = re.sub(r"\W", "_", test_name)
    if not name.startswith("test"):
        name = "test_" + name
    if not expectations:
        raise ToolError("Pass at least one expectation.")

    body = []
    for e in expectations:
        kind = e.get("kind")
        tol = float(e.get("tolerance", 1e-6))
        if kind == "probabilities":
            values = {k: float(v) for k, v in e.get("values", {}).items()}
            for k in values:
                _index(k, n)
            body += [
                f"    expected = np.zeros({2**n})",
                *[f"    expected[0b{k}] = {v!r}" for k, v in values.items()],
                f"    assert np.allclose(result.probabilities, expected, atol={tol!r})",
            ]
        elif kind == "never":
            for k in e.get("bitstrings", []):
                _index(k, n)
                body.append(f"    assert result.probabilities[0b{k}] <= {tol!r}  # outcome {k}")
        elif kind == "state":
            values = {k: parse_amplitude(v) for k, v in e.get("values", {}).items()}
            for k in values:
                _index(k, n)
            body += [
                f"    target = np.zeros({2**n}, dtype=complex)",
                *[f"    target[0b{k}] = {v!r}" for k, v in values.items()],
                "    target /= np.linalg.norm(target)",
                "    fidelity = abs(np.vdot(target, result.state_vector)) ** 2",
                f"    assert fidelity >= 1 - {tol!r}",
            ]
        elif kind == "expectation":
            terms = e.get("observable", [])
            x_masks, z_masks, coeffs = [], [], []
            for t in terms:
                pauli = str(t.get("pauli", "")).upper()
                if len(pauli) != n or set(pauli) - set("IXYZ"):
                    raise ToolError(f"'{pauli}' should be {n} letters from I, X, Y, Z.")
                x_masks.append(sum(1 << i for i, c in enumerate(reversed(pauli)) if c in "XY"))
                z_masks.append(sum(1 << i for i, c in enumerate(reversed(pauli)) if c in "ZY"))
                coeffs.append(float(t.get("coeff", 1.0)))
            body += [
                "    # observable: "
                + " + ".join(f"{c}*{t.get('pauli')}" for c, t in zip(coeffs, terms, strict=True)),
                f"    values = result.pauli_expectations({x_masks}, {z_masks})",
                f"    value = sum(c * v for c, v in zip({coeffs}, values)).real",
                f"    assert abs(value - {float(e.get('value'))!r}) <= {tol!r}",
            ]
        elif kind == "equivalent_to":
            raise ToolError("write_test doesn't support equivalent_to; use check_equivalence instead.")
        else:
            raise ToolError(f"Unknown kind '{kind}'. Kinds: {', '.join(KINDS)}.")

    source = circuit.strip().replace('"""', '\\"\\"\\"')
    text = "\n".join(
        [
            "import numpy as np",
            "",
            "import ferriq",
            "",
            f'CIRCUIT = """{source}',
            '"""',
            "",
            "",
            f"def {name}():",
            "    circuit = ferriq.Circuit.from_qasm(CIRCUIT)",
            "    result = ferriq.Simulator().run(circuit)",
            *body,
            "",
        ]
    )
    return {"filename": f"{name}.py", "code": text}


write_test.__doc__ += "\n" + EXPECTATIONS_HELP


def register(server) -> None:
    server.tool()(check_expectations)
    server.tool()(write_test)
