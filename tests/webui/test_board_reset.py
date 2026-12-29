# OpenHardware - a loaded board goes back to reset with its program in place.
#
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
"""The board's RESET button, from the core to the page (OH-455).

A load makes a new core, so a sketch could not be watched across a reset: what
an AVR keeps in its EEPROM went with the old core. `BoardSession.reset` keeps
the core and says, in its machine's `RESET_KEEPS`, what else it keeps.
"""

from __future__ import annotations

import base64
import http.client
import json
import pathlib
import struct
import threading
import urllib.error
import urllib.parse
import urllib.request

import pytest

from tests.riscv32 import encode
from webui import api, emulator_server, targets, timing
from webui import compile as sketches
from webui.boards import catalogue, esp32c3

REPO = pathlib.Path(__file__).resolve().parents[2]
UNO = "Arduino Uno"
RP2040 = "XIAO-RP2040-DIP"
C3 = "XIAO-ESP32-C3-DIP"

#: Prints "hello, world" on UART0 (tests/cortexm0/uart/).
HELLO = REPO / "tests" / "cortexm0" / "uart" / "hello.bin"
HELLO_BASE = 0x10000100

#: One committed image for a board of each core: board, image, base.
IMAGES = (
    (UNO, REPO / "tests" / "avr" / "blink" / "blink.bin", 0),
    (RP2040, HELLO, HELLO_BASE),
    ("XIAO-SAMD21-DIP",
     REPO / "tests" / "cortexm0" / "samd21" / "blink.bin", 0),
    (C3, REPO / "tests" / "riscv32" / "c3blink" / "blink.bin", esp32c3.IROM),
)

#: `n` is 7 only if the start-up code copied .data out of program memory again.
COUNTS = """int n = 7;
void setup() {
  Serial.begin(115200);
  Serial.print("n=");
  Serial.println(n);
  n = 8;
}
void loop() {}
"""


def needs(core: str) -> None:
    target = targets.find(core)
    if target is None or not target.selectable:
        pytest.skip(f"{core} is not built; run python tools/build_core.py")


def core_of(board: str) -> str:
    return next(b.core for b in catalogue.catalogue() if b.name == board)


def load(board: str, image: pathlib.Path, base: int) -> api.BoardSession:
    needs(core_of(board))
    return api.load_firmware(board, image.read_bytes(), base=base)


def compiled(sketch: str) -> bytes:
    """An Uno's image, or a skip where there is no core or no compiler."""
    needs("avr")
    try:
        built = sketches.build(UNO, sketch)
    except sketches.ToolchainMissing as missing:
        pytest.skip(str(missing))
    assert built.ok, built.diagnostics
    return built.image


def printed(session: api.BoardSession) -> str:
    return session.state()["uart"]["text"]


def run_until_printed(session: api.BoardSession, text: str) -> None:
    for _ in range(50):
        if text in printed(session):
            return
        session.run(20_000)
    raise AssertionError(f"never printed {text!r}: {printed(session)!r}")


def prints_again(session: api.BoardSession, text: str) -> None:
    run_until_printed(session, text)
    session.reset()
    assert printed(session) == ""
    run_until_printed(session, text)


def test_a_reset_uno_runs_its_sketch_from_the_start_again():
    with api.load_firmware(UNO, compiled(COUNTS), base=0) as session:
        prints_again(session, "n=7\r\n")


def test_a_reset_rp2040_prints_its_first_line_again():
    with load(RP2040, HELLO, HELLO_BASE) as session:
        prints_again(session, "hello, world")


def test_a_reset_esp32c3_prints_its_first_line_again():
    """Encoded here: `A` to UART0's FIFO, then a branch to itself."""
    needs("riscv32")
    words = (encode.lui("t0", esp32c3.UART0 >> 12),
             encode.addi("t1", "x0", ord("A")),
             encode.sw("t1", "t0", esp32c3.UART_FIFO),
             encode.jal("x0", 0))
    image = b"".join(word.to_bytes(4, "little") for word in words)
    with api.load_firmware(C3, image, base=esp32c3.IROM) as session:
        prints_again(session, "A")


def test_a_reset_board_is_as_a_fresh_load_left_it():
    """Held on a committed image for each core, to everything the page reads.
    An AVR's window is its registers and I/O space, so a register the board
    writes at load and a reset forgot would show."""
    for board, image, base in IMAGES:
        window = {"memory_at": 0, "memory_length": 0x100} if board == UNO else {}
        with load(board, image, base) as session:
            fresh = session.state(**window)
            # The page does not read the core's own count; riscv32 exposes none.
            executed = getattr(session.cpu, "executed", lambda: 0)
            session.run(30_000)
            assert session.state(**window) != fresh, board
            session.reset()
            assert session.state(**window) == fresh, board
            assert (session.status, session.detail) == ("running", ""), board
            assert (session.retired, executed()) == (0, 0), board


def test_a_reset_enters_through_the_vector_table_the_load_was_given():
    """With a second table, which a load finds only when it is told of it."""
    needs("cortexm0")
    offset = 0x400
    stack, entry = struct.unpack_from("<II", HELLO.read_bytes())
    image = (HELLO.read_bytes().ljust(offset, b"\0")
             + struct.pack("<II", stack, entry + 2))
    with api.load_firmware(RP2040, image, base=HELLO_BASE) as plain:
        found = plain.placement.entry
    with api.load_firmware(RP2040, image, base=HELLO_BASE,
                           vector_table=HELLO_BASE + offset) as session:
        given = session.placement.entry
        assert given == found + 2
        session.run(1_000)
        session.reset()
        assert session.placement.entry == given


def test_a_recorded_reset_says_how_long_the_core_took():
    with load(*IMAGES[0]) as session, timing.recording():
        session.reset()
        assert "reset the core" in timing.reply_header()


def test_what_the_bench_drives_still_drives_after_a_reset():
    """And the replay record starts again from it: the reset is instruction 0."""
    d1 = 1 << esp32c3.HEADER["D1"]
    with load(*IMAGES[3]) as session:
        session.run(100)
        session.drive({"D1": "high"})
        session.run(100)
        session.reset()
        assert session.cpu.read_word(esp32c3.GPIO + esp32c3.GPIO_IN) & d1
        assert session.inputs == [(0, {"D1": "high"}, {}, {})]


def test_every_runnable_board_says_what_its_reset_keeps():
    seen = set()
    for board in catalogue.catalogue():
        if board.runnable:
            keeps = api.runtime_for(board.name).machine.RESET_KEEPS
            assert keeps.strip(), board.name
            seen.add(board.core)
    if not seen:
        pytest.skip("no board core is built; run python tools/build_core.py")


def test_a_core_that_does_not_say_is_refused_by_name(monkeypatch):
    with load(*IMAGES[0]) as session:
        session.run(100)
        monkeypatch.delattr(session.runtime.machine, "RESET_KEEPS")
        assert session.as_json()["reset_keeps"] is None
        with pytest.raises(api.BoardRunError) as caught:
            session.reset()
        assert caught.value.reason == "cannot-reset"
        assert UNO in str(caught.value) and "core/avr" in str(caught.value)
        assert session.retired == 100, "a refused reset moved the board"


def test_a_stopped_board_resets_and_a_faulted_one_is_refused():
    with load(*IMAGES[0]) as session:
        session.status, session.detail = "stopped", "an opcode"
        with pytest.raises(session.runtime.abi.AbiError, match="it is reset or"):
            session.step()
        session.reset()
        session.step()
        assert (session.status, session.retired) == ("running", 1)

        session.status, session.detail = "faulted", "access violation"
        with pytest.raises(api.BoardRunError) as caught:
            session.reset()
        assert caught.value.reason == "cannot-reset"
        assert "access violation" in str(caught.value)


def test_a_reset_that_faults_on_the_host_says_so(monkeypatch):
    """With the core already blanked, so there is no board left to read."""
    with load(*IMAGES[1]) as session:
        def broken(cpu, install):
            cpu.reset()
            raise OSError("exception: access violation")
        monkeypatch.setattr(session.runtime.machine, "reset", broken)
        with pytest.raises(api.BoardRunError, match="access violation") as caught:
            session.reset()
        assert caught.value.reason == "cannot-reset"
        assert session.status == "faulted"


# --- the route ---------------------------------------------------------------


@pytest.fixture
def served():
    server = emulator_server.build_server("127.0.0.1", 0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)


def ask(url: str, body: dict | None = None) -> tuple[int, dict]:
    """GET without a body and POST with one: the status and the answer."""
    request = urllib.request.Request(
        url, data=None if body is None else json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as refusal:
        return refusal.code, json.loads(refusal.read())


def test_the_route_answers_the_reset_boards_state(served):
    needs("cortexm0")
    status, loaded = ask(served + "/api/board/load", {
        "board": RP2040, "base": hex(HELLO_BASE),
        "image": base64.b64encode(HELLO.read_bytes()).decode()})
    assert status == 200, loaded
    assert "Flash holds the image again" in loaded["reset_keeps"]
    fresh = ask(served + "/api/board/state")
    ask(served + "/api/board/run", {"steps": 20_000})
    assert ask(served + "/api/board/state") != fresh
    assert ask(served + "/api/board/reset", {}) == fresh
    assert ask(served + "/api/board/state") == fresh


def test_the_route_refuses_a_get_and_an_empty_bench(served):
    status, answer = ask(served + "/api/board/reset", {})
    assert status == 400 and "no board is loaded" in answer["error"], answer
    assert ask(served + "/api/board/reset")[0] == http.client.METHOD_NOT_ALLOWED


# --- the page ----------------------------------------------------------------


@pytest.fixture
def tab(served):
    sync_api = pytest.importorskip(
        "playwright.sync_api", reason="Playwright drives the browser here")
    with sync_api.sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch()
        except sync_api.Error as error:
            pytest.skip(f"Playwright has no Chromium here: {error}")
        page = browser.new_page()
        page.goto(served)
        page.wait_for_function(
            "document.querySelectorAll('#board-pick option').length > 1")
        yield page
        browser.close()


def load_on_the_page(tab, board: str, image: pathlib.Path, base: int) -> None:
    # The file and its address are folded away until somebody opens them.
    tab.locator("details:has(#board-base)").evaluate("box => { box.open = true; }")
    tab.select_option("#board-pick", board)
    tab.set_input_files("#board-file", str(image))
    tab.fill("#board-base", hex(base))
    # Blank, so that the name below is this load's drawing and not the last's.
    tab.evaluate("document.getElementById('machine').textContent = ''")
    tab.click("#board-load")
    # A load says where it entered and then draws the board's state.
    tab.wait_for_function(
        "document.getElementById('board-report').textContent.includes('Entered at')")
    tab.wait_for_function(
        "name => document.getElementById('machine').textContent === name", arg=board)


def test_the_pages_reset_starts_the_loaded_program_again(tab):
    needs("cortexm0")
    load_on_the_page(tab, RP2040, HELLO, HELLO_BASE)
    assert tab.is_enabled("#reset")
    assert tab.is_disabled("#step"), "the 8086's own controls stay down"

    said = "document.getElementById('board-console').textContent.includes('hello, world')"
    tab.click("#board-go")
    tab.wait_for_function(said)
    asked = []
    tab.on("request", lambda request: asked.append(
        (request.method, urllib.parse.urlsplit(request.url).path)))
    tab.click("#reset")
    tab.wait_for_function(
        "document.getElementById('board-report').textContent.includes('reset.')")
    assert ("POST", "/api/board/reset") in asked
    assert ("POST", "/api/reset") not in asked, "that is the 8086's"
    assert not tab.evaluate(said)
    assert "Flash holds the image again" in tab.inner_text("#board-report")
    tab.click("#board-go")
    tab.wait_for_function(said)


def test_reset_is_down_while_no_board_can_answer_it(tab):
    """After a load the server refuses, from a file or from a build found on
    the machine, and on a core that states no `RESET_KEEPS`."""
    needs("cortexm0")

    def refused(route) -> None:
        route.fulfill(status=409, json={"error": "refused by the test"})

    def says_nothing(route) -> None:
        answer = route.fetch()
        route.fulfill(response=answer, json={**answer.json(), "reset_keeps": None})

    def wait_for_the_refusal() -> None:
        tab.wait_for_function("document.getElementById('board-error')"
                              ".textContent.includes('refused by the test')")

    load_on_the_page(tab, RP2040, HELLO, HELLO_BASE)
    assert tab.is_enabled("#reset")
    tab.route("**/api/board/load", refused)
    tab.click("#board-load")
    wait_for_the_refusal()
    assert tab.is_disabled("#reset")
    tab.unroute("**/api/board/load")

    load_on_the_page(tab, RP2040, HELLO, HELLO_BASE)
    assert tab.is_enabled("#reset")
    tab.route("**/api/board/load-artefact", refused)
    # Clicked by script: the row is hidden unless the server looks for builds.
    tab.evaluate("document.getElementById('artefact-load').click()")
    wait_for_the_refusal()
    assert tab.is_disabled("#reset")

    tab.route("**/api/board/load", says_nothing)
    load_on_the_page(tab, RP2040, HELLO, HELLO_BASE)
    assert tab.is_disabled("#reset")


def test_a_load_that_overtakes_a_reset_keeps_the_page(tab):
    """The reset's reply, held here until the load is done, is dropped."""
    needs("cortexm0")
    load_on_the_page(tab, RP2040, HELLO, HELLO_BASE)
    held = []
    tab.route("**/api/board/reset*", lambda route: held.append(route))
    with tab.expect_request("**/api/board/reset*"):
        tab.click("#reset")
    tab.evaluate("document.getElementById('board-report').textContent = ''")
    load_on_the_page(tab, RP2040, HELLO, HELLO_BASE)
    with tab.expect_response("**/api/board/reset*") as answered:
        held[0].continue_()
    answered.value.finished()
    tab.wait_for_timeout(200)  # nothing is meant to happen, so none to wait on
    assert "Entered at" in tab.inner_text("#board-report")
    assert tab.inner_text("#board-error") == ""


def test_reset_goes_with_run_when_another_board_is_picked(tab):
    """Off while the picker names another board than the one loaded (OH-620),
    and a reset in flight by then leaves the line that says so."""
    needs("cortexm0")
    load_on_the_page(tab, RP2040, HELLO, HELLO_BASE)
    tab.select_option("#board-pick", UNO)
    assert tab.is_disabled("#board-go") and tab.is_disabled("#reset")
    tab.select_option("#board-pick", RP2040)
    assert tab.is_enabled("#board-go") and tab.is_enabled("#reset")

    held = []
    tab.route("**/api/board/reset*", lambda route: held.append(route))
    with tab.expect_request("**/api/board/reset*"):
        tab.click("#reset")
    tab.select_option("#board-pick", UNO)
    # Blank, so that the name coming back is the reset's drawing; and an old
    # reason, which a board just reset no longer has.
    tab.evaluate("""() => {
        document.getElementById('machine').textContent = '';
        document.getElementById('board-error').textContent = 'an old reason';
    }""")
    held[0].continue_()
    tab.wait_for_function(
        "name => document.getElementById('machine').textContent === name", arg=RP2040)
    tab.wait_for_function(
        "document.getElementById('board-error').textContent === ''")
    assert "is for another board" in tab.inner_text("#board-report")
    assert tab.is_disabled("#reset")


def test_the_8086_keeps_its_own_reset_and_its_panes(tab):
    """A board's Run going off is not the 8086's business, nor is the reply to
    a board's reset that arrives once a sample has taken the panes."""
    needs("cortexm0")
    needs("i8086")
    load_on_the_page(tab, RP2040, HELLO, HELLO_BASE)
    held = []
    tab.route("**/api/board/reset*", lambda route: held.append(route))
    with tab.expect_request("**/api/board/reset*"):
        tab.click("#reset")
    tab.click("#load")
    tab.wait_for_function(
        "document.getElementById('machine').textContent === 'i8086'")
    # The console and the report are the board's alone, so they still follow it.
    tab.evaluate("document.getElementById('board-console').textContent = 'old'")
    held[0].continue_()
    tab.wait_for_function("document.getElementById('board-report')"
                          ".textContent.includes(' reset. ')")
    assert "old" not in tab.inner_text("#board-console")
    assert tab.inner_text("#machine") == "i8086"

    tab.select_option("#board-pick", UNO)
    assert tab.is_disabled("#board-go") and tab.is_enabled("#reset")


def test_reset_is_up_after_a_load_whose_drawing_failed(tab):
    """As Run is: the board is loaded, whatever became of its picture."""
    needs("cortexm0")
    load_on_the_page(tab, RP2040, HELLO, HELLO_BASE)
    tab.route("**/api/board/state*", lambda route: route.fulfill(
        status=500, json={"error": "refused by the test"}))
    tab.click("#board-load")
    tab.wait_for_function("document.getElementById('board-error')"
                          ".textContent.includes('refused by the test')")
    assert tab.is_enabled("#board-go") and tab.is_enabled("#reset")


# --- what an Uno keeps -------------------------------------------------------

#: Counts its own starts in an EEPROM cell, which an erased part reads as 255.
COUNTS_STARTS = """#include <EEPROM.h>
void setup() {
  Serial.begin(115200);
  byte starts = EEPROM.read(0) + 1;
  EEPROM.write(0, starts);
  while (!eeprom_is_ready()) {}
  Serial.print("start ");
  Serial.println(starts);
}
void loop() {}
"""


def test_an_unos_eeprom_counts_each_reset_on_the_page(tab, tmp_path):
    image = tmp_path / "starts.bin"
    image.write_bytes(compiled(COUNTS_STARTS))

    def run_and_read(start: int) -> None:
        tab.click("#board-go")
        tab.wait_for_function(
            "(want) => document.getElementById('board-console').textContent"
            ".trim() === want", arg=f"start {start}")

    for _ in range(2):  # a load is a new part, with its cells erased
        load_on_the_page(tab, UNO, image, 0)
        run_and_read(0)
        for start in (1, 2, 3):
            tab.click("#reset")
            tab.wait_for_function(
                "document.getElementById('board-console').textContent === ''")
            run_and_read(start)
