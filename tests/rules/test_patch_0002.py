# OpenHardware - patch 0002 applies, compiles, and leaves no pure virtual.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""Patch 0002 adds PICSimLab's x86 board: `bsim_i8086` and `board_x86`.

Nothing in this repository builds PICSimLab, so these tests prove what can be
proved without it: the patch applies on top of 0001 to an exported copy of the
reference (never to the reference itself), the new sources compile against
upstream's own headers, and `cboard_x86` is concrete -- every pure virtual in
`board.h` has an override. The running board is proved in CI by
`.github/workflows/x86-board-probe.yml`.

The compile needs picsim's headers, which are not in PICSimLab's tree. Point
`$PICSIM_INCLUDE` at the directory holding `picsim.h`; without it, or without
g++, the compile test skips and says which is missing.
"""

import io
import os
import pathlib
import re
import shutil
import socket
import subprocess
import tarfile
import threading
import time

import pytest

from tools import x86_board_probe as probe

REPO = pathlib.Path(__file__).resolve().parents[2]
PATCHES = [
    REPO / "patches" / "0001-board-arch-x86.patch",
    REPO / "patches" / "0002-bsim-i8086-board-x86.patch",
]
NEW_SOURCES = [
    "src/sim_backend/bsim_i8086.h",
    "src/sim_backend/bsim_i8086.cc",
    "src/boards/board_x86.h",
    "src/boards/board_x86.cc",
]
PROBE = """\
#include <type_traits>
#include "boards/board_x86.h"
static_assert(!std::is_abstract<cboard_x86>::value,
              "cboard_x86 leaves a pure virtual of board.h unimplemented");
static_assert(std::is_base_of<bsim_i8086, cboard_x86>::value,
              "cboard_x86 is not built on bsim_i8086");
"""


def _git(*args, cwd):
    return subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, check=False
    )


def _patched_copy(upstream: pathlib.Path, dest: pathlib.Path) -> pathlib.Path:
    """Export the reference's HEAD into `dest` and apply 0001 then 0002."""
    archive = subprocess.run(
        ["git", "archive", "--format=tar", "HEAD"],
        cwd=upstream, capture_output=True, check=True,
    ).stdout
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        tar.extractall(dest, filter="data")
    for patch in PATCHES:
        result = _git("apply", "--check", str(patch), cwd=dest)
        assert result.returncode == 0, f"{patch.name}: {result.stderr}"
        result = _git("apply", str(patch), cwd=dest)
        assert result.returncode == 0, f"{patch.name}: {result.stderr}"
    return dest


@pytest.fixture(scope="module")
def patched(upstream, tmp_path_factory):
    before = _git("status", "--porcelain", cwd=upstream).stdout
    tree = _patched_copy(upstream, tmp_path_factory.mktemp("picsimlab"))
    after = _git("status", "--porcelain", cwd=upstream).stdout
    assert after == before, "the reference checkout was modified"
    return tree


def test_0002_applies_after_0001_and_adds_only_new_files(patched):
    for rel in NEW_SOURCES:
        assert (patched / rel).is_file(), f"{rel} missing after applying 0002"
    text = PATCHES[1].read_text(encoding="utf-8")
    # A patch that only adds files has `new file mode` on every file header.
    headers = text.count("\ndiff --git ") + text.startswith("diff --git ")
    assert headers == text.count("new file mode"), "0002 edits an upstream file"


def _compile_env():
    gxx = shutil.which("g++")
    if gxx is None:
        pytest.skip("g++ is not on PATH")
    include = os.environ.get("PICSIM_INCLUDE")
    if not include:
        pytest.skip("$PICSIM_INCLUDE is unset (the directory holding picsim.h)")
    include = pathlib.Path(include)
    if not (include / "picsim.h").is_file():
        pytest.skip(f"$PICSIM_INCLUDE={include} holds no picsim.h")
    return gxx, include


def _compile(gxx, include, tree, tmp_path):
    hdrs = tmp_path / "hdrs"
    shutil.copytree(include, hdrs / "picsim")
    probe = tmp_path / "probe.cc"
    probe.write_text(PROBE, encoding="utf-8")
    files = [str(tree / rel) for rel in NEW_SOURCES if rel.endswith(".cc")]
    # Upstream's Windows builds define _WIN_ (src/Makefile.cross), which
    # selects LoadLibrary over dlopen; mingw has no dlfcn.h.
    platform = ["-D_WIN_"] if os.name == "nt" else []
    return subprocess.run(
        [gxx, "-std=c++17", "-fsyntax-only", *platform,
         "-I", str(tree / "src"), "-I", str(hdrs), *files, str(probe)],
        capture_output=True, text=True, check=False,
    )


def test_patched_sources_compile_and_board_is_concrete(patched, tmp_path):
    gxx, include = _compile_env()
    result = _compile(gxx, include, patched, tmp_path)
    assert result.returncode == 0, result.stderr[-4000:]


def test_probe_fails_when_an_override_is_missing(upstream, tmp_path):
    # The probe must be able to fail: drop one override and it has to.
    gxx, include = _compile_env()
    tree = _patched_copy(upstream, tmp_path / "tree")
    header = tree / "src/sim_backend/bsim_i8086.h"
    lines = header.read_text(encoding="utf-8").splitlines(keepends=True)
    kept = [l for l in lines if "MGetArchitecture" not in l]
    assert len(kept) < len(lines), "bsim_i8086.h declares no MGetArchitecture"
    header.write_text("".join(kept), encoding="utf-8")
    source = tree / "src/sim_backend/bsim_i8086.cc"
    text = source.read_text(encoding="utf-8")
    # Drop the definition too, or the compile fails for the wrong reason.
    start = text.index("bsim_i8086::MGetArchitecture")
    start = text.rindex("\n", 0, start) + 1
    end = text.index("\n}", start) + 2
    source.write_text(text[:start] + text[end:], encoding="utf-8")
    result = _compile(gxx, include, tree, tmp_path)
    assert result.returncode != 0
    assert "abstract" in result.stderr or "pure virtual" in result.stderr


# -- the rules job must give the compile tests what they need (OH-375) -------

RULES_WORKFLOW = REPO / ".github" / "workflows" / "rules.yml"


def _rules_workflow():
    import yaml

    workflow = yaml.safe_load(RULES_WORKFLOW.read_text(encoding="utf-8"))
    # YAML 1.1 reads a bare `on:` key as the boolean true.
    return workflow, workflow.get("on", workflow.get(True)) or {}


def test_rules_job_sets_picsim_include_for_the_compile_tests():
    # Without $PICSIM_INCLUDE the two compile tests above skip, and a skip is
    # green: no rules run compiled 0002 against PICSimLab 9343909, whose
    # unsigned-int pin methods broke it (OH-374), and only x86-board-probe saw.
    workflow, _ = _rules_workflow()
    job = workflow["jobs"]["check"]
    steps = job["steps"]
    runs = [str(step.get("run", "")) for step in steps]
    at = next((i for i, run in enumerate(runs) if run.split()[:1] == ["pytest"]),
              None)
    assert at is not None, f"no step in {RULES_WORKFLOW.name}'s check job runs pytest"
    env = {**workflow.get("env", {}), **job.get("env", {}),
           **steps[at].get("env", {})}
    include = env.get("PICSIM_INCLUDE")
    assert include, (
        f"{RULES_WORKFLOW.name} sets no PICSIM_INCLUDE for its pytest step, so "
        "test_patched_sources_compile_and_board_is_concrete skips in CI")
    # It has to name a clone of picsim's own tree, made before pytest runs:
    # `.../picsim/include` is the include/ of a clone into `.../picsim`.
    assert include.endswith("/include"), f"PICSIM_INCLUDE={include}"
    clone = include.removesuffix("/include")
    # The URL then the target, allowing a backslash line continuation between.
    clones = re.compile(r"github\.com/lcgamboa/picsim(\.git)?[\s\\]+"
                        + re.escape(f'"{clone}"'))
    assert any(clones.search(run) for run in runs[:at]), (
        f"no step before pytest clones lcgamboa/picsim into {clone}")


def test_rules_runs_daily_so_upstream_breaks_the_day_they_land():
    # Upstream is unpinned on purpose (rules/upstream-sync.md section 4), so a
    # PICSimLab change can break the patches with no push here to notice it.
    _, triggers = _rules_workflow()
    crons = [entry.get("cron", "") for entry in triggers.get("schedule") or []]
    assert any(cron.split()[2:] == ["*", "*", "*"] for cron in crons), (
        f"{RULES_WORKFLOW.name} has no daily schedule: trigger ({crons})")


# -- the CI probe's parsers, against replies in rcontrol.cc's own formats ----

def test_probe_parses_rcontrol_replies():
    # dumpr/dumpf with a count: "%04X: " then "%02X " per byte, 16 a line.
    many = "0500: A5 5A C3 3C 01 \r\n\r\nOk\r\n>"
    assert probe.parse_dump(many) == bytes((0xA5, 0x5A, 0xC3, 0x3C, 0x01))
    # one address: "%04X: %02X \r\nOk\r\n>".
    assert probe.parse_dump("0504: 02 \r\nOk\r\n>") == b"\x02"
    two_lines = ("FFF0: " + "00 " * 16 + "\r\n" + "10000: EA \r\n\r\nOk\r\n>")
    assert len(probe.parse_dump(two_lines)) == 17
    # info: fixed-width keys from snprintf; indented port lines are not read.
    info = ("Board:     x86\r\nProcessor: 8086\r\nFrequency:    4772727 Hz\r\n"
            "Use Spare: 0\r\n  board.in[00] PWR= 1\r\nOk\r\n>")
    fields = probe.parse_info(info)
    assert (fields["Board"], fields["Processor"]) == ("x86", "8086")
    # blist: "Supported Boards:" then " name," for every board on one line.
    blist = "Supported Boards:\r\n Breadboard, x86, uCboard,\r\nOk\r\n>"
    assert "x86" in probe.parse_blist(blist)


def test_probe_parsers_refuse_what_they_cannot_read():
    for bad in ("ERROR\r\n>", "Ok\r\n>", "0500: A5 \r\n0510: 01 \r\nOk\r\n>"):
        with pytest.raises(ValueError):
            probe.parse_dump(bad)
    with pytest.raises(ValueError):
        probe.parse_info("Ok\r\n>")
    with pytest.raises(ValueError):
        probe.parse_blist("ERROR\r\n>")


def test_probe_fails_when_nothing_listens():
    # An unreachable oracle fails, never skips (conformance-fixtures §4).
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    assert probe.probe_main("127.0.0.1", port) != 0
    assert probe.probe_main("127.0.0.1", port, timeout=0.5) != 0


BANNER = ("\r\nPICSimLab Remote Control Interface\r\n\r\n  Type help "
          "to see supported commands\r\n\r\n>")


def _late_rcontrol(delay: float, answer_exit: bool, banner: bool = True):
    """A port that refuses for `delay` seconds, then accepts and counts.

    Each accepted client gets the banner, or with `banner` false is closed
    before it; with `answer_exit` it then reads one line and replies ``Ok``,
    as `exit` does, else it is dropped at once.
    """
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    accepted = []

    def serve():
        time.sleep(delay)
        with socket.socket() as srv:
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind(("127.0.0.1", port))
            srv.listen()
            srv.settimeout(3.0)
            while True:
                try:
                    conn, _ = srv.accept()
                except OSError:
                    return
                accepted.append(conn)
                with conn:
                    if not banner:
                        continue
                    conn.sendall(BANNER.encode())
                    if answer_exit:
                        conn.recv(64)
                        conn.sendall(b"Ok\r\n>")

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    return port, accepted, thread


def test_probe_retries_a_refused_connect_and_opens_one_connection():
    # Upstream's rcontrol_loop shares one `ret` across its client slots, so a
    # connection that only checks the port can close the probe's next to it
    # (run 46999487139). The probe waits by retrying its own connect instead:
    # a refused connect never reaches rcontrol, and only one is ever accepted.
    port, accepted, thread = _late_rcontrol(0.5, answer_exit=True)
    assert probe.probe_main("127.0.0.1", port, exit_only=True, timeout=30) == 0
    thread.join(10)
    assert len(accepted) == 1


def test_probe_does_not_reconnect_after_an_accepted_connection_drops():
    port, accepted, thread = _late_rcontrol(0.0, answer_exit=False)
    assert probe.probe_main("127.0.0.1", port, timeout=30) != 0
    thread.join(10)
    assert len(accepted) == 1


def test_probe_does_not_retry_a_connect_closed_before_the_banner():
    # An accepted connect that fails is not refused: it reached rcontrol, so
    # a retry would be the second connection the shared `ret` punishes.
    port, accepted, thread = _late_rcontrol(0.0, answer_exit=False, banner=False)
    assert probe.probe_main("127.0.0.1", port, timeout=5) != 0
    thread.join(10)
    assert len(accepted) == 1


def test_demo_hex_holds_the_reset_jump_and_the_program():
    memory = probe.parse_intel_hex(probe.demo_hex())
    jump = bytes(memory[probe.RESET_VECTOR + i] for i in range(5))
    assert jump == probe.RESET_JUMP == bytes((0xEA, 0x00, 0x01, 0x00, 0x00))
    assert memory[probe.PROGRAM_BASE] == probe.PROGRAM[0]
