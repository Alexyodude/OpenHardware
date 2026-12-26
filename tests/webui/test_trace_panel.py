# OpenHardware - the Timing panel, pressed in a browser.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""`webui/static/trace-panel.js` on the local server's page (OH-680).

`test_trace.py` holds the arithmetic and `test_trace_seams.py` the spans. This
holds what a person sees: that the button says what pressing it will do, that
the panel's figures are the recording's own, that the saved file has the same
spans, and that a recording which fills up is shown and not thrown away.

It skips -- by name -- without Playwright, without its Chromium, or without the
core that runs the board.
"""

from __future__ import annotations

import json
import pathlib
import threading

import pytest

sync_api = pytest.importorskip("playwright.sync_api",
                               reason="Playwright drives the browser here")

from core.avr import abi  # noqa: E402
from webui import emulator_server  # noqa: E402

BLINK = pathlib.Path(__file__).resolve().parents[1] / "avr" / "blink" / "blink.bin"


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as playwright:
        try:
            launched = playwright.chromium.launch()
        except sync_api.Error as exc:
            pytest.skip(f"Chromium is not installed for Playwright: {exc}")
        yield launched
        launched.close()


@pytest.fixture
def page(browser):
    """The page with a program in an Uno and the Timing panel open."""
    try:
        abi.load()
    except abi.AbiError as exc:
        pytest.skip(f"avr core unavailable: {exc}")
    server = emulator_server.build_server("127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    context = browser.new_context()
    context.set_default_timeout(120_000)
    page = context.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto("http://{}:{}/".format(*server.server_address[:2]))
    page.wait_for_function("window.openHardwareTrace"
                           " && document.getElementById('board-pick').options.length > 0")
    page.select_option("#board-pick", "Arduino Uno")
    if not page.is_visible("#board-base"):
        page.click(".compiled > summary")
    page.set_input_files("#board-file", str(BLINK))
    page.fill("#board-base", "0x0")
    page.click("#board-load")
    page.wait_for_function("!document.getElementById('board-step').disabled")
    page.click("#timing > summary")
    yield page
    context.close()
    server.shutdown()
    server.server_close()
    assert errors == []


def _spans(page) -> list[dict]:
    return page.evaluate("window.openHardwareTrace.spans")


def _step(page, times: int) -> None:
    """Press Step and wait until its span has ended, `times` times."""
    for done in range(1, times + 1):
        page.click("#board-step")
        page.wait_for_function(
            """(done) => window.openHardwareTrace.spans.filter((span) =>
                 span.name === 'step the board once' && span.end !== null).length >= done""",
            arg=done)


def test_record_step_stop_shows_and_saves_what_was_recorded(page):
    assert page.text_content("#timing-record") == "Record"
    assert page.is_hidden("#timing-result")
    page.click("#timing-record")
    assert page.text_content("#timing-record") == "Stop recording"
    _step(page, 3)
    page.click("#timing-record")
    assert page.text_content("#timing-record") == "Record"
    assert page.is_visible("#timing-result")

    # The picker's count, the flame's and the table's are of the same spans.
    page.select_option("#timing-root", "step the board once")
    assert page.text_content("#timing-root option:checked") == "step the board once (3)"
    assert page.text_content("#timing-frames").startswith("3 frames, median ")
    rows = page.evaluate("""() => Object.fromEntries(
        [...document.querySelectorAll('#timing-stages tr')].map((row) =>
          [row.children[0].textContent, row.lastElementChild.textContent]))""")
    assert rows["step the board once"] == rows["request: run the board"] == "3"
    assert rows["compile the sketch"].startswith("Not measured: ")

    spans = _spans(page)
    with page.expect_download() as download:
        page.click("#timing-save")
    saved = json.loads(pathlib.Path(download.value.path()).read_text(encoding="utf-8"))
    assert sorted(event["name"] for event in saved["traceEvents"] if event["ph"] == "X") \
        == sorted(span["name"] for span in spans)
    assert saved["otherData"]["stopped_because_full"] is False

    # The stacks are of the picked frames, and add up to one of them.
    with page.expect_download() as download:
        page.click("#timing-save-stacks")
    lines = pathlib.Path(download.value.path()).read_text(encoding="utf-8").splitlines()
    stacks = {stack: int(us) for stack, us in (line.rsplit(" ", 1) for line in lines)}
    assert {stack.split(";")[0] for stack in stacks} == {"step the board once"}
    assert any(stack.endswith(";step the core") for stack in stacks)
    whole = [span["end"] - span["start"] for span in spans
             if span["name"] == "step the board once"]
    assert sum(stacks.values()) == pytest.approx(sum(whole) / 3 * 1000, abs=len(stacks))

    # Record again starts an empty one.
    page.click("#timing-record")
    assert page.is_hidden("#timing-result") and page.is_disabled("#timing-save")


def test_a_recording_that_fills_up_is_shown_as_if_it_had_been_stopped(page):
    page.evaluate("window.openHardwareTrace.limit = 6")
    page.click("#timing-record")
    page.click("#board-step")
    page.wait_for_function("document.getElementById('timing-record').textContent === 'Record'")
    assert "It stopped by itself" in page.text_content("#timing-status")
    assert page.is_visible("#timing-result") and page.is_enabled("#timing-save")
    assert len(_spans(page)) == 6


def test_the_arrow_keys_walk_the_flame_graph_from_one_tab_stop(page):
    page.click("#timing-record")
    _step(page, 1)
    page.click("#timing-record")
    page.select_option("#timing-root", "step the board once")
    stops = page.locator("#timing-flame [tabindex='0']")
    here = "document.activeElement.getAttribute('aria-label').split('. ')[0]"
    assert stops.count() == 1
    stops.focus()
    assert page.evaluate(here) == "step the board once"
    page.keyboard.press("ArrowDown")
    inside = page.evaluate(here)
    assert inside != "step the board once"
    assert page.text_content("#timing-flame-tip .tip-name") == inside
    page.keyboard.press("ArrowRight")
    assert page.evaluate(here) != inside
    page.keyboard.press("ArrowUp")
    assert page.evaluate(here) == "step the board once"
    assert stops.count() == 1
