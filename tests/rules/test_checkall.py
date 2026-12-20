# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""tools/checkall.py --quiet must show the end of a failing row (OH-318).

pytest prints its progress dots first and the names of what failed last, so
a runner that keeps only the head of a failing row's output keeps the dots
and drops the one thing a reader needs.
"""
from __future__ import annotations

import pytest

from tools import checkall

# A pytest-shaped failure: more progress lines than the runner keeps, then the
# short summary that names the failing test.
PYTEST_LIKE = (
    "import sys\n"
    "for i in range(40):\n"
    "    print(f'tests/rules/test_{i:02d}.py ' + '.' * 60)\n"
    "print('=========== short test summary info ===========')\n"
    "print('FAILED tests/rules/test_x.py::test_the_name_a_reader_needs')\n"
    "print('====== 1 failed, 2400 passed in 90.00s ======')\n"
    "sys.exit(1)\n"
)


@pytest.mark.xfail(
    strict=True,
    raises=AssertionError,
    reason="OH-318: the tail fix is in tools/checkall.py, which OH-149 claims; "
           "remove this marker with the fix",
)
def test_quiet_failing_row_ends_with_the_failure_summary(monkeypatch, capsys):
    monkeypatch.setattr(checkall, "CHECKS", [
        ("a pytest-shaped row", ["-c", PYTEST_LIKE], "anything", "fail it"),
    ])
    monkeypatch.setattr(checkall, "missing_from_table", lambda: [])

    assert checkall.main(["--quiet"]) == 1

    out = capsys.readouterr().out
    assert "FAILED tests/rules/test_x.py::test_the_name_a_reader_needs" in out
    assert "1 failed, 2400 passed" in out
    # The row's output is still cut: the earliest progress line is not shown.
    assert "tests/rules/test_00.py" not in out
