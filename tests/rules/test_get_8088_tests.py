# OpenHardware — tests for the SST8088 corpus fetch.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""`tools/get_8088_tests.sh --opcodes`, asked for files by a real curl against
a local server.

The suite checks whatever corpus files it finds, so a slice that arrives with a
hole in it has to stop here: on 2026-12-25 a green CI run had lost ten of its
opcodes, each reported as "no corpus file".
"""

from __future__ import annotations

import collections
import contextlib
import http.server
import pathlib
import re
import shutil
import subprocess
import threading

import pytest

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "tools" / "get_8088_tests.sh"

#: By full path: `bash` alone is WSL's launcher to Windows, whatever PATH says.
BASH = shutil.which("bash")

pytestmark = pytest.mark.skipif(
    not (BASH and shutil.which("curl")) or "system32" in BASH.lower(),
    reason="no bash and curl on PATH (Git Bash has both)",
)


@contextlib.contextmanager
def _corpus(answers: dict[str, list[int]], retry_after: int | None = None):
    """A server that answers each file with its statuses in turn, the last one
    for good, and asks for a wait of `retry_after` seconds. Yields its address
    and the count of requests for each file."""
    asked: collections.Counter = collections.Counter()

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            name = self.path.rsplit("/", 1)[-1].removesuffix(".json.gz")
            statuses = answers[name]
            status = statuses[min(asked[name], len(statuses) - 1)]
            asked[name] += 1
            body = f"{name} {status}".encode()
            self.send_response(status)
            self.send_header("Content-Length", str(len(body)))
            if retry_after is not None:
                self.send_header("Retry-After", str(retry_after))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            yield f"http://127.0.0.1:{server.server_port}", asked
        finally:
            server.shutdown()


def _fetch(tmp_path: pathlib.Path, address: str, *opcodes: str):
    """The script, with the corpus's address and the wait between tries
    changed. It writes under the directory it is run in."""
    text, addressed = re.subn(r'(?m)^RAW=.*$', f'RAW="{address}"', SCRIPT.read_text(encoding="utf-8"))
    assert addressed == 1, "the script no longer sets RAW on a line of its own"
    script = tmp_path / "get.sh"
    script.write_text(text.replace("--retry 5 ", "--retry 5 --retry-delay 1 "), encoding="utf-8", newline="\n")
    done = subprocess.run(
        [BASH, script.name, "--opcodes", *opcodes],
        cwd=tmp_path, capture_output=True, text=True, timeout=60, check=False,
    )
    held = {p.name.removesuffix(".json.gz"): p.read_text() for p in tmp_path.rglob("*.json.gz")}
    return done, held


def test_a_whole_slice_is_fetched(tmp_path):
    with _corpus({"00": [200], "D0.4": [200]}) as (address, _):
        done, held = _fetch(tmp_path, address, "00", "d0.4")
    assert done.returncode == 0, done.stderr
    assert held == {"00": "00 200", "D0.4": "D0.4 200"}
    assert "2 opcode file(s)" in done.stdout


def test_a_download_refused_once_is_asked_for_again(tmp_path):
    with _corpus({"00": [200], "B8": [403, 200]}) as (address, asked):
        done, held = _fetch(tmp_path, address, "00", "B8")
    assert done.returncode == 0, done.stderr
    assert held["B8"] == "B8 200"
    assert asked["B8"] == 2


def test_one_file_that_never_arrives_fails_the_fetch_and_is_named(tmp_path):
    with _corpus({"00": [200], "B8": [403], "D6": [200]}) as (address, _):
        done, held = _fetch(tmp_path, address, "00", "B8", "D6")
    assert done.returncode == 1, done.stdout
    assert "2 of 3 opcode file(s) fetched. Not fetched: B8\n" in done.stderr
    assert "403" in done.stderr, "curl's own reason is hidden"
    # What did arrive is kept, so a second run asks only for the rest.
    assert set(held) == {"00", "D6"}


def test_a_name_the_corpus_does_not_have_fails_the_fetch(tmp_path):
    # HLT cannot be single-stepped, so the corpus has no F4.
    with _corpus({"00": [200], "F4": [404]}) as (address, _):
        done, held = _fetch(tmp_path, address, "00", "F4")
    assert done.returncode == 1, done.stdout
    assert "Not fetched: F4\n" in done.stderr
    assert "404" in done.stderr, "curl's own reason is hidden"
    assert set(held) == {"00"}


def test_a_group_opcode_asks_for_the_file_of_each_reg_field(tmp_path):
    fields = {f"83.{reg}" for reg in range(8)} | {"FE.0", "FE.1"}
    with _corpus({name: [200] for name in fields}) as (address, _):
        done, held = _fetch(tmp_path, address, "83", "fe")
    assert done.returncode == 0, done.stderr
    assert set(held) == fields


def test_a_server_asking_for_a_long_wait_does_not_hold_the_run(tmp_path):
    # curl 8.18 gives up on the wait with exit 0 and no file; 8.5 exits 22.
    with _corpus({"00": [429]}, retry_after=3600) as (address, _):
        done, _held = _fetch(tmp_path, address, "00")
    assert done.returncode == 1, done.stdout
    assert "429" in done.stderr, "curl's own reason is hidden"
