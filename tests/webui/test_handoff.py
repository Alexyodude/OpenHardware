# OpenHardware - the static site's links to and from haas-lab.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""`webui/static/inpage/handoff.js`, against docs/integrations/haas-lab.md.

In Chromium, on a page with the four elements the script needs and a board
list filled later, as emulator.js fills it. No built site: that the built page
has those elements is `test_site_browser.py`'s. The browser tests skip by name
without Playwright or its Chromium.
"""

from __future__ import annotations

import base64
import json
import pathlib
import re
import urllib.parse

import pytest

from webui.boards import catalogue

REPO = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = (REPO / "webui" / "static" / "inpage" / "handoff.js").read_text(encoding="utf-8")

#: The chips on haas-lab's benches, by its docs/bench/boards/.
BENCH_CHIPS = {"ESP32-C3", "ESP32-C5", "ESP32-S3"}

ORIGIN = "https://sim.test/"
PAGE = """<!doctype html><p id="inpage-board"></p>
<select id="board-pick"></select><textarea id="sketch-source"></textarea>
<div><button id="sketch-build">Build</button></div>
<script>
  window.opened = []; window.changes = [];
  window.open = (...args) => { window.opened.push(args); return null; };
  const pick = document.getElementById("board-pick");
  pick.addEventListener("change", () => window.changes.push(pick.value));
  // As emulator.js does it: the options, then the default, with no event.
  window.fill = (names) => {
    pick.replaceChildren(...names.map((name) => new Option(name, name)));
    pick.value = names[0];
  };
</script>
<script src="handoff.js"></script>"""

UNO, C3 = "Arduino Uno", "Adafruit QT Py ESP32-C3"


def _listed() -> set[str]:
    block = re.search(r"const BOARDS = new Set\(\[(.*?)\]\)", SCRIPT, re.S).group(1)
    return set(re.findall(r'"([^"]+)"', block))


def test_the_button_is_offered_on_every_board_with_a_bench_chip_and_no_other():
    ours = {board.name for board in catalogue.catalogue() if board.chip in BENCH_CHIPS}
    assert ours
    assert _listed() == ours


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api",
                                   reason="Playwright drives the browser here")
    with sync_api.sync_playwright() as playwright:
        try:
            launched = playwright.chromium.launch()
        except sync_api.Error as exc:
            pytest.skip(f"Playwright has no Chromium here: {exc}")
        yield launched
        launched.close()


@pytest.fixture
def open_page(browser):
    context = browser.new_context()

    def answer(route):
        script = urllib.parse.urlsplit(route.request.url).path == "/handoff.js"
        route.fulfill(body=SCRIPT if script else PAGE,
                      content_type="text/javascript" if script else "text/html")
    context.route("**/*", answer)

    def opened(query: str = "", boards: tuple[str, ...] = (UNO, C3)):
        page = context.new_page()
        page.goto(ORIGIN + query)
        page.evaluate("(names) => window.fill(names)", list(boards))
        return page
    yield opened
    context.close()


def test_the_button_opens_the_version_1_link_with_the_code_in_the_fragment(open_page):
    page = open_page(f"?board={urllib.parse.quote(C3)}")
    source = "void loop() { /* 한글 ~~~ ??? */ }\n"
    page.fill("#sketch-source", source)
    page.click("#sketch-real")
    [[url, target, features]] = page.evaluate("window.opened")
    parts = urllib.parse.urlsplit(url)
    assert f"{parts.scheme}://{parts.netloc}{parts.path}" == \
        "https://haas-lab.com/ide/openhardware"
    assert urllib.parse.parse_qs(parts.query) == {
        "v": ["1"], "board": [C3], "lang": ["arduino"]}
    code = parts.fragment.removeprefix("code=")
    assert re.fullmatch(r"[A-Za-z0-9_-]+", code)
    assert base64.urlsafe_b64decode(code + "=" * (-len(code) % 4)).decode() == source
    assert (target, features) == ("_blank", "noopener")


def test_the_button_is_hidden_on_a_board_haas_lab_does_not_have(open_page):
    page = open_page()
    assert page.is_hidden("#sketch-real")
    page.select_option("#board-pick", C3)
    assert page.is_visible("#sketch-real")
    page.select_option("#board-pick", UNO)
    assert page.is_hidden("#sketch-real")


def test_the_page_says_before_the_press_that_a_sketch_cannot_run_there_yet(open_page):
    page = open_page(boards=(C3,))
    assert "cannot build Arduino sketches yet" in page.inner_text("#sketch-handoff")


def test_an_empty_sketch_and_one_over_the_limit_are_refused_with_the_reason(open_page):
    page = open_page(boards=(C3,))
    page.click("#sketch-real")
    assert "box is empty" in page.inner_text("#sketch-handoff")
    # Two bytes each in UTF-8, so the limit is held in bytes, not characters.
    page.fill("#sketch-source", "é" * 128_001)
    page.click("#sketch-real")
    assert "256002 bytes" in page.inner_text("#sketch-handoff")
    assert page.evaluate("window.opened") == []
    page.fill("#sketch-source", "é" * 128_000)
    page.click("#sketch-real")
    assert len(page.evaluate("window.opened")) == 1


def test_board_in_the_address_beats_the_default_and_says_so_to_the_page(open_page):
    page = open_page(f"?board={urllib.parse.quote(C3)}")
    assert page.input_value("#board-pick") == C3
    assert page.evaluate("window.changes") == [C3]


def test_a_board_the_page_does_not_have_is_named_and_the_default_kept(open_page):
    page = open_page("?board=%3Cb%3ENope")
    assert page.input_value("#board-pick") == UNO
    assert '"<b>Nope"' in page.inner_text("#inpage-board")


def test_no_board_in_the_address_changes_nothing(open_page):
    page = open_page()
    assert json.loads(page.evaluate("JSON.stringify(window.changes)")) == []
    assert page.inner_text("#inpage-board") == ""
