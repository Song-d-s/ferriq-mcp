"""Reading OpenQASM 2.0 programs and building variants of them.

Ferriq's own parser does the real work (`ferriq.parse_qasm`). This module
adds a small statement splitter, so tools can run a program one statement at
a time or prepend a state preparation to it.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass

import ferriq
from mcp.server.mcpserver.exceptions import ToolError as _MCPToolError

from . import limits


class ToolError(_MCPToolError):
    """A problem with the caller's input. The MCP server sends its message back to the assistant."""


@dataclass(frozen=True)
class Statement:
    text: str
    kind: str  # "header", "qreg", "gate", "measure", "other"


_HEADER_WORDS = ("OPENQASM", "include", "creg", "gate", "opaque")


def _strip_comments(source: str) -> str:
    out, i, n = [], 0, len(source)
    in_string = False
    while i < n:
        ch = source[i]
        if ch == '"':
            in_string = not in_string
        if not in_string and source.startswith("//", i):
            j = source.find("\n", i)
            i = n if j == -1 else j
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def split_statements(source: str) -> list[Statement]:
    """Split a program into top-level statements.

    A `gate` definition, braces included, counts as one statement.
    """
    text = _strip_comments(source)
    statements: list[Statement] = []
    buf: list[str] = []
    depth = 0
    for ch in text:
        buf.append(ch)
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and "".join(buf).lstrip().startswith(("gate", "opaque")):
                statements.append(_classify("".join(buf).strip()))
                buf = []
        elif ch == ";" and depth == 0:
            statements.append(_classify("".join(buf).strip()))
            buf = []
    rest = "".join(buf).strip()
    if rest:
        statements.append(_classify(rest))
    return statements


def _classify(text: str) -> Statement:
    word = re.split(r"[\s(\[;]", text, maxsplit=1)[0]
    if word == "qreg":
        return Statement(text, "qreg")
    if word in _HEADER_WORDS:
        return Statement(text, "header")
    if word == "measure":
        return Statement(text, "measure")
    if word == "barrier":
        return Statement(text, "other")
    return Statement(text, "gate")


def join(statements: list[Statement]) -> str:
    return "\n".join(s.text for s in statements) + "\n"


def load(source: str, max_qubits: int = limits.MAX_QUBITS) -> ferriq.QasmProgram:
    """Parse a program and check it against the size limits."""
    if not isinstance(source, str) or not source.strip():
        raise ToolError("Pass the circuit as OpenQASM 2.0 text, starting with 'OPENQASM 2.0;'.")
    if len(source) > limits.MAX_SOURCE_CHARS:
        raise ToolError(
            f"The program is {len(source):,} characters; the limit is {limits.MAX_SOURCE_CHARS:,}."
        )
    try:
        program = ferriq.parse_qasm(source)
    except ferriq.QasmError as e:
        raise ToolError(f"OpenQASM error: {e}") from None
    n = program.circuit.num_qubits
    if n > max_qubits:
        raise ToolError(f"The circuit has {n} qubits; this tool handles up to {max_qubits}.")
    return program


def qubit_names(program: ferriq.QasmProgram) -> list[str]:
    """`name[k]` for every qubit, indexed by Ferriq's qubit number."""
    names = [""] * program.circuit.num_qubits
    for name, offset, size in program.qregs:
        for k in range(size):
            names[offset + k] = f"{name}[{k}]"
    return names


def with_preparation(source: str, program: ferriq.QasmProgram, angles) -> str:
    """The program with a `U(theta, phi, lambda)` on each qubit first.

    `angles[q]` is `(theta, phi, lam)` for qubit q, or None to leave it in
    |0>. `U` is built into OpenQASM 2.0, so this works without qelib1.inc.
    """
    statements = split_statements(source)
    last_qreg = max(i for i, s in enumerate(statements) if s.kind == "qreg")
    names = qubit_names(program)
    prep = [
        Statement(f"U({a[0]!r},{a[1]!r},{a[2]!r}) {names[q]};", "gate")
        for q, a in enumerate(angles)
        if a is not None
    ]
    return join(statements[: last_qreg + 1] + prep + statements[last_qreg + 1 :])


def basis_preparation(n: int, index: int):
    """Angles that turn |0...0> into the basis state `index`."""
    return [(math.pi, 0.0, math.pi) if (index >> q) & 1 else None for q in range(n)]


def gate_prefixes(source: str, max_steps: int):
    """(statement text, program with the first k gate statements) for each k."""
    statements = split_statements(source)
    kept = [s for s in statements if s.kind in ("header", "qreg")]
    gates = [s for s in statements if s.kind == "gate"]
    truncated = len(gates) > max_steps
    out = []
    for k, g in enumerate(gates[:max_steps], start=1):
        out.append((g.text, join(kept + gates[:k])))
    return out, truncated
