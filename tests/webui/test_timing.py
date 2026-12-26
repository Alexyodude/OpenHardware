# OpenHardware - recording where time went changes nothing it records.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""`webui/timing.py` and the spans in the Python, per OH-680.

The claims `rules/latency-spans.md` makes that a test can hold: a recorded
request gets the same reply, byte for byte, as one nobody recorded; every span
is named by a string literal; none is opened inside the loop that steps an
instruction; and a span nobody asked for keeps nothing.
"""

from __future__ import annotations

import ast
import http.client
import json
import pathlib
import subprocess
import threading

import pytest

from core.i8086 import abi
from tests.webui import test_inpage
from webui import emulator_server, inpage, timing

REPO = pathlib.Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def core():
    try:
        return abi.load()
    except abi.AbiError as exc:
        pytest.skip(f"i8086 core unavailable: {exc}")


@pytest.fixture
def servers(core):
    """Two fresh loopback servers: one asked to record, one never."""
    live = [emulator_server.build_server("127.0.0.1", 0) for _ in range(2)]
    threads = [threading.Thread(target=one.serve_forever, daemon=True) for one in live]
    for thread in threads:
        thread.start()
    try:
        yield [one.server_address[:2] for one in live]
    finally:
        for one, thread in zip(live, threads, strict=True):
            one.shutdown()
            one.server_close()
            thread.join(timeout=5)


def ask(address, verb, target, body, *, record):
    connection = http.client.HTTPConnection(*address, timeout=30)
    try:
        headers = {"Content-Type": "application/json"} if verb == "POST" else {}
        if record:
            headers[timing.HEADER_ASK] = "1"
        connection.request(verb, target, body=body.encode() if verb == "POST" else None,
                           headers=headers)
        response = connection.getresponse()
        return response.status, response.read(), response.getheader(timing.HEADER_SPANS)
    finally:
        connection.close()


def check_nesting(spans):
    assert spans[0][0] == "answer the request" and spans[0][3] == -1
    for at, (name, start, end, parent) in enumerate(spans):
        assert 0 <= start <= end, spans[at]
        if at:
            assert 0 <= parent < at, spans[at]
            assert spans[parent][1] <= start and end <= spans[parent][2], (
                name, spans[at], spans[parent])


def names(spans):
    return [span[0] for span in spans]


def test_the_server_sends_the_same_bytes_whether_or_not_it_is_recorded(servers):
    recorded, plain = servers
    seen = {}
    for verb, target, body in test_inpage.STEPS:
        status, reply, header = ask(recorded, verb, target, body, record=True)
        assert (status, reply, None) == ask(plain, verb, target, body, record=False), (
            f"{verb} {target} {body[:60]!r}")
        if header is None:
            # Refused before the route was looked at, as a body that is no JSON.
            assert status in (400, 413), (status, target)
            continue
        spans = json.loads(header)
        check_nesting(spans)
        if status == 200:
            seen[verb, target.partition("?")[0]] = names(spans)
    # The board's own run, load and read, and the 8086's run.
    assert "step the core" in seen["POST", "/api/board/run"]
    assert "step the core" in seen["POST", "/api/run"]
    assert {"open the core", "read the image", "load the core"} <= set(
        seen["POST", "/api/board/load"])
    assert {"wait for the machine", "read the registers", "read memory", "read the UART",
            "read the pins", "disassemble", "read the devices", "encode the reply"} <= set(
        seen["GET", "/api/board/state"])


def test_the_tab_answers_the_same_bytes_whether_or_not_it_is_recorded(core):
    recorded, plain = inpage.InPage(), inpage.InPage()
    for verb, target, body in test_inpage.STEPS:
        status, reply, header = recorded.timed_answer(verb, target, body)
        assert (status, reply) == plain.answer(verb, target, body), f"{verb} {target}"
        check_nesting(json.loads(header))


def test_a_span_nobody_asked_for_keeps_nothing():
    assert timing.reply_header() is None
    assert timing.span("a") is timing.span("b")
    with timing.recording():
        with timing.span("a"):
            pass
    assert timing.reply_header() is None


def test_a_span_that_fails_still_ends_and_gives_its_place_back():
    with timing.recording():
        with timing.span("outer"):
            with pytest.raises(ValueError, match="broke"):
                with timing.span("inner"):
                    raise ValueError("broke")
            with timing.span("next"):
                pass
        spans = json.loads(timing.reply_header())
    assert [(name, parent) for name, _start, _end, parent in spans] == [
        ("outer", -1), ("inner", 0), ("next", 0)]


def test_one_threads_recording_is_not_anothers():
    got = []
    with timing.recording():
        thread = threading.Thread(target=lambda: got.append(timing.reply_header()))
        thread.start()
        thread.join()
    assert got == [None]


def spans_in(source, where):
    """Each `timing.span(...)` in a file, with the loops it is written inside."""
    found = []

    def walk(node, loops):
        if isinstance(node, ast.Call) and ast.unparse(node.func) in ("timing.span", "span"):
            found.append((where, node, loops))
        inside = (*loops, node) if isinstance(node, (ast.For, ast.While, ast.comprehension)) \
            else loops
        for child in ast.iter_child_nodes(node):
            # A function defined in a loop is not run by it.
            walk(child, () if isinstance(child, (ast.FunctionDef, ast.Lambda)) else inside)

    walk(ast.parse(source), ())
    return found


def bad_spans(source, where):
    wrong = []
    for file, call, loops in spans_in(source, where):
        name = call.args[0] if call.args else None
        if not (isinstance(name, ast.Constant) and isinstance(name.value, str)):
            wrong.append(f"{file}:{call.lineno}: a span's name is a string literal")
        if loops:
            wrong.append(f"{file}:{call.lineno}: a span goes round a loop, not inside it")
    return wrong


def test_every_span_is_a_literal_name_round_a_batch():
    tracked = subprocess.run(["git", "ls-files", "webui/*.py", "core/*.py"], cwd=REPO,
                             capture_output=True, text=True, check=True).stdout.split()
    assert "webui/api.py" in tracked
    wrong = []
    for path in tracked:
        source = (REPO / path).read_text(encoding="utf-8")
        if "timing" in source and path != "webui/timing.py":
            wrong += bad_spans(source, path)
    assert wrong == []


def test_the_check_above_refuses_a_made_name_and_a_span_inside_a_loop():
    assert bad_spans('with timing.span("read the pins"):\n    pass\n', "a.py") == []
    assert len(bad_spans('with timing.span(f"load {board}"):\n    pass\n', "a.py")) == 1
    assert len(bad_spans('for _ in range(9):\n    with timing.span("step"):\n'
                         '        cpu.step()\n', "a.py")) == 1
