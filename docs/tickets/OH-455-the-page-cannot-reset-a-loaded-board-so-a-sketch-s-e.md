---
id: OH-455
title: The page cannot reset a loaded board, so a sketch's EEPROM is never seen to
  survive one
status: in-progress
priority: P2
owner: worker/oh-455
created: '2026-12-24'
touches:
- tests/webui/test_board_reset.py
- webui/api.py
- webui/emulator_server.py
- core/riscv32/machine.py
- core/avr/machine.py
- core/cortexm0/machine.py
- tests/webui/test_inpage.py
- webui/static/emulator.js
---

Found in OH-441. The page has no way to reset a board that is loaded. webui/static/emulator.js disables the Reset button whenever a board has the panes, and /api/reset resets the 8086 session only, so the one way to start a sketch again is to load it again. On the simulated Uno the two are not the same: OH-441 decides that a reset keeps the EEPROM and a load starts it erased at 0xFF, because a load builds a new machine. So a sketch that counts its own restarts in EEPROM can never be seen to count from the page. The core already does its half: core/avr's reset() keeps the cells, and a test in tests/avr/test_eeprom.py holds that. Needs: a reset of the loaded board in webui/api.py that puts the core at its reset state with the program still in place, a route for it, and the button enabled for a board that can do it. Say for each core what its reset keeps, and refuse by name on one that cannot. Done when a sketch that adds one to an EEPROM cell in setup() prints a higher number after each Reset on the page, and starts over after a load. Files it needs: webui/api.py, webui/emulator_server.py and webui/static/emulator.js, which OH-161 holds, so this claims only its new test until OH-161 is done; and it waits for OH-441 to land.

## Milestones

- [x] A loaded board resets with its program still in place: a test in tests/webui/test_board_reset.py loads a sketch, runs it, resets it, and it prints its first line again without a load; it fails without the change.
- [x] Each core says what its reset keeps, and a board whose core cannot reset is refused by name: a test in tests/webui/test_board_reset.py checks every board's answer.
- [x] POST /api/board/reset answers the reset board's state, and refuses by name with no board loaded: a test over the real server passes.
- [x] The page's Reset button is enabled for a loaded board that can reset, and calls that route: a browser test passes, and fails on the page as it was.
- [x] With OH-441's EEPROM under it, a compiled sketch that adds one to an EEPROM cell in setup() prints a higher number after each Reset, and starts over after a load.
- [ ] The whole suite and every checker pass with the change, compared with the same run on origin/master.

**Note 2026-12-24:** Skipped by the OH-455 batch run; nothing was changed. The files it needs, webui/api.py, webui/emulator_server.py and webui/static/emulator.js, are claimed by OH-161 (in-progress). It also waits for OH-441: its EEPROM is not on origin/master, so the sketch this ticket is done by cannot run yet. Take it once both are done.

## Where it stands, 2026-12-30

**The change is written, reviewed and tested on master at 24fb8163, and none of it is on master.** OH-161 holds three of its eight files, so it is the patch below. The ticks above are checks that passed in a copy with the patch applied. The last milestone was ticked on 2026-12-24 and is not ticked now: with the patch in, the claim check and one test fail on the claims below.

- **OH-161 (in-progress, no owner) claims webui/api.py, webui/emulator_server.py and core/riscv32/machine.py.** This is the only thing to wait for, or for the owner to have OH-161 lend them. No worktree, branch or running session for OH-161 was found on this machine on 2026-12-30.
- webui/static/emulator.js is claimed by OH-660, and OH-620 comes after it. Neither waits for this ticket nor is waited for: once OH-161's files are free, take emulator.js when nobody holds it.
- **OH-696 claims tests/webui/test_board_reset.py, which is this ticket's.** The file does not exist on master yet, so the claims do not collide today; they do as soon as the patch adds it, and the claim check then fails. OH-696 has to give the file up first, in a commit of its own, and take it again after this lands.
- core/avr/machine.py, core/cortexm0/machine.py and tests/webui/test_inpage.py are free. They do nothing without webui/api.py, so they were not landed alone.

### What it does

- `BoardSession.reset` puts the core at its reset vector and writes the same image again. What the bench last drove onto the pins is driven again, since the wires stay put when RESET is pressed.
- Each board core's machine.py says in `RESET_KEEPS` what its reset keeps, and has the `reset` that does it. The AVR keeps the EEPROM. All three write the image back and clear the registers and SRAM. Real silicon does not clear SRAM on a reset, and the comment beside each text says so.
- A core that states no `RESET_KEEPS` is refused as `cannot-reset`, by name, and the page leaves Reset disabled for it. A board that faulted on the host is refused too, as is one that faults during the reset: only a load makes a new core.
- `POST /api/board/reset` answers the board's state, and the load's answer carries `reset_keeps`. The Reset button calls it while a board has the panes, prints what was kept, and leaves the board stopped for Run, as a load does.
- The core's part of it is timed as "reset the core" (`rules/latency-spans.md`).

### What changed since 2026-12-24

- The reset is inside a `timing.span`, which OH-680 asks of a new stage.
- The browser tests open the folded file box that OH-590 made and wait for the board to be drawn, since the report comes before the drawing. Without that they waited until they timed out.
- OH-511 made a load report before it draws in every case, so the tests blank the machine's name before a load and wait for it to be written again.

### What was run on 24fb8163

- tests/webui/test_board_reset.py: 17 passed, none skipped. The compiled sketch that adds one to an EEPROM cell in setup() prints a higher number after each press of Reset on the page in Chromium, and starts over after a load. On master's source at 82e88d70 the 12 tests of the time that need no browser all failed.
- The full suite, in four parts, none of them failing but for `test_this_repositorys_tickets_parse_and_do_not_collide`, which is the OH-696 claim above. Part one also failed one of this ticket's own page tests, on the load that now draws last; that was the test's fault, it was corrected, and the file and its page tests then passed each time they were run again. 837 tests skip; the same number skipped on 82e88d70 with the change. The skips looked at want PICSimLab or a vendor's files.
- The checkers: licences, deltas, banned symbols and board claims pass; layering, board contract and part schemas skip for want of a PICSimLab checkout. The claim check fails with the change in, on OH-161's three files and OH-696's one.
- An architect review approved the change on 82e88d70. It compared a reset board with a fresh load on 30 board and image pairs, and an Uno using timers, ADC, pin interrupts, watchdog and sleep at 40 random points, and found no difference. It named three things no test held: the vector table a load was given, the button's disabled states, and the timing span. Each now has a test, and each of the five breakages tried fails its test. Only tests/webui/test_board_reset.py changed after the review, and a second look at that on 24fb8163, with OH-511 in, approved it too.
- That second look found one small thing, filed as OH-700: with a refused address in the watch box, Reset resets the board and the page goes on showing the run from before. Step on master does the same.

### To land it

1. Once OH-161 is done or has lent the three files, have OH-696 give up tests/webui/test_board_reset.py in its own commit. Then run `tickets.py owner` on each of the eight files, and `tickets.py set OH-455 --touch` with all eight.
2. Take the patch out of this file and `git apply --3way` it. The same change is on the local branch `oh-455-owner-r3`.
3. `python tools/build_core.py`, then the suites and `python tools/checkall.py`.

## The patch

```diff
diff --git a/core/avr/machine.py b/core/avr/machine.py
index 6c6aaee6..bb58801f 100644
--- a/core/avr/machine.py
+++ b/core/avr/machine.py
@@ -168,6 +168,24 @@ def blank(cpu: Cpu) -> None:
     cpu.reset()
 
 
+#: What a reset of a loaded board keeps and clears, in words for the page.
+#: SRAM is cleared, which the silicon's RESET does not do.
+RESET_KEEPS = (
+    "Program memory holds the image again and the registers and SRAM are "
+    "cleared. EEPROM is kept, where the board has one."
+)
+
+
+def reset(cpu: Cpu, install: typing.Callable[[Cpu], None]) -> None:
+    """Back to reset, before the image is written again.
+
+    `install` is not called: the ports and timers it described survive
+    `Cpu.reset`, and its `configure` is what a new chip gets, so calling it
+    would lose what an AVR keeps across a RESET.
+    """
+    cpu.reset()
+
+
 def refuses(cpu: Cpu, address: int, length: int) -> str | None:
     """Why `length` bytes of an image cannot land at byte `address` of
     **program** memory, or None.
diff --git a/core/cortexm0/machine.py b/core/cortexm0/machine.py
index 0143ef2a..079042a8 100644
--- a/core/cortexm0/machine.py
+++ b/core/cortexm0/machine.py
@@ -176,6 +176,25 @@ def blank(cpu: Cpu) -> None:
     cpu.clear_regions()
 
 
+#: What a reset of a loaded board keeps and clears, in words for the page.
+#: SRAM is cleared, which the silicon's reset does not do.
+RESET_KEEPS = (
+    "Flash holds the image again, and the registers, SRAM and peripherals "
+    "are cleared. Anything the program wrote to flash is lost."
+)
+
+
+def reset(cpu: Cpu, install: typing.Callable[[Cpu], None]) -> None:
+    """Back to reset, before the image is written again.
+
+    The board describes itself again because `Cpu.reset` forgets the regions
+    and the mapped registers along with their contents. Not `blank`, which
+    leaves the instruction count and the exclusive monitor as they were.
+    """
+    cpu.reset()
+    install(cpu)
+
+
 def refuses(cpu: Cpu, address: int, length: int) -> str | None:
     """Why `length` bytes of an image cannot land at `address`, or None.
 
diff --git a/core/riscv32/machine.py b/core/riscv32/machine.py
index a14d9b76..62565d4a 100644
--- a/core/riscv32/machine.py
+++ b/core/riscv32/machine.py
@@ -159,6 +159,24 @@ def blank(cpu: Cpu) -> None:
     cpu.reset()
 
 
+#: What a reset of a loaded board keeps and clears, in words for the page.
+#: SRAM is cleared, which the silicon's reset does not do.
+RESET_KEEPS = (
+    "Flash holds the image again, and the registers, SRAM and peripherals "
+    "are cleared. Anything the program wrote to flash is lost."
+)
+
+
+def reset(cpu: Cpu, install: typing.Callable[[Cpu], None]) -> None:
+    """Back to reset, before the image is written again.
+
+    The board describes itself again because `Cpu.reset` forgets the regions
+    and the mapped registers along with their contents.
+    """
+    cpu.reset()
+    install(cpu)
+
+
 def refuses(cpu: Cpu, address: int, length: int) -> str | None:
     """Why `length` bytes of an image cannot land at `address`, or None."""
     if cpu.in_range(address, length):
diff --git a/tests/webui/test_board_reset.py b/tests/webui/test_board_reset.py
new file mode 100644
index 00000000..b90be14f
--- /dev/null
+++ b/tests/webui/test_board_reset.py
@@ -0,0 +1,427 @@
+# OpenHardware - a loaded board goes back to reset with its program in place.
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+"""The board's RESET button, from the core to the page (OH-455).
+
+A load makes a new core, so a sketch could not be watched across a reset: what
+an AVR keeps in its EEPROM went with the old core. `BoardSession.reset` keeps
+the core and says, in its machine's `RESET_KEEPS`, what else it keeps.
+"""
+
+from __future__ import annotations
+
+import base64
+import http.client
+import json
+import pathlib
+import struct
+import threading
+import urllib.error
+import urllib.parse
+import urllib.request
+
+import pytest
+
+from tests.riscv32 import encode
+from webui import api, emulator_server, targets, timing
+from webui import compile as sketches
+from webui.boards import catalogue, esp32c3
+
+REPO = pathlib.Path(__file__).resolve().parents[2]
+UNO = "Arduino Uno"
+RP2040 = "XIAO-RP2040-DIP"
+C3 = "XIAO-ESP32-C3-DIP"
+
+#: Prints "hello, world" on UART0 (tests/cortexm0/uart/).
+HELLO = REPO / "tests" / "cortexm0" / "uart" / "hello.bin"
+HELLO_BASE = 0x10000100
+
+#: One committed image for a board of each core: board, image, base.
+IMAGES = (
+    (UNO, REPO / "tests" / "avr" / "blink" / "blink.bin", 0),
+    (RP2040, HELLO, HELLO_BASE),
+    ("XIAO-SAMD21-DIP",
+     REPO / "tests" / "cortexm0" / "samd21" / "blink.bin", 0),
+    (C3, REPO / "tests" / "riscv32" / "c3blink" / "blink.bin", esp32c3.IROM),
+)
+
+#: `n` is 7 only if the start-up code copied .data out of program memory again.
+COUNTS = """int n = 7;
+void setup() {
+  Serial.begin(115200);
+  Serial.print("n=");
+  Serial.println(n);
+  n = 8;
+}
+void loop() {}
+"""
+
+
+def needs(core: str) -> None:
+    target = targets.find(core)
+    if target is None or not target.selectable:
+        pytest.skip(f"{core} is not built; run python tools/build_core.py")
+
+
+def core_of(board: str) -> str:
+    return next(b.core for b in catalogue.catalogue() if b.name == board)
+
+
+def load(board: str, image: pathlib.Path, base: int) -> api.BoardSession:
+    needs(core_of(board))
+    return api.load_firmware(board, image.read_bytes(), base=base)
+
+
+def compiled(sketch: str) -> bytes:
+    """An Uno's image, or a skip where there is no core or no compiler."""
+    needs("avr")
+    try:
+        built = sketches.build(UNO, sketch)
+    except sketches.ToolchainMissing as missing:
+        pytest.skip(str(missing))
+    assert built.ok, built.diagnostics
+    return built.image
+
+
+def printed(session: api.BoardSession) -> str:
+    return session.state()["uart"]["text"]
+
+
+def run_until_printed(session: api.BoardSession, text: str) -> None:
+    for _ in range(50):
+        if text in printed(session):
+            return
+        session.run(20_000)
+    raise AssertionError(f"never printed {text!r}: {printed(session)!r}")
+
+
+def prints_again(session: api.BoardSession, text: str) -> None:
+    run_until_printed(session, text)
+    session.reset()
+    assert printed(session) == ""
+    run_until_printed(session, text)
+
+
+def test_a_reset_uno_runs_its_sketch_from_the_start_again():
+    with api.load_firmware(UNO, compiled(COUNTS), base=0) as session:
+        prints_again(session, "n=7\r\n")
+
+
+def test_a_reset_rp2040_prints_its_first_line_again():
+    with load(RP2040, HELLO, HELLO_BASE) as session:
+        prints_again(session, "hello, world")
+
+
+def test_a_reset_esp32c3_prints_its_first_line_again():
+    """Encoded here: `A` to UART0's FIFO, then a branch to itself."""
+    needs("riscv32")
+    words = (encode.lui("t0", esp32c3.UART0 >> 12),
+             encode.addi("t1", "x0", ord("A")),
+             encode.sw("t1", "t0", esp32c3.UART_FIFO),
+             encode.jal("x0", 0))
+    image = b"".join(word.to_bytes(4, "little") for word in words)
+    with api.load_firmware(C3, image, base=esp32c3.IROM) as session:
+        prints_again(session, "A")
+
+
+def test_a_reset_board_is_as_a_fresh_load_left_it():
+    """Held on a committed image for each core, to everything the page reads.
+    An AVR's window is its registers and I/O space, so a register the board
+    writes at load and a reset forgot would show."""
+    for board, image, base in IMAGES:
+        window = {"memory_at": 0, "memory_length": 0x100} if board == UNO else {}
+        with load(board, image, base) as session:
+            fresh = session.state(**window)
+            # The page does not read the core's own count; riscv32 exposes none.
+            executed = getattr(session.cpu, "executed", lambda: 0)
+            session.run(30_000)
+            assert session.state(**window) != fresh, board
+            session.reset()
+            assert session.state(**window) == fresh, board
+            assert (session.status, session.detail) == ("running", ""), board
+            assert (session.retired, executed()) == (0, 0), board
+
+
+def test_a_reset_enters_through_the_vector_table_the_load_was_given():
+    """With a second table, which a load finds only when it is told of it."""
+    needs("cortexm0")
+    offset = 0x400
+    stack, entry = struct.unpack_from("<II", HELLO.read_bytes())
+    image = (HELLO.read_bytes().ljust(offset, b"\0")
+             + struct.pack("<II", stack, entry + 2))
+    with api.load_firmware(RP2040, image, base=HELLO_BASE) as plain:
+        found = plain.placement.entry
+    with api.load_firmware(RP2040, image, base=HELLO_BASE,
+                           vector_table=HELLO_BASE + offset) as session:
+        given = session.placement.entry
+        assert given == found + 2
+        session.run(1_000)
+        session.reset()
+        assert session.placement.entry == given
+
+
+def test_a_recorded_reset_says_how_long_the_core_took():
+    with load(*IMAGES[0]) as session, timing.recording():
+        session.reset()
+        assert "reset the core" in timing.reply_header()
+
+
+def test_what_the_bench_drives_still_drives_after_a_reset():
+    """And the replay record starts again from it: the reset is instruction 0."""
+    d1 = 1 << esp32c3.HEADER["D1"]
+    with load(*IMAGES[3]) as session:
+        session.run(100)
+        session.drive({"D1": "high"})
+        session.run(100)
+        session.reset()
+        assert session.cpu.read_word(esp32c3.GPIO + esp32c3.GPIO_IN) & d1
+        assert session.inputs == [(0, {"D1": "high"}, {}, {})]
+
+
+def test_every_runnable_board_says_what_its_reset_keeps():
+    seen = set()
+    for board in catalogue.catalogue():
+        if board.runnable:
+            keeps = api.runtime_for(board.name).machine.RESET_KEEPS
+            assert keeps.strip(), board.name
+            seen.add(board.core)
+    if not seen:
+        pytest.skip("no board core is built; run python tools/build_core.py")
+
+
+def test_a_core_that_does_not_say_is_refused_by_name(monkeypatch):
+    with load(*IMAGES[0]) as session:
+        session.run(100)
+        monkeypatch.delattr(session.runtime.machine, "RESET_KEEPS")
+        assert session.as_json()["reset_keeps"] is None
+        with pytest.raises(api.BoardRunError) as caught:
+            session.reset()
+        assert caught.value.reason == "cannot-reset"
+        assert UNO in str(caught.value) and "core/avr" in str(caught.value)
+        assert session.retired == 100, "a refused reset moved the board"
+
+
+def test_a_stopped_board_resets_and_a_faulted_one_is_refused():
+    with load(*IMAGES[0]) as session:
+        session.status, session.detail = "stopped", "an opcode"
+        with pytest.raises(session.runtime.abi.AbiError, match="it is reset or"):
+            session.step()
+        session.reset()
+        session.step()
+        assert (session.status, session.retired) == ("running", 1)
+
+        session.status, session.detail = "faulted", "access violation"
+        with pytest.raises(api.BoardRunError) as caught:
+            session.reset()
+        assert caught.value.reason == "cannot-reset"
+        assert "access violation" in str(caught.value)
+
+
+def test_a_reset_that_faults_on_the_host_says_so(monkeypatch):
+    """With the core already blanked, so there is no board left to read."""
+    with load(*IMAGES[1]) as session:
+        def broken(cpu, install):
+            cpu.reset()
+            raise OSError("exception: access violation")
+        monkeypatch.setattr(session.runtime.machine, "reset", broken)
+        with pytest.raises(api.BoardRunError, match="access violation") as caught:
+            session.reset()
+        assert caught.value.reason == "cannot-reset"
+        assert session.status == "faulted"
+
+
+# --- the route ---------------------------------------------------------------
+
+
+@pytest.fixture
+def served():
+    server = emulator_server.build_server("127.0.0.1", 0)
+    thread = threading.Thread(target=server.serve_forever, daemon=True)
+    thread.start()
+    yield f"http://127.0.0.1:{server.server_address[1]}"
+    server.shutdown()
+    server.server_close()
+    thread.join(timeout=5)
+
+
+def ask(url: str, body: dict | None = None) -> tuple[int, dict]:
+    """GET without a body and POST with one: the status and the answer."""
+    request = urllib.request.Request(
+        url, data=None if body is None else json.dumps(body).encode(),
+        headers={"Content-Type": "application/json"})
+    try:
+        with urllib.request.urlopen(request, timeout=30) as response:
+            return response.status, json.loads(response.read())
+    except urllib.error.HTTPError as refusal:
+        return refusal.code, json.loads(refusal.read())
+
+
+def test_the_route_answers_the_reset_boards_state(served):
+    needs("cortexm0")
+    status, loaded = ask(served + "/api/board/load", {
+        "board": RP2040, "base": hex(HELLO_BASE),
+        "image": base64.b64encode(HELLO.read_bytes()).decode()})
+    assert status == 200, loaded
+    assert "Flash holds the image again" in loaded["reset_keeps"]
+    fresh = ask(served + "/api/board/state")
+    ask(served + "/api/board/run", {"steps": 20_000})
+    assert ask(served + "/api/board/state") != fresh
+    assert ask(served + "/api/board/reset", {}) == fresh
+    assert ask(served + "/api/board/state") == fresh
+
+
+def test_the_route_refuses_a_get_and_an_empty_bench(served):
+    status, answer = ask(served + "/api/board/reset", {})
+    assert status == 400 and "no board is loaded" in answer["error"], answer
+    assert ask(served + "/api/board/reset")[0] == http.client.METHOD_NOT_ALLOWED
+
+
+# --- the page ----------------------------------------------------------------
+
+
+@pytest.fixture
+def tab(served):
+    sync_api = pytest.importorskip(
+        "playwright.sync_api", reason="Playwright drives the browser here")
+    with sync_api.sync_playwright() as playwright:
+        try:
+            browser = playwright.chromium.launch()
+        except sync_api.Error as error:
+            pytest.skip(f"Playwright has no Chromium here: {error}")
+        page = browser.new_page()
+        page.goto(served)
+        page.wait_for_function(
+            "document.querySelectorAll('#board-pick option').length > 1")
+        yield page
+        browser.close()
+
+
+def load_on_the_page(tab, board: str, image: pathlib.Path, base: int) -> None:
+    # The file and its address are folded away until somebody opens them.
+    tab.locator("details:has(#board-base)").evaluate("box => { box.open = true; }")
+    tab.select_option("#board-pick", board)
+    tab.set_input_files("#board-file", str(image))
+    tab.fill("#board-base", hex(base))
+    # Blank, so that the name below is this load's drawing and not the last's.
+    tab.evaluate("document.getElementById('machine').textContent = ''")
+    tab.click("#board-load")
+    # A load says where it entered and then draws the board's state.
+    tab.wait_for_function(
+        "document.getElementById('board-report').textContent.includes('Entered at')")
+    tab.wait_for_function(
+        "name => document.getElementById('machine').textContent === name", arg=board)
+
+
+def test_the_pages_reset_starts_the_loaded_program_again(tab):
+    needs("cortexm0")
+    load_on_the_page(tab, RP2040, HELLO, HELLO_BASE)
+    assert tab.is_enabled("#reset")
+    assert tab.is_disabled("#step"), "the 8086's own controls stay down"
+
+    said = "document.getElementById('board-console').textContent.includes('hello, world')"
+    tab.click("#board-go")
+    tab.wait_for_function(said)
+    asked = []
+    tab.on("request", lambda request: asked.append(
+        (request.method, urllib.parse.urlsplit(request.url).path)))
+    tab.click("#reset")
+    tab.wait_for_function(
+        "document.getElementById('board-report').textContent.includes('reset.')")
+    assert ("POST", "/api/board/reset") in asked
+    assert ("POST", "/api/reset") not in asked, "that is the 8086's"
+    assert not tab.evaluate(said)
+    assert "Flash holds the image again" in tab.inner_text("#board-report")
+    tab.click("#board-go")
+    tab.wait_for_function(said)
+
+
+def test_reset_is_down_while_no_board_can_answer_it(tab):
+    """After a load the server refuses, from a file or from a build found on
+    the machine, and on a core that states no `RESET_KEEPS`."""
+    needs("cortexm0")
+
+    def refused(route) -> None:
+        route.fulfill(status=409, json={"error": "refused by the test"})
+
+    def says_nothing(route) -> None:
+        answer = route.fetch()
+        route.fulfill(response=answer, json={**answer.json(), "reset_keeps": None})
+
+    def wait_for_the_refusal() -> None:
+        tab.wait_for_function("document.getElementById('board-error')"
+                              ".textContent.includes('refused by the test')")
+
+    load_on_the_page(tab, RP2040, HELLO, HELLO_BASE)
+    assert tab.is_enabled("#reset")
+    tab.route("**/api/board/load", refused)
+    tab.click("#board-load")
+    wait_for_the_refusal()
+    assert tab.is_disabled("#reset")
+    tab.unroute("**/api/board/load")
+
+    load_on_the_page(tab, RP2040, HELLO, HELLO_BASE)
+    assert tab.is_enabled("#reset")
+    tab.route("**/api/board/load-artefact", refused)
+    # Clicked by script: the row is hidden unless the server looks for builds.
+    tab.evaluate("document.getElementById('artefact-load').click()")
+    wait_for_the_refusal()
+    assert tab.is_disabled("#reset")
+
+    tab.route("**/api/board/load", says_nothing)
+    load_on_the_page(tab, RP2040, HELLO, HELLO_BASE)
+    assert tab.is_disabled("#reset")
+
+
+def test_a_load_that_overtakes_a_reset_keeps_the_page(tab):
+    """The reset's reply, held here until the load is done, is dropped."""
+    needs("cortexm0")
+    load_on_the_page(tab, RP2040, HELLO, HELLO_BASE)
+    held = []
+    tab.route("**/api/board/reset*", lambda route: held.append(route))
+    with tab.expect_request("**/api/board/reset*"):
+        tab.click("#reset")
+    tab.evaluate("document.getElementById('board-report').textContent = ''")
+    load_on_the_page(tab, RP2040, HELLO, HELLO_BASE)
+    with tab.expect_response("**/api/board/reset*") as answered:
+        held[0].continue_()
+    answered.value.finished()
+    tab.wait_for_timeout(200)  # nothing is meant to happen, so none to wait on
+    assert "Entered at" in tab.inner_text("#board-report")
+    assert tab.inner_text("#board-error") == ""
+
+
+# --- what an Uno keeps -------------------------------------------------------
+
+#: Counts its own starts in an EEPROM cell, which an erased part reads as 255.
+COUNTS_STARTS = """#include <EEPROM.h>
+void setup() {
+  Serial.begin(115200);
+  byte starts = EEPROM.read(0) + 1;
+  EEPROM.write(0, starts);
+  while (!eeprom_is_ready()) {}
+  Serial.print("start ");
+  Serial.println(starts);
+}
+void loop() {}
+"""
+
+
+def test_an_unos_eeprom_counts_each_reset_on_the_page(tab, tmp_path):
+    image = tmp_path / "starts.bin"
+    image.write_bytes(compiled(COUNTS_STARTS))
+
+    def run_and_read(start: int) -> None:
+        tab.click("#board-go")
+        tab.wait_for_function(
+            "(want) => document.getElementById('board-console').textContent"
+            ".trim() === want", arg=f"start {start}")
+
+    for _ in range(2):  # a load is a new part, with its cells erased
+        load_on_the_page(tab, UNO, image, 0)
+        run_and_read(0)
+        for start in (1, 2, 3):
+            tab.click("#reset")
+            tab.wait_for_function(
+                "document.getElementById('board-console').textContent === ''")
+            run_and_read(start)
diff --git a/tests/webui/test_inpage.py b/tests/webui/test_inpage.py
index e027cc0c..d52e6848 100644
--- a/tests/webui/test_inpage.py
+++ b/tests/webui/test_inpage.py
@@ -79,6 +79,8 @@ STEPS = (
     ("GET", "/api/board/pins", ""),
     ("GET", "/api/board/pins?board=Arduino%20Uno", ""),
     ("POST", "/api/board/step?words=0xd0000004", json.dumps({"count": 1})),
+    ("POST", "/api/board/reset?words=0xd0000004", "{}"),
+    ("GET", "/api/board/reset", ""),
     ("POST", "/api/board/drive", json.dumps({"board": "Arduino Uno",
                                              "levels": {}})),
     ("GET", "/api/board/drive", ""),
diff --git a/webui/api.py b/webui/api.py
index 892d1a3d..18d9f81c 100644
--- a/webui/api.py
+++ b/webui/api.py
@@ -537,6 +537,7 @@ REASONS = {
     # `/api/board/drive` gives it this slug (OH-161 step 3), and so does the
     # route's own refusal of a bench solved for another board.
     "drive-refused": "what the bench drives cannot be put on this board's pins",
+    "cannot-reset": "this board cannot go back to reset without a load",
 }
 
 
@@ -1399,19 +1400,23 @@ class BoardSession:
         cpu: Core,
         image: firmware.Image,
         placement: typing.Any,
+        vector_table: int | None = None,
     ) -> None:
         self.runtime = runtime
         self.cpu = cpu
         self.image = image
         self.placement = placement
+        #: The override the load was given, so `reset` enters where it did.
+        self.vector_table = vector_table
         #: "running" until the core refuses an instruction, then "stopped" --
         #: or "faulted", if the core itself faulted on the host (`_stop`).
         #: A program that faults is a fact about the program, not a failure of
         #: this layer, so it is recorded here and reported rather than raised.
         self.status = "running"
         self.detail = ""
-        #: Instructions retired since the image was loaded, by `step` and
-        #: `run` together: the clock `inputs` is stamped with.
+        #: Instructions retired since the image was loaded or the board last
+        #: reset, by `step` and `run` together: the clock `inputs` is
+        #: stamped with.
         self.retired = 0
         #: Every `drive`, in order: the instructions retired when it took
         #: effect, the levels it said and the volts it held (OH-161 steps 3
@@ -1419,7 +1424,9 @@ class BoardSession:
         #: caller's dict cannot change it. **The replay record**: a level or a voltage enters a
         #: session only through `drive`, so this image and this list
         #: reproduce the run -- no clock and no randomness is consulted, and
-        #: when a call arrived in wall time is not part of it.
+        #: when a call arrived in wall time is not part of it. `reset` starts
+        #: the list again, and a run after one also depends on what the reset
+        #: kept: the core's `RESET_KEEPS`, and each device's pointer.
         self.inputs: list[tuple[int, dict[str, str], dict[str, float],
                                 dict[str, dict[str, object]]]] = []
         #: The devices wired to the pads, by the bench's id for each, as the
@@ -1473,6 +1480,7 @@ class BoardSession:
         if self.status != "running":
             raise self.runtime.abi.AbiError(
                 f"{self.board} is {self.status} and steps no further until "
+                f"{'it is reset or ' if self.status == 'stopped' else ''}"
                 f"an image is loaded again: {self.detail}")
         for _ in range(count):
             try:
@@ -1487,6 +1495,60 @@ class BoardSession:
                 raise
             self.retired += 1
 
+    @property
+    def reset_keeps(self) -> str | None:
+        """What `reset` keeps and clears, in the core's words, or `None`
+        where the core's machine module states none and so cannot reset."""
+        return getattr(self.runtime.machine, "RESET_KEEPS", None)
+
+    def reset(self) -> None:
+        """Back to the reset vector with the same image: the board's RESET
+        button (OH-455).
+
+        What survives is the machine's to say, in its `RESET_KEEPS`. The image
+        is written again, because no core here clears its registers without
+        clearing program memory. What the bench last drove is driven again,
+        since a person's wires stay put when RESET is pressed, and a part on
+        the bus stays powered and so keeps its pointer.
+
+        Refused as `cannot-reset` on a core that states no `RESET_KEEPS`, and
+        on or after a fault on the host: the core broke part-way through an
+        instruction (OH-225), so nothing it holds is worth keeping and a load
+        makes a new one.
+        """
+        if self.reset_keeps is None:
+            raise BoardRunError(
+                "cannot-reset",
+                f"{self.board}: core/{self.runtime.core}/machine.py does not "
+                f"say what a reset keeps, so load the image again instead")
+        if self.status == "faulted":
+            raise BoardRunError(
+                "cannot-reset",
+                f"{self.board} faulted on the host and cannot be reset; load "
+                f"the image again: {self.detail}")
+        machine = self.runtime.machine
+        driven = self.inputs[-1][1:] if self.inputs else None
+        try:
+            with timing.span("reset the core"):
+                machine.reset(self.cpu, self.runtime.description.install)
+                for segment in self.image.segments:
+                    machine.write(self.cpu, segment.address, segment.data)
+                self.placement = _place(
+                    self.runtime, self.cpu, self.image, self.vector_table)
+            self.status, self.detail = "running", ""
+            self.retired = 0
+            self.inputs = []
+            if driven is not None:
+                self.drive(*driven)
+        except (OSError, self.runtime.abi.HostFault) as error:
+            # Raised, not left for `state` to report: the core may hold no
+            # board to read.
+            self.status = "faulted"
+            self.detail = f"the reset faulted on the host: {error}"
+            raise BoardRunError(
+                "cannot-reset", f"{self.board}: {self.detail}; load the "
+                f"image again") from error
+
     def _stop(self, error: Exception) -> None:
         """Record what stopped the core, for `step` and `run` alike.
 
@@ -1984,7 +2046,8 @@ class BoardSession:
             # was loaded (OH-233), which the page writes to the top bar's
             # counter. It used to add up run replies instead, and so could
             # drift from this number across a Run, a Stop, a step and a
-            # reload; a session is made by a load, so this starts at 0 there.
+            # reload; a session is made by a load, so this starts at 0 there,
+            # and `reset` puts it back to 0.
             "retired": self.retired,
             # **Named, not positional, and that is a wire change made on
             # purpose.** A page cannot render an AVR's thirty-two eight-bit
@@ -2062,6 +2125,8 @@ class BoardSession:
             ],
             "entry": self.placement.entry,
             "notes": notes,
+            # What the page's Reset keeps, or null where the board has none.
+            "reset_keeps": self.reset_keeps,
             # `vector_table` and `stack_pointer` arrive through here on an Arm
             # board and are **absent** on one that has neither, rather than
             # null. Null would say "there is a stack-pointer word and its value
@@ -2177,4 +2242,4 @@ def load_firmware(
         cpu.close()
         raise
 
-    return BoardSession(runtime, cpu, image, placement)
+    return BoardSession(runtime, cpu, image, placement, vector_table)
diff --git a/webui/emulator_server.py b/webui/emulator_server.py
index 7676ede3..99a663be 100644
--- a/webui/emulator_server.py
+++ b/webui/emulator_server.py
@@ -67,6 +67,7 @@ that returns and posts a name back.
        "vector_table": "0x..."}   // optional, only if neither convention fits
       -> 200 {board, chip, core, format, family, bytes, segments,
               entry, notes,
+              reset_keeps,                   // what a reset keeps, or null
               vector_table, stack_pointer}   // Arm boards only; see below
 
     POST /api/board/run     {"steps": 5000}
@@ -93,6 +94,11 @@ that returns and posts a name back.
       -> 200 the state, as /api/board/state answers it; a step that stops
              the board answers here too, with status and detail saying why
 
+    POST /api/board/reset?words=...   {}
+      -> 200 the state, as /api/board/state answers it, at the reset vector
+             with the same image; `reset_keeps` in the load's answer says what
+             it keeps. 409 "cannot-reset" where only a load will do
+
     POST /api/board/drive   {"board": "XIAO-ESP32-C3-DIP",
                              "levels": {"D1": "low", "D2": "open"},
                              "volts": {"D1": 0.0, "D2": 1.65},
@@ -251,6 +257,8 @@ BOARD_ERROR_STATUS = {
     # caller's to fix. Even "this description reads no input" is, from here:
     # the page posts only where the board's supply states input levels.
     "drive-refused": 400,
+    # The request is right and this board, or its core, cannot do it.
+    "cannot-reset": 409,
 }
 
 
@@ -661,6 +669,10 @@ def handle_board_api(boards: BoardSlot, route: str,
         boards.require().run(_int(payload, "count", 1))
         return _board_state(boards, query)
 
+    if route == "/api/board/reset":
+        boards.require().reset()
+        return _board_state(boards, query)
+
     if route == "/api/board/drive":
         # What the bench drives onto the pins (OH-161 step 3), posted by
         # `webui/static/board3d.js` whenever an input's level changes: the
@@ -857,6 +869,7 @@ ROUTE_METHODS: dict[str, frozenset[str]] = {
     "/api/board/load-artefact": frozenset({"POST"}),
     "/api/board/run": frozenset({"POST"}),
     "/api/board/step": frozenset({"POST"}),
+    "/api/board/reset": frozenset({"POST"}),
     "/api/board/drive": frozenset({"POST"}),
     "/api/step": frozenset({"POST"}),
     "/api/run": frozenset({"POST"}),
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index 363fce4a..bda52cc3 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -199,6 +199,8 @@ function showMachine(name) {
   for (const id of ["step", "run", "stop", "reset", "at"]) {
     $(id).disabled = board;
   }
+  // Reset is the one of the five a board can answer (OH-455).
+  if (board) $("reset").disabled = !boardImage?.reset_keeps;
   // Handing the panes BACK re-enables all five; `renderStatus` re-derives
   // step/run/stop from the run state on the next 8086 redraw.
 }
@@ -572,7 +574,10 @@ async function loadBoardImage() {
   boardImage = null;
   // A refused load leaves the old board's count beside "Nothing loaded yet."
   // unless it is cleared here; with the 8086 showing, its count is not ours.
-  if (panes !== "i8086") showBoardSteps(0);
+  if (panes !== "i8086") {
+    showBoardSteps(0);
+    $("reset").disabled = true;
+  }
   $("board-go").disabled = true;
   $("board-step").disabled = true;
   try {
@@ -703,7 +708,10 @@ async function loadArtefact() {
   running = false;
   await stopBoardClock();
   boardImage = null;
-  if (panes !== "i8086") showBoardSteps(0);
+  if (panes !== "i8086") {
+    showBoardSteps(0);
+    $("reset").disabled = true;
+  }
   $("board-go").disabled = true;
   $("board-step").disabled = true;
   boardImage = await api("/api/board/load-artefact", request);
@@ -898,7 +906,7 @@ async function buildSketch() {
 let boardClock = null;
 let boardRunning = null;
 
-/** Instructions the loaded board has retired since its image was loaded, and
+/** Instructions the loaded board has retired since its load or reset, and
  *  what the top bar's counter shows while a board owns the panes (OH-232).
  *
  *  **The board says it, and the page keeps no count of its own** (OH-233).
@@ -1126,6 +1134,24 @@ async function stepLoadedBoard() {
             stopDetail(state.status, state.detail));
 }
 
+/** The loaded board's RESET button: the same image from its reset vector,
+ *  with whatever its core says a reset keeps (OH-455).
+ *
+ *  The clock is stopped first and left stopped, as a load leaves it. The
+ *  reply is the board's state, so the panes show the reset in one round
+ *  trip. */
+async function resetLoadedBoard() {
+  const image = boardImage;
+  await stopBoardClock();
+  showBoardRunning(false);
+  const state = await api(watchedUrl("/api/board/reset"), {});
+  if (boardImage !== image) return; // a load took the panes meanwhile
+  previousBoard = null;
+  renderBoardConsole(state.uart);
+  renderBoardState(state);
+  boardSays(`${image.board} reset. ${image.reset_keeps} Press Run.`, "");
+}
+
 /** The previous board register snapshot, keyed by name, for the "changed"
  *  highlight. Separate from `previous` so switching between the i8086 and a
  *  board does not mark every register as moved, and keyed by name rather than
@@ -1398,6 +1424,11 @@ function wire() {
   $("run").addEventListener("click", () => runContinuously().catch(report));
   $("stop").addEventListener("click", () => { running = false; });
   $("reset").addEventListener("click", async () => {
+    if (panes !== "i8086") {
+      await resetLoadedBoard().catch((error) =>
+        boardSays($("board-report").textContent, String(error.message || error)));
+      return;
+    }
     running = false;
     await api("/api/reset", {});
     previous = null;
```

**Note 2026-12-29:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: OH-441 is done, nobody claims webui/static/emulator.js.

**Note 2026-12-30:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-30:** Waiting for OH-161 only: it is in progress and claims webui/api.py, webui/emulator_server.py and core/riscv32/machine.py. OH-660 has webui/static/emulator.js for its own change, which is a matter of turns. The change is on the local branch `oh-455-owner-r3`, commit 98c38d55, and in the patch above, made and tested over master at 24fb8163. Before it lands, OH-696 must give up tests/webui/test_board_reset.py. OH-700 was filed from the review and comes after this.

**Note 2026-12-30:** In progress again. The owner's stand-in allowed both loans on 2026-12-30: OH-161 lends webui/api.py, webui/emulator_server.py and core/riscv32/machine.py, and OH-696 lends tests/webui/test_board_reset.py. All four go back when this lands. webui/static/emulator.js is still to come: its turn follows OH-620 and OH-697, and it is claimed once they are done.

The architect agent (opus) approved the change on 82e88d70 and the test-only follow-up on 24fb8163; its one low finding is OH-700. The ralph closeout does not record an approval that comes back from a subagent, so this note is the record of it.
