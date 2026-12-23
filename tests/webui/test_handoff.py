# OpenHardware - the static page's hand-off to a real board, in a browser.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""`inpage/handoff.js` on the page `tools/build_site.py` writes, per OH-377.

The link is a format two repositories share, so what is held here is what
haas-lab's `docs/integrations/openhardware-handoff.md` says it reads: the
query's `v`, `board` and `lang`, and the sketch as base64url in the fragment.
haas-lab.com is answered by a stub in the browser: nothing here leaves the
machine.

The page is `build_site.page()`'s own, served over the native cores by
`emulator_server`'s handler, so no site has to be built first. The two scripts
that put Pyodide and the compiler in the tab are answered empty: they are
`test_site_browser.py`'s and `test_compiler_page.py`'s, and a link needs
neither.

It skips -- by name -- without Playwright or without its Chromium.
"""

from __future__ import annotations

import base64
import pathlib
import threading
import urllib.parse

import pytest

sync_api = pytest.importorskip("playwright.sync_api",
                               reason="Playwright drives the browser here")

from tools import build_site  # noqa: E402
from webui import emulator_server  # noqa: E402

STATIC = pathlib.Path(__file__).resolve().parents[2] / "webui" / "static"

#: The format's board table: the boards whose chip is on a haas-lab bench.
MAPPED = {
    "Adafruit QT Py ESP32-C3", "Olimex ESP32-C3-DevKit-Lipo", "PCBCUPID Glyph C3",
    "SparkFun Pro Micro ESP32-C3", "SparkFun Thing Plus ESP32-C5",
    "XIAO-ESP32-C3-DIP", "XIAO-ESP32-C3-DIP-SMD", "XIAO-ESP32-C3-SMD",
    "XIAO-ESP32-C5-DIP", "XIAO-ESP32-C5-SMD",
    "XIAO-ESP32-S3-DIP", "XIAO-ESP32-S3-SMD", "XIAO-ESP32-S3-SMD_PAD",
}
BOARD = "XIAO-ESP32-S3-SMD"
#: The most bytes of source the format carries.
MAX_CODE_BYTES = 256_000

APP_MAIN = '#include <stdio.h>\n\nvoid app_main(void) { printf("안녕 🙂 ~~~???\\n"); }\n'
#: (sketch, the format's `lang` for it).
SKETCHES = (
    (APP_MAIN, "esp-idf-c"),
    ('const char *u = "http://a"; void app_main() {}', "esp-idf-c"),
    ("void IRAM_ATTR app_main(void)\n{}", "esp-idf-c"),
    ("char q = '\"'; void app_main(void) {} char r = '\"';", "esp-idf-c"),
    ("void setup() {}\nvoid loop() {}\n", "arduino"),
    ("void app_main(void);\nvoid setup() {}\nvoid loop() {}\n", "arduino"),
    ("// not void app_main(void)\n/* void app_main(void) */ void setup() {}", "arduino"),
    ('const char *s = "void app_main(void)"; void setup() {}', "arduino"),
)

#: Answers come after the page's modules have run, as the site's worker's do. The
#: native server can beat the pin panel's module, and then no board is drawn.
AFTER_THE_MODULES = """
const net = window.fetch;
const ready = new Promise((run) => addEventListener("DOMContentLoaded", run));
window.fetch = async (...asked) => { await ready; return net(...asked); };
"""

#: The pin panel's note once it has drawn a board: "22 of 32 pads answerable
#: · Arduino Uno". It is drawn after the picker is filled, so this is both.
DRAWN = "document.getElementById('board-pins-note').textContent.includes(' · ')"


@pytest.fixture(scope="module")
def origin():
    server = emulator_server.build_server("127.0.0.1", 0)
    html = build_site.page((STATIC / "emulator.html").read_text(encoding="utf-8"))
    if "handoff.js" not in html:
        # Until OH-376 lands, build_site.py is its file and page() does not load
        # the script, so it is put here where the site is to have it.
        html = html.replace(build_site.EMULATOR_SCRIPT_HERE,
                            '<script src="inpage/handoff.js"></script>\n'
                            + build_site.EMULATOR_SCRIPT_HERE)

    class WithPage(server.RequestHandlerClass):
        def do_GET(self) -> None:  # noqa: N802  (http.server's naming)
            if urllib.parse.urlparse(self.path).path == "/":
                self._send(200, html.encode("utf-8"), "text/html; charset=utf-8")
            else:
                super().do_GET()

    server.RequestHandlerClass = WithPage
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as playwright:
        try:
            launched = playwright.chromium.launch(args=["--enable-gpu"])
        except sync_api.Error as exc:
            pytest.skip(f"Chromium is not installed for Playwright: {exc}")
        yield launched
        launched.close()


@pytest.fixture
def opened(browser, origin):
    """Opens a path on the server and returns the page, its first board drawn."""
    context = browser.new_context()
    context.add_init_script(AFTER_THE_MODULES)
    context.route("https://haas-lab.com/**",
                  lambda route: route.fulfill(content_type="text/html", body="haas-lab"))
    for script in ("transport.js", "compile.js"):
        context.route(f"**/inpage/{script}",
                      lambda route: route.fulfill(content_type="text/javascript", body=""))

    def open_(path: str = "/"):
        page = context.new_page()
        page.goto(origin + path)
        page.wait_for_function(DRAWN)
        return page

    yield open_
    context.close()


def _pick(page, board: str) -> None:
    page.select_option("#board-pick", board)


def _sent(page) -> tuple[dict[str, str], str, object]:
    """Press the button: the link's query, its sketch, and the tab it opened."""
    with page.context.expect_page() as caught:
        page.click("#handoff-open")
    tab = caught.value
    tab.wait_for_load_state()
    link = urllib.parse.urlsplit(tab.url)
    assert (link.scheme, link.netloc, link.path) == (
        "https", "haas-lab.com", "/ide/openhardware")
    query = urllib.parse.parse_qsl(link.query, strict_parsing=True)
    key, code = link.fragment.split("=", 1)
    assert key == "code"
    assert not set(code) & set("+/="), "base64url, unpadded"
    sketch = base64.urlsafe_b64decode(code + "=" * (-len(code) % 4)).decode("utf-8")
    assert len(dict(query)) == len(query)
    return dict(query), sketch, tab


def test_the_button_is_offered_on_the_boards_haas_lab_maps_and_no_other(opened):
    page = opened()
    boards = page.eval_on_selector_all("#board-pick option", "all => all.map(o => o.value)")
    assert set(boards) > MAPPED
    offered = set()
    for board in boards:
        _pick(page, board)
        if page.is_visible("#handoff-open"):
            offered.add(board)
    assert offered == MAPPED


def test_the_link_carries_the_board_the_language_and_the_sketch(opened):
    page = opened()
    _pick(page, BOARD)
    for sketch, lang in SKETCHES:
        page.fill("#sketch-source", sketch)
        query, sent, tab = _sent(page)
        assert query == {"v": "1", "board": BOARD, "lang": lang}, sketch
        assert sent == sketch
        assert tab.evaluate("[window.opener, document.referrer]") == [None, ""]
        tab.close()


def test_a_sketch_haas_lab_would_refuse_whatever_the_board_is_not_sent(opened):
    page = opened()
    _pick(page, BOARD)
    longest = "é" * (MAX_CODE_BYTES // 2)
    for sketch, reason in ((" \n\t", "no sketch"), (longest + "x", f"{MAX_CODE_BYTES + 1} bytes")):
        page.fill("#sketch-source", sketch)
        assert page.is_disabled("#handoff-open")
        assert reason in page.inner_text("#handoff .note")
    page.fill("#sketch-source", longest)
    assert page.is_enabled("#handoff-open")
    assert _sent(page)[1] == longest


def test_board_in_the_address_opens_the_page_on_that_board(opened):
    assert opened().input_value("#board-pick") != BOARD, "BOARD must not be the default"
    page = opened("/?" + urllib.parse.urlencode({"board": BOARD}))
    assert page.input_value("#board-pick") == BOARD
    assert page.is_visible("#handoff-open")
    assert page.inner_text("#board-pins-note").endswith(f" · {BOARD}")
    assert page.inner_text("#handoff-missing") == ""


def test_a_board_this_copy_does_not_have_leaves_the_default_and_says_so(opened):
    default = opened().input_value("#board-pick")
    asked = "<b id=planted>No Such Board</b>"
    page = opened("/?" + urllib.parse.urlencode({"board": asked}))
    assert page.input_value("#board-pick") == default
    said = page.inner_text("#handoff-missing")
    assert asked in said and default in said
    assert page.locator("#planted").count() == 0


def test_the_local_servers_page_has_neither(opened):
    page = opened("/emulator.html?" + urllib.parse.urlencode({"board": BOARD}))
    assert page.locator("#handoff").count() == 0
    assert page.input_value("#board-pick") != BOARD
