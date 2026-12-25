# OpenHardware - tests for tests/ci_skips.py.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""A small suite is run by a real pytest, with this repository's own
`tests/conftest.py` loaded, and its report is read (OH-669)."""

from __future__ import annotations

import os
import pathlib
import re
import subprocess
import sys

import pytest

from tools import sst8088

REPO = pathlib.Path(__file__).resolve().parents[2]

SUITE = '''
import pytest

@pytest.fixture
def corpus():
    pytest.skip("no 8088 corpus, says the fixture")

def test_body():
    pytest.skip("no 8088 corpus, says the test")

@pytest.mark.skipif(True, reason="no 8088 corpus, says the mark")
def test_mark():
    pass

def test_fixture(corpus):
    pass

def test_subtest(subtests):
    with subtests.test("one"):
        pytest.skip("no 8088 corpus, says the subtest")

def test_toolchain():
    pytest.skip("no avr-g++ on PATH")

@pytest.mark.xfail(reason="the 8088 corpus disagrees")
def test_expected_failure():
    assert False

@pytest.mark.xfail(run=False, reason="the 8088 corpus would hang this")
def test_expected_failure_not_run():
    assert False
'''


def _run(tmp_path: pathlib.Path, suite: str, held: str | None) -> tuple[int, dict, str]:
    """The exit code, the summary line's counts, and the whole report."""
    (tmp_path / "test_suite.py").write_text(suite, encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k not in ("OH_CI_HAS", "PYTEST_ADDOPTS")}
    env["PYTHONPATH"] = str(REPO)
    if held is not None:
        env["OH_CI_HAS"] = held
    done = subprocess.run(
        [sys.executable, "-m", "pytest", "-rs", "-p", "tests.conftest",
         "-p", "no:cacheprovider", "--rootdir", str(tmp_path), "test_suite.py"],
        cwd=tmp_path, env=env, capture_output=True, text=True, timeout=120, check=False,
    )
    assert done.stdout.strip(), done.stderr
    summary = done.stdout.strip().splitlines()[-1]
    counts = {word.rstrip("s"): int(n) for n, word in re.findall(r"(\d+) ([a-z]+)", summary)}
    return done.returncode, counts, done.stdout


def test_a_skip_for_want_of_something_ci_has_fails_the_run(tmp_path):
    code, counts, out = _run(tmp_path, SUITE, "8088")
    assert code == 1, out
    for who in ("test", "mark", "fixture", "subtest"):
        assert f"CI says it has this, and the test skipped: Skipped: no 8088 corpus, says the {who}\n" in out
    # The mark's and the fixture's are errors, as any failure before the test
    # starts is. The subtest counts twice: itself, and the test holding it.
    assert (counts["failed"], counts["error"]) == (3, 2), out


def test_any_other_skip_and_an_xfail_are_left_as_they_are(tmp_path):
    _, counts, out = _run(tmp_path, SUITE, "8088")
    assert (counts["skipped"], counts["xfailed"]) == (1, 2), out
    assert re.search(r"SKIPPED .*no avr-g\+\+ on PATH", out), out


def test_without_the_variable_every_skip_is_a_skip(tmp_path):
    for held in (None, ""):
        code, counts, out = _run(tmp_path, SUITE, held)
        assert code == 0, out
        # pytest's short report leaves a skipped subtest out of its counts.
        assert counts == {"passed": 1, "skipped": 4, "xfailed": 2}, out
        assert "CI says" not in out


def test_an_empty_corpus_directory_fails_and_does_not_skip(tmp_path, monkeypatch):
    """So it needs no word in the pattern."""
    from tests.i8086 import test_conformance

    monkeypatch.setattr(test_conformance, "CORPUS", tmp_path)
    # A skip is caught too, or it would skip this test and read as green.
    with pytest.raises((sst8088.CorpusError, pytest.skip.Exception)) as raised:
        test_conformance._corpus_files()
    assert raised.type is sst8088.CorpusError
