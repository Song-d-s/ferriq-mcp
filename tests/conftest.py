import pytest

BELL = """OPENQASM 2.0;
include "qelib1.inc";
qreg q[2];
creg c[2];
h q[0];
cx q[0], q[1];
measure q -> c;
"""


@pytest.fixture
def bell():
    return BELL


def qasm(n: int, body: str, regs: str | None = None) -> str:
    regs = regs or f"qreg q[{n}];"
    return f'OPENQASM 2.0;\ninclude "qelib1.inc";\n{regs}\n{body}\n'
