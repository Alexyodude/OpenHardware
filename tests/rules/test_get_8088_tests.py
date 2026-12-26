# OpenHardware — tests for the SST8088 corpus fetch.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""`tools/get_8088_tests.sh --opcodes`, asked for files by a real git from a
local repository.

The suite checks whatever corpus files it finds, so a slice that arrives with a
hole in it has to stop here: on 2026-12-25 a green CI run had lost ten of its
opcodes, each reported as "no corpus file".
"""

from __future__ import annotations

import os
import pathlib
import re
import shutil
import subprocess

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "tools" / "get_8088_tests.sh"

#: By full path: `bash` alone is WSL's launcher to Windows, whatever PATH says.
BASH = shutil.which("bash")
GIT = shutil.which("git")

pytestmark = pytest.mark.skipif(
    not (BASH and GIT) or "system32" in BASH.lower(),
    reason="no bash and git on PATH (Git Bash has both)",
)

#: The machine's own git settings are not what is tested, and a GIT_DIR, which
#: git sets for a hook, would put the stand-in's commits in the caller's repository.
ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
ENV |= {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}


def _corpus(tmp_path: pathlib.Path, *names: str) -> str:
    """A repository with a file for each name, and its address. The address is
    a file:// one: git ignores --filter and --depth for a plain path."""
    repo = tmp_path / "corpus"
    (repo / "v2").mkdir(parents=True)
    for name in names:
        (repo / "v2" / f"{name}.json.gz").write_text(f"{name} whole")
    for command in (
        ["init", "-q"],
        ["config", "uploadpack.allowFilter", "true"],
        ["add", "."],
        ["-c", "user.name=t", "-c", "user.email=t@localhost", "commit", "-q", "-m", "corpus"],
    ):
        subprocess.run([GIT, "-C", str(repo), *command], env=ENV, check=True)
    return repo.as_uri()


def _fetch(tmp_path: pathlib.Path, address: str, *opcodes: str, **env: str):
    """The script, with the corpus's address changed, and the files it left
    where the tests look. It writes under the directory it is run in."""
    text, addressed = re.subn(r"(?m)^REPO=.*$", f'REPO="{address}"', SCRIPT.read_text(encoding="utf-8"))
    assert addressed == 1, "the script no longer sets REPO on a line of its own"
    script = tmp_path / "get.sh"
    script.write_text(text, encoding="utf-8", newline="\n")
    done = subprocess.run(
        [BASH, script.name, "--opcodes", *opcodes], env={**ENV, **env},
        cwd=tmp_path, capture_output=True, text=True, timeout=60, check=False,
    )
    held = (tmp_path / "third_party/sst8088/v2").glob("*.json.gz")
    return done, {p.name.removesuffix(".json.gz"): p.read_text() for p in held}


def _left_behind(tmp_path: pathlib.Path) -> list[str]:
    return [p.name for p in (tmp_path / "third_party/sst8088").iterdir() if p.name != "v2"]


def test_a_whole_slice_comes_in_one_fetch(tmp_path):
    address = _corpus(tmp_path, "00", "B8", "D0.4", "D6")
    trace = tmp_path / "trace"
    done, held = _fetch(tmp_path, address, "00", "b8", "d0.4", GIT_TRACE2_EVENT=str(trace))
    assert done.returncode == 0, done.stderr
    assert held == {"00": "00 whole", "B8": "B8 whole", "D0.4": "D0.4 whole"}
    assert "3 opcode file(s)" in done.stdout
    assert _left_behind(tmp_path) == []
    # Git gets the files a clone left out with a `git fetch` of its own.
    assert len(re.findall(r'"event":"cmd_name".*"name":"fetch"', trace.read_text())) == 1


def test_a_second_run_asks_only_for_what_is_missing(tmp_path):
    address = _corpus(tmp_path, "00", "B8")
    _fetch(tmp_path, address, "00")
    kept = tmp_path / "third_party/sst8088/v2/00.json.gz"
    kept.write_text("from the first run")
    done, held = _fetch(tmp_path, address, "00", "B8")
    assert done.returncode == 0, done.stderr
    assert held == {"00": "from the first run", "B8": "B8 whole"}
    # With nothing missing, no server is asked at all.
    done, _ = _fetch(tmp_path, (tmp_path / "nowhere").as_uri(), "00", "B8")
    assert done.returncode == 0, done.stderr


def test_a_name_the_corpus_does_not_have_fails_the_fetch_and_is_named(tmp_path):
    # HLT cannot be single-stepped, so the corpus has no F4.
    done, held = _fetch(tmp_path, _corpus(tmp_path, "00", "D6"), "00", "F4", "D6")
    assert done.returncode == 1, done.stdout
    assert "2 of 3 opcode file(s) fetched. Not fetched: F4\n" in done.stderr
    # What did arrive is kept, so a second run asks only for the rest.
    assert set(held) == {"00", "D6"}


def test_a_name_given_twice_is_not_reported_missing(tmp_path):
    done, held = _fetch(tmp_path, _corpus(tmp_path, "D0.4"), "d0.4", "D0.4")
    assert done.returncode == 0, done.stderr
    assert set(held) == {"D0.4"}


def test_a_group_opcode_asks_for_the_file_of_each_reg_field(tmp_path):
    fields = {f"83.{reg}" for reg in range(8)} | {"FE.0", "FE.1"}
    done, held = _fetch(tmp_path, _corpus(tmp_path, *fields), "83", "fe")
    assert done.returncode == 0, done.stderr
    assert set(held) == fields


def test_a_server_that_does_not_answer_fails_the_fetch_with_gits_reason(tmp_path):
    done, held = _fetch(tmp_path, (tmp_path / "nowhere").as_uri(), "00")
    assert done.returncode != 0, done.stdout
    assert "nowhere" in done.stderr, "git's own reason is hidden"
    assert held == {}
    assert _left_behind(tmp_path) == []


def test_a_run_killed_in_the_middle_leaves_no_file_the_next_takes_for_whole(tmp_path):
    address = _corpus(tmp_path, "00")
    # A git that is cut short while it writes the files, and the run with it.
    cut = tmp_path / "bin" / "git"
    cut.parent.mkdir()
    cut.write_text(
        f"""#!/bin/bash
"{pathlib.Path(GIT).as_posix()}" "$@" || exit
case " $* " in
  *" checkout "*)
    echo cut > "$2/v2/00.json.gz"
    kill -KILL $PPID ;;
esac
""", encoding="utf-8", newline="\n")
    cut.chmod(0o755)
    path = os.pathsep.join([str(cut.parent), os.environ["PATH"]])
    done, _ = _fetch(tmp_path, address, "00", PATH=path)
    assert done.returncode != 0, "the run was not killed"
    done, held = _fetch(tmp_path, address, "00")
    assert done.returncode == 0, done.stderr
    assert held == {"00": "00 whole"}
