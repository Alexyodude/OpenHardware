# OpenHardware - the built site, in a browser, with nothing behind it.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""`build/site/` served as plain files and driven in Chromium, per OH-239.

`test_site_pyodide.py` holds the bundle's answers to the native build's under
node. This holds what only a page shows: that `inpage/transport.js` takes the
page's own `fetch` calls to the Worker, that the page's controls drive it --
a sample from the toolbar, a board from an image chosen in the file picker --
and that for a board it has no compiler for, the copy says so before anyone
presses Build. `test_compiler_page.py` holds the boards it does build.

The server here is `http.server`'s file handler, so an `/api/` request
answered at all was answered inside the tab: the handler has no such route and
would say 404. It adds to each file what Cloudflare Pages would by the build's
`_headers`, so all of this runs under the site's Content-Security-Policy, and
every test that opens the page fails if the browser reports a breach (OH-246).

It skips -- by name -- without Playwright, without its Chromium, or without a
build: `python tools/build_site.py`.
"""

from __future__ import annotations

import contextlib
import fnmatch
import functools
import hashlib
import http.server
import json
import pathlib
import threading
import time
import tomllib
import urllib.parse

import pytest

from tools import build_site

sync_api = pytest.importorskip("playwright.sync_api",
                               reason="Playwright drives the browser here")

REPO = pathlib.Path(__file__).resolve().parents[2]
SITE = REPO / "build" / "site"
TESTS = REPO / "tests"

#: Long, because the first request waits for Pyodide to boot and the cores to
#: compile, which on a slow runner is tens of seconds.
BOOT_MS = 120_000

#: A board the local server builds and this copy has no compiler for: a
#: row of tools/board_manifest.py, whose recipe is its own -- its chip's
#: with the board's own pin table -- and not the one the copy carries.
NOT_BUILT_HERE = "Adafruit QT Py ESP32-C3"

#: A board haas-lab has on a bench, and not the one the page opens on.
ON_A_BENCH = "XIAO-ESP32-S3-SMD"


def _headers(path: str) -> dict[str, str]:
    """What Cloudflare Pages adds to its answer for `path`, by the build's
    `_headers`: every rule that matches, in file order, where `! Name` takes
    away what the rules above gave and a header given twice is joined by a
    comma. https://developers.cloudflare.com/pages/configuration/headers/"""
    given: dict[str, str] = {}
    matches = False
    for line in (SITE / "_headers").read_text(encoding="utf-8").splitlines():
        if not line.startswith(" "):
            matches = fnmatch.fnmatchcase(path, line)
        elif matches and line.startswith("  ! "):
            given.pop(line[4:], None)
        elif matches:
            name, value = line.strip().split(": ", 1)
            given[name] = f"{given[name]}, {value}" if name in given else value
    return given


class _Pages(http.server.SimpleHTTPRequestHandler):
    """The site as Cloudflare Pages answers it. The policy also asks for a
    report of each breach, which is how one in a Worker is heard of here."""

    breaches: list[str]

    def end_headers(self) -> None:
        path = urllib.parse.urlsplit(self.path).path.removeprefix(f"/{SITE.name}")
        for name, value in _headers(path).items():
            if name == "Content-Security-Policy":
                value += "; report-uri /breach"
            self.send_header(name, value)
        super().end_headers()

    def do_POST(self) -> None:
        report = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["csp-report"]
        self.breaches.append(f"{report['effective-directive']} {report['blocked-uri']} "
                             f"in {report['document-uri']}")
        self.send_response(204)
        self.end_headers()

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass


@contextlib.contextmanager
def _serving(handler):
    """A loopback port answered by `handler`: an origin of its own."""
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/"
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture(scope="module")
def served() -> str:
    """`build/site/` on a loopback port, as files with their headers, and from
    a folder -- `/site/` -- as a host that gives it one would (OH-240): a file
    the page asks for from the root is then a request outside the site, which
    `test_no_request_leaves_the_site` sees."""
    if not (SITE / "index.html").is_file():
        pytest.skip(f"no build at {SITE}: python tools/build_site.py")
    _Pages.breaches = []
    with _serving(functools.partial(_Pages, directory=str(SITE.parent))) as origin:
        yield f"{origin}{SITE.name}/"


@pytest.fixture(scope="module")
def browser():
    with sync_api.sync_playwright() as playwright:
        try:
            launched = playwright.chromium.launch()
        except sync_api.Error as exc:
            pytest.skip(f"Playwright has no Chromium here: {exc}")
        yield launched
        launched.close()


@pytest.fixture
def tab(browser, served):
    """A fresh page on the site, its runtime started, and every URL it asked
    for: `tab.asked`."""
    context = browser.new_context(viewport={"width": 1400, "height": 1000})
    asked: list[str] = []
    refused: list[str] = []
    context.on("request", lambda request: asked.append(request.url))
    context.on("response", lambda response: response.status >= 400
               and refused.append(f"{response.status} {response.url}"))
    page = context.new_page()
    page.goto(served)
    _until(page, "document.getElementById('inpage-status').textContent.startsWith('Ready')",
           timeout=BOOT_MS)
    page.asked = asked
    page.refused = refused
    yield page
    try:
        page.evaluate("fetch('http://last.invalid/').catch(() => null)")
        reported = _reported("last.invalid")
    finally:
        context.close()
    assert len(reported) == 1, reported


def _reported(*each: str) -> list[str]:
    """Every breach reported since this was last asked, once `each` is among
    them. The browser sends a report on its own time, so a test that expects
    none makes one last breach and waits for that."""
    until = time.monotonic() + 30
    while not all(any(one in breach for breach in _Pages.breaches) for one in each):
        assert time.monotonic() < until, (each, _Pages.breaches)
        time.sleep(0.1)
    reported = _Pages.breaches[:]
    del _Pages.breaches[:len(reported)]
    return reported


def _until(page, condition: str, arg: object = None, timeout: int = 30_000) -> None:
    """Wait for `condition`, a JavaScript expression or function, to hold.
    `page.wait_for_function` evaluates its own in the page with `eval`, which
    the site's policy refuses; `evaluate` is the debugger's and is not held."""
    until = time.monotonic() + timeout / 1000
    while not page.evaluate(condition, arg):
        assert time.monotonic() < until, f"not so after {timeout} ms: {condition}"
        page.wait_for_timeout(100)


def _load_board(tab, board: str, image: pathlib.Path, base: str) -> None:
    tab.select_option("#board-pick", board)
    if not tab.is_visible("#board-base"):
        tab.click(".compiled > summary")
    tab.set_input_files("#board-file", str(image))
    tab.fill("#board-base", base)
    tab.click("#board-load")
    _until(tab, "!document.getElementById('board-go').disabled")


def test_the_first_sample_sums_one_to_ten_in_the_page(tab):
    tab.select_option("#sample", index=0)
    tab.click("#load")
    _until(tab, "document.getElementById('counter').textContent === '0 steps'")
    tab.click("#run")
    _until(tab, "document.getElementById('status').textContent.includes('halt')",
           timeout=60_000)
    ax = tab.evaluate("""() => [...document.querySelectorAll('#registers .reg')]
        .find((cell) => cell.querySelector('.name').textContent.toLowerCase() === 'ax')
        .querySelector('.value').textContent""")
    assert ax.lower().endswith("0037")


def test_an_uploaded_rp2040_image_prints_on_the_console(tab):
    _load_board(tab, "XIAO-RP2040-DIP",
                TESTS / "cortexm0" / "uart" / "hello.bin", "0x10000100")
    tab.click("#board-go")
    _until(tab, "document.getElementById('board-console').textContent.includes('hello, world')",
           timeout=60_000)


def test_an_uploaded_uno_image_blinks_pin_13(tab):
    """Read through the page's own fetch, so through the transport: PB5 is
    seen both high and low while the page's Run clock drives the board. A
    read before the sketch's pinMode sees it `input`, which is not a blink
    and does not end the wait.

    A read lands between two of the clock's ticks of `TICK_STEPS` (200,000)
    instructions, so PB5 is seen only at those boundaries; replayed through
    `webui/inpage.py` natively, it is high from the first and low from the
    sixth. The wait is long because six ticks took more than a minute on a
    machine busy with other builds, and a slow CI runner is the same case."""
    _load_board(tab, "Arduino Uno", TESTS / "avr" / "blink" / "blink.bin", "0x0")
    tab.click("#board-go")
    seen = tab.evaluate("""async () => {
        const seen = new Set();
        const until = performance.now() + 180000;
        while (!(seen.has('high') && seen.has('low')) && performance.now() < until) {
          const pins = await (await fetch('/api/board/pins')).json();
          seen.add(pins.pads.find((pad) => pad.chip_pin === 'PB5').state);
          await new Promise((settle) => setTimeout(settle, 100));
        }
        return [...seen].sort();
      }""")
    assert {"high", "low"} <= set(seen), seen


def test_a_board_this_copy_cannot_build_has_build_off_and_says_to_use_the_local_server(tab):
    tab.select_option("#board-pick", NOT_BUILT_HERE)
    tab.dispatch_event("#board-pick", "change")
    _until(tab, "document.getElementById('sketch-report').textContent.includes('local server')",
           timeout=BOOT_MS)
    assert tab.is_disabled("#sketch-build")


def test_board_in_the_address_opens_the_built_site_on_it_with_the_hand_off(tab, served):
    """haas-lab's link here (OH-377). test_handoff.py holds what the button
    sends; this holds that the built site carries the script."""
    assert tab.input_value("#board-pick") != ON_A_BENCH
    tab.goto(served + "?" + urllib.parse.urlencode({"board": ON_A_BENCH}))
    _until(tab, "document.getElementById('board-pins-note').textContent.endsWith("
           f"' · {ON_A_BENCH}')", timeout=BOOT_MS)
    assert tab.input_value("#board-pick") == ON_A_BENCH
    assert tab.is_visible("#handoff-open")


def test_no_request_leaves_the_site(tab, served):
    tab.select_option("#sample", index=0)
    tab.click("#load")
    _until(tab, "document.getElementById('counter').textContent === '0 steps'")
    assert tab.asked
    assert [url for url in tab.asked if not url.startswith(served)] == []


#: What script that had taken over the runtime's Worker would try. Each is
#: started from a timer, so that it runs as the Worker's own and not as the
#: debugger's, which `eval` is allowed.
TAKEN_OVER = """(elsewhere) => {
    const blob = URL.createObjectURL(new Blob([''], { type: 'text/javascript' }));
    const tries = {
      own: () => fetch(self.location.href),
      fetch: () => fetch(elsewhere, { mode: 'no-cors' }),
      import: () => import(elsewhere),
      blob: () => import(blob),
      eval: () => (0, eval)('1'),
    };
    const outcome = async (name) => {
      await new Promise((later) => setTimeout(later));
      try { await tries[name](); return [name, 'allowed']; } catch { return [name, 'refused']; }
    };
    return Promise.all(Object.keys(tries).map(outcome)).then(Object.fromEntries);
  }"""


def test_script_in_the_runtimes_worker_reaches_no_other_origin(tab):
    """A memory error in a core, reached from an uploaded image, may become
    script there (OH-246). The other origin says whether it was asked."""
    asked: list[str] = []

    class Elsewhere(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            asked.append(self.path)
            self.send_response(200)
            self.send_header("Content-Type", "text/javascript")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()

        def log_message(self, format: str, *args: object) -> None:
            pass

    [worker] = [each for each in tab.workers if each.url.endswith("/inpage/worker.js")]
    with _serving(Elsewhere) as elsewhere:
        tried = worker.evaluate(TAKEN_OVER, elsewhere)
    assert tried.pop("own") == "allowed"
    assert tried == dict.fromkeys(("fetch", "import", "blob", "eval"), "refused")
    assert asked == []
    reported = _reported("connect-src http", "script-src-elem http",
                         "script-src-elem blob", "script-src eval")
    assert len(reported) == 4, reported


def test_a_sketch_builds_in_the_tab_for_each_kind_of_core(tab):
    """Under the site's policy, which each compiler's own script has to be
    let through. `test_compiler_page.py` holds what the builds do."""
    for board in ("Arduino Uno", "XIAO-SAMD21-DIP", "XIAO-ESP32-C3-DIP"):
        tab.select_option("#board-pick", board)
        tab.dispatch_event("#board-pick", "change")
        tab.fill("#sketch-source", "void setup() { pinMode(0, OUTPUT); }\nvoid loop() {}\n")
        tab.click("#sketch-build")
        _until(tab, "/bytes on|failed/.test("
               "document.getElementById('sketch-report').textContent)", timeout=300_000)
        said = tab.text_content("#sketch-report")
        assert "bytes on" in said and board in said, said


def test_every_file_the_page_asks_the_site_for_is_there(tab):
    """models/index.json included, which OH-241 writes even when no model
    ships: the page's request for it was a 404 until then."""
    tab.select_option("#sample", index=0)
    tab.click("#load")
    _until(tab, "document.getElementById('counter').textContent === '0 steps'")
    assert any(url.endswith("/models/index.json") for url in tab.asked)
    assert tab.refused == []


def test_the_notice_names_the_release_pyproject_toml_states(tab):
    stated = tomllib.loads((REPO / "pyproject.toml").read_text(
        encoding="utf-8"))["project"]["version"]
    assert (f"This is OpenHardware {stated}, built from "
            in tab.text_content("#inpage-release"))


def test_the_notice_links_the_licences_the_site_is_under(tab):
    tab.click(".inpage summary")
    with tab.expect_navigation():
        tab.click(".inpage a[href='NOTICE.txt']")
    assert "Mozilla Public License" in tab.text_content("body")


def test_the_compilers_notice_gives_the_address_and_sha256_of_the_source_built_with_it(tab):
    """The archive is the one this build left for the release (OH-376)."""
    tab.click(".inpage summary")
    with tab.expect_navigation():
        tab.click(".inpage a[href='compiler/NOTICE.txt']")
    [archive] = build_site.RELEASE_DIR.iterdir()
    with archive.open("rb") as handle:
        digest = hashlib.file_digest(handle, "sha256").hexdigest()
    said = tab.text_content("body")
    assert f"{build_site.RELEASES}/download/v{build_site.version()}/{archive.name}\n" in said
    assert f"sha256 {digest}\n" in said


def test_the_built_site_is_one_cloudflare_pages_takes(served):
    """A page for a missing path, no compiler source, and no file over its
    25 MiB limit (OH-376)."""
    assert (SITE / "404.html").is_file()
    assert not (SITE / "compiler" / "source").exists()
    build_site.refuse_large_files(SITE)


def _models() -> None:
    """A skip where the build carries no models: `python tools/site_models.py`
    builds them, and CI turns a skip into a failure. A check that reads only
    the models' files belongs in `test_site_build.py`, which runs on every
    push (OH-505)."""
    index = json.loads((SITE / "models" / "index.json").read_text(encoding="utf-8"))
    if not index["boards"] and not index["parts"]["libraries"]:
        pytest.skip("this build carries no models: python tools/site_models.py")


def test_a_board_draws_its_model_and_the_bench_takes_a_part(tab, served):
    """By the page's own controls, and read back from the scene it drew."""
    _models()
    _load_board(tab, "Arduino Uno", TESTS / "avr" / "blink" / "blink.bin", "0x0")
    _until(tab, """async (url) => {
        const scene = await import(url);
        return Boolean(scene.describe()?.model);
      }""", arg=f"{served}board3d.js", timeout=60_000)
    tab.click("#bench-menu > summary")
    tab.click("#bench-tree details details > summary >> nth=0")
    tab.click(".bench-part >> nth=0")
    _until(tab, """async (url) => {
        const scene = await import(url);
        return scene.describe().parts.length === 1;
      }""", arg=f"{served}board3d.js", timeout=60_000)
    assert tab.refused == []


#: Whether the scene goes a second and a half without being drawn, within a
#: minute: a first draw is slow where WebGL is software.
STILL = """async (url) => {
    const scene = await import(url);
    const until = performance.now() + 60000;
    while (performance.now() < until) {
      const from = scene.describe().draws;
      await new Promise((done) => setTimeout(done, 1500));
      if (from > 0 && scene.describe().draws === from) return true;
    }
    return false;
  }"""


def test_a_still_board_is_not_redrawn_and_a_changed_one_is(tab, served):
    """A board drawn every frame took three quarters of the emulator's speed
    where WebGL is software (OH-245); one never redrawn shows a stale board."""
    _models()
    _load_board(tab, "Arduino Uno", TESTS / "avr" / "blink" / "blink.bin", "0x0")
    url = f"{served}board3d.js"
    _until(tab, "async (url) => Boolean((await import(url)).describe()?.model)",
           arg=url, timeout=60_000)
    assert tab.evaluate(STILL, url)

    drawn = """async ([url, act]) => {
        const scene = await import(url);
        const frame = () => new Promise(requestAnimationFrame);
        const from = scene.describe().draws;
        if (act === 'pin') scene.setLevels({ 13: 'high' });
        if (act === 'theme') document.documentElement.style.setProperty('--ground', '#123456');
        if (act === 'theme') scene.refreshTheme();
        if (act === 'size') window.dispatchEvent(new Event('resize'));
        await frame(); await frame(); await frame();
        return scene.describe().draws - from;
      }"""
    for act in ("pin", "theme", "size"):
        assert tab.evaluate(drawn, [url, act]) > 0, act
    # A click on Load that Playwright had to retry leaves the page scrolled with
    # the board below the window, where the drag would land on nothing.
    canvas = tab.locator("canvas").first
    canvas.scroll_into_view_if_needed()
    box = canvas.bounding_box()
    before = tab.evaluate("async (url) => (await import(url)).describe().draws", url)
    tab.mouse.move(box["x"] + 20, box["y"] + 20)
    tab.mouse.down()
    tab.mouse.move(box["x"] + 90, box["y"] + 40, steps=5)
    tab.mouse.up()
    _until(tab, "async ([url, n]) => (await import(url)).describe().draws > n",
           arg=[url, before], timeout=10_000)
