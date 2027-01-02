---
id: OH-444
title: 'The Uno joins the page bench: a button drawn on the page reaches digitalRead'
status: blocked
priority: P2
owner: worker/oh-444
created: '2026-12-24'
---

Split out of OH-435, which gave the simulated Uno input pins and a board function that drives them, webui/boards/atmega328p.py's drive_gpio. It is not named drive_pins on purpose, as OH-350 records for the nRF52840: once a board has a drive_pins, webui/api.py offers it to the page, and the catalogue tests require a hold_volts, IO_MUX_PADS and a SUPPLY that states input_high_volts and input_low_volts. So a button wired on the page to an Uno does not reach the sketch yet. To do it: state VIH and VIL cited to the ATmega328P datasheet's DC characteristics, add hold_volts (or let api.py accept a board that converts no voltages, which the ADC ticket split out of OH-435 would supply), and rename drive_gpio to drive_pins. drive_gpio is keyed by HEADER's value, (port, bit), which is what api.py's drive_table already resolves to on this board, but IO_MUX_PADS and test_every_gpio_a_drive_resolves_is_a_pad_its_description_accepts must accept that. Then tests/webui/test_circuit.py's `seen.get("webui.boards.atmega328p") is False` becomes True, and the comment at webui/static/parts.js:21 that PINB, PINC and PIND return the stored zero is to be corrected; it has been out of date since OH-435. Done when, through webui/api.py, a drive on pin 2 of the Uno is what a compiled sketch's digitalRead(2) returns. OH-161 holds tests/webui/test_circuit.py, tests/webui/test_board_run.py, webui/api.py and webui/static/parts.js while this is filed, so take it once OH-161 is done.

## Milestones

- [x] The Uno's `SUPPLY` states `input_high_volts` and `input_low_volts`, each cited to the ATmega328P datasheet's DC characteristics, and `test_the_bench_uses_the_boards_own_published_supply` passes
- [x] The description has `drive_pins` and `IO_MUX_PADS`, keyed by `(port, bit)`, and the catalogue tests in tests/webui/test_board_run.py pass with no exception made for the Uno by name (amended: it asked for `hold_volts` too, which is OH-440's to add; see the plan below)
- [x] Through webui/api.py, a drive on pin 2 of the Uno is what a compiled sketch's `digitalRead(2)` returns, high, low and let go, and that test fails without the change
- [x] `seen.get("webui.boards.atmega328p") is True` in tests/webui/test_circuit.py, and a part on the page's bench between pin 2 and GND or 5V solves to a level that a compiled sketch reads (amended: it said a button, and the bench has no button part)
- [x] webui/static/parts.js says what PINB, PINC and PIND read since OH-435
- [ ] `python tools/checkall.py` passes on the landed change, or fails only where origin/master does

## Where it stands, 2026-12-24

**The change is written, reviewed and tested, and none of it is on master.** Every file it needs is claimed by another ticket, so it is the patch below and this ticket is `blocked`. The ticks above are checks that passed in a copy with the patch applied to 67b7281c; the last milestone is for the landing.

- OH-161 claims webui/api.py, webui/static/circuit.js, webui/static/board3d.js, webui/static/parts.js, tests/webui/test_circuit.py, tests/webui/test_board_run.py and tests/webui/test_bench_drive.py.
- OH-442 claims webui/boards/atmega328p.py, tests/avr/test_arduino_sketch.py and tests/avr/test_uno_board.py. Its work has landed, so that claim ends soon, but OH-436, 438, 441, 440, 439, 443 and 446 queue for the AVR files after it. OH-161 is the longer wait.

The board half cannot go in alone: `drive_pins` is what makes api.py offer the board to the page, and the catalogue tests in OH-161's files refuse it until they change too.

### The plan, confirmed by an opus critic with changes

- **The Uno gets no `hold_volts` and no `hold_bus`.** It converts no voltage yet (OH-440), and the TWI OH-442 gave it answers as an empty bus, with no way to put a device on it. `BoardSession.drive` refuses a whole post for one voltage or one device its board cannot be told, a button's level with it, so the page has to know first. `supply_view` now sends `adc` and `i2c`, read off whether the description has the two functions, and `circuit.js` posts no volts and no devices where they are false. Both turn true by themselves on the day the functions appear.
- In the page's code an absent flag means true, so a supply that says neither behaves as before.
- An I2C part on a board that can put no device on a bus says so in its own sentence, and a pin between the two levels is not told that analogRead samples it where nothing converts.
- VIH 3.0 V and VIL 1.5 V are 0.6 and 0.3 of VCC at 5 V, DS40002061B Table 30-1, page 322.

### For OH-440, and for whoever puts a device on the Uno's bus

Once this is in, a `hold_volts` on the Uno is called with every solved pin and not only A0 to A5, since the page posts a voltage for pin 2 too. It has to accept every pad in `IO_MUX_PADS`, keyed by `(port, bit)`, and convert nothing on one with no ADC channel, as webui/boards/esp32c3.py's does. The one written for OH-440, on the local branch `oh-440-adc` at 610fd465, reads as doing exactly that; the two have not been run together. A `hold_bus` is keyed the same way.

### What was run

- With the patch on 67b7281c and the cores rebuilt: every suite and every other row of `tools/checkall.py`, clean.
- The new and changed tests on the source as it was, at b884e253: 15 failed, 237 passed, 38 skipped. With the change: 252 passed, 38 skipped.
- All but one of the 38 need `toolchain-riscv32-esp`, which is not on this machine; the other needs `tools/import_pindefs.py --fetch`. They include the ESP32 end-to-end tests, whose shared part this patch moves into `echoed`; the Uno's end-to-end test runs through the same helper and passes. **Run them where that compiler is before landing.**
- An architect review approved it. OH-437's waiting join patch applies on top of this one.

### To land it

1. Check that OH-161 and OH-442 are done or claim none of the ten files, then `tickets.py set OH-444 --touch` with all ten.
2. Take the patch out of this file and `git apply --3way` it. The same commit is on the local branch `oh-444-owner`. On 2026-12-24 it met a conflict only in webui/boards/atmega328p.py, near line 72, with the branches of OH-437, 438, 439, 441, 443 and 446, all of them still on a base without OH-442's TWI; it applied cleanly on those of OH-436 and OH-440.
3. `python tools/build_core.py`, then the suites and `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/avr/test_arduino_sketch.py b/tests/avr/test_arduino_sketch.py
index cf896548..dbb0f3ea 100644
--- a/tests/avr/test_arduino_sketch.py
+++ b/tests/avr/test_arduino_sketch.py
@@ -681,7 +681,7 @@ def test_digitalread_reports_a_wire_a_pull_up_and_the_sketchs_own_output(inputs_
     two, three = atmega328p.HEADER["2"], atmega328p.HEADER["3"]
     with api.load_firmware(BOARD, image, base=0) as session:
         def outputs(wired: dict) -> tuple[str, str, str]:
-            atmega328p.drive_gpio(session.cpu, wired)
+            atmega328p.drive_pins(session.cpu, wired)
             for _ in range(BUDGET):
                 session.step()
             state = api.pin_levels(session.runtime, session.cpu)
@@ -694,6 +694,28 @@ def test_digitalread_reports_a_wire_a_pull_up_and_the_sketchs_own_output(inputs_
         assert outputs({two: False, three: True}) == ("low", "high", "high")
 
 
+def test_a_drive_on_pin_2_is_what_digitalread_returns(inputs_sketch):
+    """OH-444's Done-when, through `webui/api.py`: the page's drive, by the
+    name printed beside the pin, is what the sketch's `digitalRead(2)` copies
+    to 13. Let go, an INPUT with nothing on it reads low, and pin 3's
+    INPUT_PULLUP reads high until a button to ground pulls it down."""
+    image, _ = inputs_sketch
+    with api.load_firmware(BOARD, image, base=0) as session:
+        seen = []
+        for levels in ({"2": "high"}, {"2": "low"}, {"2": "high", "3": "low"},
+                       {"2": "open"}):
+            session.drive(levels)
+            for _ in range(BUDGET):
+                session.step()
+            state = api.pin_levels(session.runtime, session.cpu)
+            seen.append((state["13"], state["12"]))
+        assert seen == [("high", "high"), ("low", "high"), ("high", "low"),
+                        ("low", "high")]
+        with pytest.raises(ValueError, match="'A4' and 'SDA' are one GPIO"):
+            session.drive({"A4": "high", "SDA": "low"})
+        assert len(session.inputs) == 4, "a refused drive is not recorded"
+
+
 def test_shiftin_returns_the_byte_clocked_in(inputs_sketch):
     """A shift register on 5 and 6: the next bit goes out on each rising edge
     of the clock, most significant first, as the sketch asked for."""
@@ -708,7 +730,7 @@ def test_shiftin_returns_the_byte_clocked_in(inputs_sketch):
             session.step()
             now = session.cpu.read_data(atmega328p.PORTD) & clock
             if now and not was and bits:
-                atmega328p.drive_gpio(session.cpu, {data: bits.pop(0)})
+                atmega328p.drive_pins(session.cpu, {data: bits.pop(0)})
             was = now
         printed = atmega328p.uart0_output(session.cpu)
     assert not bits, "the sketch clocked eight bits"
diff --git a/tests/avr/test_uno_board.py b/tests/avr/test_uno_board.py
index b5465e10..a3e4fdec 100644
--- a/tests/avr/test_uno_board.py
+++ b/tests/avr/test_uno_board.py
@@ -368,22 +368,22 @@ def test_every_header_pin_reads_what_drives_it_and_no_other_pin_moves():
             for level in (False, True):
                 for _, _, output in atmega328p.PORTS.values():
                     cpu.write_data(output, 0x00 if level else 0xFF)
-                atmega328p.drive_gpio(cpu, {pad: level})
+                atmega328p.drive_pins(cpu, {pad: level})
                 expected = {other: not level for other in pads} | {pad: level}
                 assert header_levels(cpu) == expected, (pad, level)
 
 
 def test_a_pin_left_out_is_let_go_and_reads_its_pull_up():
-    """`drive_gpio` says everything that is wired, across all three ports."""
+    """`drive_pins` says everything that is wired, across all three ports."""
     button = atmega328p.HEADER["2"]
     with uno() as cpu:
         cpu.write_data(atmega328p.PORTD, 1 << button[1])
-        atmega328p.drive_gpio(
+        atmega328p.drive_pins(
             cpu, {button: False, atmega328p.HEADER["13"]: True})
         pressed = header_levels(cpu)
         assert not pressed[button], "a button to ground beats the pull-up"
         assert pressed[atmega328p.HEADER["13"]]
-        atmega328p.drive_gpio(cpu, {})
+        atmega328p.drive_pins(cpu, {})
         released = header_levels(cpu)
     assert released[button], "nothing holds it, so the pull-up does"
     assert not released[atmega328p.HEADER["13"]], "and PB5 has no pull-up on"
@@ -407,14 +407,14 @@ def test_a_pin_the_header_does_not_carry_is_refused_and_nothing_moves():
     """PC6 is RESET, PB6 is the crystal's, and port A is not on this part."""
     with uno() as cpu:
         held = {atmega328p.HEADER["2"]: True}
-        atmega328p.drive_gpio(cpu, held)
+        atmega328p.drive_pins(cpu, held)
         before = header_levels(cpu)
         for missing in (("C", 6), ("B", 6), ("A", 0), "2"):
             with pytest.raises(ValueError):
-                atmega328p.drive_gpio(cpu, {missing: True})
+                atmega328p.drive_pins(cpu, {missing: True})
             assert header_levels(cpu) == before, missing
         with pytest.raises(ValueError, match="no header pin"):
-            atmega328p.drive_gpio(cpu, {"2": True, ("A", 0): True})
+            atmega328p.drive_pins(cpu, {"2": True, ("A", 0): True})
 
 
 # --- what this board does not model, said out loud ---------------------------
diff --git a/tests/webui/test_bench_drive.py b/tests/webui/test_bench_drive.py
index 17d4b8c7..aabfd83d 100644
--- a/tests/webui/test_bench_drive.py
+++ b/tests/webui/test_bench_drive.py
@@ -321,10 +321,14 @@ def test_the_bench_posts_what_it_drives_onto_the_inputs_when_that_changes(tmp_pa
 
 
 def test_a_board_that_states_no_input_levels_is_posted_nothing(tmp_path):
-    """The Arduino Uno's supply states no input levels and its description
+    """A supply that states no input levels is a board whose description
     reads no input, so a resistor from an input pin to ground is solved for
-    its current and nothing is posted: there would be nowhere to send it."""
-    got = run_page(tmp_path, STEPS, {"layout": layout("Arduino Uno"), "steps": [
+    its current and nothing is posted: there would be nowhere to send it. The
+    Uno's was one until OH-444, and stands in for one with its levels gone."""
+    silent = layout("Arduino Uno")
+    for level in ("input_high_volts", "input_low_volts"):
+        del silent["supply"][level]
+    got = run_page(tmp_path, STEPS, {"layout": silent, "steps": [
         ["levels", {"11": "input", "13": "high"}],
         ["add"],
         ["connect", "11", "lead A"],
@@ -333,6 +337,35 @@ def test_a_board_that_states_no_input_levels_is_posted_nothing(tmp_path):
     assert got["posted"] == [], got["posted"]
 
 
+def test_what_an_uno_cannot_hold_does_not_stop_a_button_beside_it(tmp_path):
+    """**What the page posts for an Uno, an Uno's session accepts** (OH-444).
+    Its description converts no voltage and puts no device on a bus, and
+    `drive` refuses a whole post for either, so a sensor beside the button, or
+    the button's own solved 0 V, would have stopped the button. A resistor
+    from 2 to GND stands in for the button: the page has no part that is one."""
+    from webui import api, targets
+
+    target = targets.find("avr")
+    if target is None or not target.selectable:
+        pytest.skip("avr is not built; run python tools/build_core.py")
+    board = "Arduino Uno"
+    got = run_page(tmp_path, STEPS, {"layout": layout(board), "steps": [
+        ["levels", {"2": "input", "13": "high"}],
+        ["add"], ["connect", "2", "lead A"], ["connect", "GND", "lead B"],
+        ["add", "probe_mcp9808"],
+        *(["connect", pad, terminal] for terminal, pad in (
+            ("SDA", "A4"), ("SCL", "A5"), ("VDD", "5V"), ("GND", "GND"),
+            ("A0", "GND"), ("A1", "GND"), ("A2", "GND"))),
+    ]})
+    assert [(post["levels"], post["volts"], post["devices"]) for post in got["posted"]] == [
+        ({"2": "open"}, {}, {}), ({"2": "low"}, {}, {})], got["posted"]
+    image = (STATIC.parents[1] / "tests" / "avr" / "blink" / "blink.bin").read_bytes()
+    with api.load_firmware(board, image, base=0) as session:
+        for post in got["posted"]:
+            session.drive(post["levels"], post["volts"], post["devices"])
+        assert [levels for _, levels, _, _ in session.inputs] == [{"2": "open"}, {"2": "low"}]
+
+
 def test_a_refused_drive_is_reported_once_and_not_retried(tmp_path):
     """The server refuses a bench solved for a board it is not running. The
     page says so in the console, and the next poll does not post the same
@@ -730,9 +763,9 @@ def test_a_device_is_posted_though_no_pad_is_an_input_where_a_pad_has_a_state(tm
 
 # --- the slice, end to end: the page's code against a real server -----------
 
-#: An input pulled up, and an output copying it, in each board's own names.
+#: An input, and an output copying it, in each board's own names.
 ECHO_SKETCH = """
-void setup() {{ pinMode({input}, INPUT_PULLUP); pinMode({output}, OUTPUT); }}
+void setup() {{ pinMode({input}, {mode}); pinMode({output}, OUTPUT); }}
 void loop() {{ digitalWrite({output}, digitalRead({input})); }}
 """
 
@@ -768,30 +801,24 @@ const poll = async () => {
 const seen = [await poll()];
 const part = await page.addPart("probe_resistor");
 page.connect(given.input, part, "lead A");
-const ground = page.connect("GND", part, "lead B");
+const rail = page.connect(given.rail, part, "lead B");
 seen.push(await poll());
-page.disconnect(ground.id);
+page.disconnect(rail.id);
 seen.push(await poll());
 console.log(JSON.stringify({ seen, warned }));
 """
 
 
-def test_the_page_drives_a_sketch_through_the_server(tmp_path):
-    """**The slice, watched.** On each board in `WATCHED`, a sketch compiled
-    for it and loaded on a real server copies an input, pulled up, to an
-    output. The page's own code draws the board from `/api/board/pins`, puts
-    a 220 ohm resistor on the bench and wires it from the input to GND:
-    `circuit.js` solves the input low, `board3d.js` posts it, and the next
-    state poll reads the output low. Unwired, the input is open again, the
-    pull-up wins, and the output goes high. The session's record holds
-    exactly the drives the page made, in order."""
+def echoed(tmp_path, core, rows):
+    """What the page saw, warned and had the session record, for each row of
+    `(board, input, output, mode, rail)`: `ECHO_SKETCH` compiled for the
+    board, loaded on a real server, and `END_TO_END` run against it."""
     from webui import compile as compiler
     from webui import emulator_server, targets
 
-    # riscv32 and not cortexm0: every board watched here is an ESP32.
-    target = targets.find("riscv32")
+    target = targets.find(core)
     if target is None or not target.selectable:
-        pytest.skip("riscv32 is not built; run python tools/build_core.py")
+        pytest.skip(f"{core} is not built; run python tools/build_core.py")
     server = emulator_server.build_server("127.0.0.1", 0)
     thread = threading.Thread(target=server.serve_forever, daemon=True)
     thread.start()
@@ -799,9 +826,10 @@ def test_the_page_drives_a_sketch_through_the_server(tmp_path):
     try:
         host, port = server.server_address[:2]
         base = f"http://{host}:{port}"
-        for board, pin_in, pin_out in WATCHED:
+        for board, pin_in, pin_out, mode, rail in rows:
             try:
-                built = compiler.build(board, ECHO_SKETCH.format(input=pin_in, output=pin_out))
+                built = compiler.build(
+                    board, ECHO_SKETCH.format(input=pin_in, output=pin_out, mode=mode))
             except compiler.ToolchainMissing as exc:
                 pytest.skip(str(exc))
             assert built.ok, (board, built.diagnostics)
@@ -816,20 +844,47 @@ def test_the_page_drives_a_sketch_through_the_server(tmp_path):
             directory = tmp_path / str(len(watched))
             directory.mkdir()
             got = run_page(directory, END_TO_END, {
-                "server": base, "board": board, "input": pin_in, "output": pin_out})
+                "server": base, "board": board, "input": pin_in, "output": pin_out, "rail": rail})
             record = [levels.get(pin_in) for _, levels, _volts, _devices
                       in server.RequestHandlerClass.boards.session.inputs]
-            watched[board] = (got["seen"], got["warned"], record)
+            watched[board, rail] = (got["seen"], got["warned"], record)
     finally:
         server.shutdown()
         server.server_close()
         thread.join(timeout=5)
+    return watched
+
+
+def test_the_page_drives_a_sketch_through_the_server(tmp_path):
+    """**The slice, watched.** On each board in `WATCHED`, a sketch compiled
+    for it and loaded on a real server copies an input, pulled up, to an
+    output. The page's own code draws the board from `/api/board/pins`, puts
+    a 220 ohm resistor on the bench and wires it from the input to GND:
+    `circuit.js` solves the input low, `board3d.js` posts it, and the next
+    state poll reads the output low. Unwired, the input is open again, the
+    pull-up wins, and the output goes high. The session's record holds
+    exactly the drives the page made, in order."""
+    # riscv32 and not cortexm0: every board watched here is an ESP32.
+    watched = echoed(tmp_path, "riscv32",
+                     [(*row, "INPUT_PULLUP", "GND") for row in WATCHED])
     for board, (seen, warned, record) in watched.items():
         assert seen == ["high", "low", "high"], (board, seen)
         assert warned == [], (board, warned)
         assert record == ["open", "low", "open"], (board, record)
 
 
+def test_the_page_drives_an_uno_sketch_through_the_server(tmp_path):
+    """The same slice on the Arduino Uno (OH-444), from pin 2 to pin 13: a
+    pulled-up input wired to ground, which is a button held down, and a plain
+    one wired to 5 V, which reads low again once it is let go."""
+    watched = echoed(tmp_path, "avr", [
+        ("Arduino Uno", "2", "13", "INPUT_PULLUP", "GND"),
+        ("Arduino Uno", "2", "13", "INPUT", "5V")])
+    assert watched == {
+        ("Arduino Uno", "GND"): (["high", "low", "high"], [], ["open", "low", "open"]),
+        ("Arduino Uno", "5V"): (["low", "high", "low"], [], ["open", "high", "open"])}
+
+
 # --- a voltage, end to end (OH-161 step 4) -----------------------------------
 
 #: Prints each code `analogRead(A0)` gives that differs from the last.
diff --git a/tests/webui/test_board_run.py b/tests/webui/test_board_run.py
index 1fa17b85..4c7819f4 100644
--- a/tests/webui/test_board_run.py
+++ b/tests/webui/test_board_run.py
@@ -1199,9 +1199,9 @@ def test_a_pad_that_reaches_no_gpio_is_refused_with_the_pads_that_do():
 
 
 def test_two_labels_of_one_gpio_driven_two_ways_are_refused(monkeypatch):
-    """No XIAO here names one GPIO twice, and an Uno's `A4` and `SDA` do:
-    the day such a board reads its inputs, the two must agree. A second
-    label for GPIO3 stands in for it."""
+    """No XIAO here names one GPIO twice, and an Uno's `A4` and `SDA` do, so
+    the two must agree. A second label for GPIO3 stands in for it;
+    `tests/avr/test_arduino_sketch.py` drives the Uno's own."""
     monkeypatch.setitem(esp32c3.HEADER, "ALSO_D1", esp32c3.HEADER["D1"])
     with c3_session() as session:
         session.drive({"D1": "high", "ALSO_D1": "high"})
@@ -1450,23 +1450,26 @@ def test_two_labels_of_one_gpio_held_at_two_voltages_are_refused(monkeypatch):
         str(caught.value))
 
 
-def test_every_description_that_reads_input_converts_a_voltage_too():
-    """**The page posts volts wherever it posts levels**: `circuit.js`
-    answers both on a board whose supply states input levels, which is
-    exactly where the description reads input
-    (`test_a_supply_states_input_levels_exactly_where_its_board_reads_input`).
-    So a description with `drive_pins` and no `hold_volts` would have every
-    post the page made refused, levels and all. Held over the catalogue;
-    the XIAO ESP32-C5 joined at OH-161's step 4, before which this failed
-    on it, and the bench test on the C5 with it."""
-    checked = []
+def test_the_page_is_told_whether_its_board_converts_a_voltage_and_has_a_bus():
+    """**The page posts volts and devices only where its supply's `adc` and
+    `i2c` allow it** (OH-444): `drive` refuses a whole post, levels and all,
+    for one voltage with no `hold_volts` to hold it or one device with no
+    `hold_bus`. So what the page is sent has to be what the description has.
+    Held over every catalogue board whose description reads input."""
+    from webui import pinmap
+
+    told = {}
     for board in catalogue.catalogue():
         description = api.description_for(board.name)
         if getattr(description, "drive_pins", None) is None:
             continue
-        assert getattr(description, "hold_volts", None) is not None, board.name
-        checked.append(board.name)
-    assert {"XIAO-ESP32-C3-DIP", "XIAO-ESP32-C5-DIP", "XIAO-ESP32-C6-DIP"} <= set(checked), checked
+        supply = api.supply_view(board.name, description, pinmap.load(board.name))
+        assert (supply["adc"], supply["i2c"]) == (
+            hasattr(description, "hold_volts"), hasattr(description, "hold_bus")), board.name
+        told[board.name] = (supply["adc"], supply["i2c"])
+    for board in ("XIAO-ESP32-C3-DIP", "XIAO-ESP32-C5-DIP", "XIAO-ESP32-C6-DIP"):
+        assert told[board] == (True, True), told
+    assert "Arduino Uno" in told, told
 
 
 def test_every_gpio_a_drive_resolves_is_a_pad_its_description_accepts():
@@ -1490,7 +1493,7 @@ def test_every_gpio_a_drive_resolves_is_a_pad_its_description_accepts():
         outside = {name: gpio for name, gpio in table.items() if gpio not in pads}
         assert not outside, (board.name, outside)
         checked.append(board.name)
-    assert {"XIAO-ESP32-C3-DIP", "XIAO-ESP32-C5-DIP", "XIAO-ESP32-C6-DIP",
+    assert {"XIAO-ESP32-C3-DIP", "XIAO-ESP32-C5-DIP", "XIAO-ESP32-C6-DIP", "Arduino Uno",
             "Adafruit QT Py ESP32-C3", "SparkFun Thing Plus ESP32-C5"} <= set(checked), checked
 
 
@@ -2093,27 +2096,6 @@ def test_the_route_answers_the_devices_it_recorded(live_server):
     assert said["devices"] == {}, said
 
 
-def test_every_description_whose_supply_states_input_levels_has_a_bus():
-    """`circuit.js` reports a device only on a board whose supply states both
-    input levels -- the same boards whose descriptions read input -- and the
-    page posts it to whichever of them is running. A description that stated
-    the levels and had no `hold_bus` would be refused every post by name."""
-    import importlib
-    import pkgutil
-
-    from webui import boards
-
-    reading = []
-    for module in pkgutil.iter_modules(boards.__path__):
-        description = importlib.import_module(f"webui.boards.{module.name}")
-        supply = getattr(description, "SUPPLY", None)
-        if isinstance(supply, dict) and {"input_high_volts", "input_low_volts"} <= set(supply):
-            reading.append(module.name)
-            assert callable(getattr(description, "hold_bus", None)), (
-                f"{module.name} states input levels and has no hold_bus")
-    assert {"esp32c3", "esp32c5", "esp32c6"} <= set(reading), reading
-
-
 def test_a_device_with_a_key_the_drive_does_not_read_is_refused_by_name_and_changes_nothing():
     """**A key the drive ignores is a key the record keeps.** The record is
     built from the validated fields only, so an unknown one is refused with
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 2788eeef..ce36ddba 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -51,6 +51,7 @@ CIRCUIT = (pathlib.Path(__file__).resolve().parents[2]
 UNO = {
     "chip": "ATmega328P", "volts": 5.0, "sourceOhms": 40.0, "sinkOhms": 45.0,
     "ratedAmps": 0.020, "absoluteAmps": 0.040,
+    "inputHighVolts": 3.0, "inputLowVolts": 1.5,
 }
 
 #: A 5 mm LED as `tools/import_3d_model.py`'s `LED_ELECTRICAL` describes it.
@@ -1947,17 +1948,46 @@ def test_an_input_reached_only_through_a_diode_that_is_off_is_open(tmp_path):
 
 
 def test_a_board_whose_supply_states_no_input_levels_gets_no_inputs(tmp_path):
-    """The Uno's `SUPPLY` states no input levels, and its description reads
-    no input -- its `PINx` are a stored zero -- so there is nothing to hold a
-    voltage against and nowhere to send one. Pin 11 is an input and wired to
-    ground, and the map is still empty, so the page posts nothing."""
-    got = run(tmp_path, bench("""[
-        {pad: "11", part: 0, terminal: "lead A"},
-        {pad: "GND", part: 0, terminal: "lead B"},
-    ]""", parts="[RESISTOR]") + """
-        console.log(JSON.stringify(report.inputs));
+    """A supply that states no input levels is a board whose description
+    reads no input, so there is nothing to hold a voltage against and nowhere
+    to send one. Pin 11 is an input and wired to ground, and the map is empty
+    without the two levels, so the page posts nothing. **With them, which is
+    the Uno's own supply since OH-444, the same bench reads it low.**"""
+    got = run(tmp_path, """
+        const wires = [{pad: "11", part: 0, terminal: "lead A"},
+                       {pad: "GND", part: 0, terminal: "lead B"}];
+        const {inputHighVolts, inputLowVolts, ...silent} = UNO;
+        console.log(JSON.stringify([silent, UNO].map((supply) =>
+          analyse({supply, pads: PADS, parts: [RESISTOR], wires}).inputs["11"] ?? null)));
     """)
-    assert got == {}
+    assert got == [None, "low"], got
+
+
+def test_a_board_that_converts_no_voltage_is_told_its_levels_and_no_volts(tmp_path):
+    """**`adc` false** (OH-444): the server refuses a whole post for one
+    voltage its board cannot hold, so none is answered, and the note on a pad
+    between the two levels promises no `analogRead`. The levels are the same
+    either way, and a supply that says nothing of `adc` converts."""
+    got = run(tmp_path, """
+        const pads = [{name: "5V", state: "unknown"}, {name: "GND", state: "unknown"},
+                      {name: "2", state: "input"}, {name: "3", state: "input"}];
+        const wires = [{pad: "5V", part: 0, terminal: "lead A"},
+                       {pad: "2", part: 0, terminal: "lead B"},
+                       {pad: "2", part: 1, terminal: "lead A"},
+                       {pad: "GND", part: 1, terminal: "lead B"},
+                       {pad: "3", part: 2, terminal: "lead A"},
+                       {pad: "GND", part: 2, terminal: "lead B"}];
+        console.log(JSON.stringify([{...UNO, adc: false}, UNO].map((supply) => {
+          const {inputs, volts, note} = analyse(
+            {supply, pads, parts: [RESISTOR, RESISTOR, RESISTOR], wires});
+          return {inputs, volts, note};
+        })));
+    """)
+    without, with_adc = got
+    assert without["inputs"] == with_adc["inputs"] == {"2": "open", "3": "low"}, got
+    assert without["volts"] == {} and with_adc["volts"] == {"2": 2.5, "3": 0}, got
+    assert "is told nothing drives it." in without["note"], without
+    assert "analogRead" not in without["note"] and "analogRead" in with_adc["note"], got
 
 
 # --- and the voltage itself, for an ADC (OH-161 step 4) ----------------------
@@ -2035,8 +2065,8 @@ def test_an_input_the_solve_did_not_decide_carries_no_voltage(tmp_path):
 
 def test_a_bench_that_does_not_solve_and_a_board_that_reads_nothing_carry_no_voltage(tmp_path):
     """A short across two supplies answers `ok` false, and there the levels
-    are unknown and so is every voltage; the Uno's supply states no input
-    levels, so it has no inputs and no voltages to carry."""
+    are unknown and so is every voltage; a supply that states no input
+    levels, the Uno's with its two gone, has no inputs and no voltages."""
     got = run(tmp_path, xiao("""[
         {pad: "3V3_OUT", part: 0, terminal: "lead A"},
         {pad: "D1", part: 0, terminal: "lead B"},
@@ -2047,7 +2077,8 @@ def test_a_bench_that_does_not_solve_and_a_board_that_reads_nothing_carry_no_vol
     ]""", parts="[RESISTOR, RESISTOR, RESISTOR]") + bench("""[
         {pad: "11", part: 0, terminal: "lead A"},
         {pad: "GND", part: 0, terminal: "lead B"},
-    ]""", parts="[RESISTOR]").replace("const report", "const uno") + """
+    ]""", parts="[RESISTOR]").replace("const report", "const {inputHighVolts, "
+        "inputLowVolts, ...silent} = UNO; const uno").replace("supply: UNO", "supply: silent") + """
         console.log(JSON.stringify({ok: report.ok, volts: report.volts,
                                     uno: uno.volts}));
     """)
@@ -2125,7 +2156,7 @@ def test_a_supply_states_input_levels_exactly_where_its_board_reads_input():
         assert reads == states, (board.name, description.__name__, reads, states)
         seen[description.__name__] = states
     assert seen.get("webui.boards.esp32c3") is True, seen
-    assert seen.get("webui.boards.atmega328p") is False, seen
+    assert seen.get("webui.boards.atmega328p") is True, seen
 
 
 def test_two_pads_of_one_rail_are_one_supply(tmp_path):
@@ -2377,15 +2408,25 @@ def test_a_bench_that_does_not_solve_states_no_device(tmp_path):
     assert got == {"ok": False, "device": None}, got
 
 
-def test_a_board_whose_supply_states_no_input_levels_states_no_device(tmp_path):
-    """The Uno's supply states no input levels and its description reads no
-    input, so there is no bus to state a device to: the part is wired in
-    full and has none, as nothing is posted for an Uno's inputs."""
+def test_a_device_on_a_board_with_no_bus_to_state_it_to_says_which_it_lacks(tmp_path):
+    """A fully wired MCP9808 is stated only to a board that can hold one.
+    With no input levels no bus is modelled; with `i2c` false, which is what
+    the Uno's supply is sent as, the description puts no device on one
+    (OH-444). Each says so in the part's own reason, and neither states a device, because
+    the server refuses a whole post for one it has no bus for."""
     got = run(tmp_path, """
-        const report = analyse({supply: UNO, pads: BUS, parts: [MCP9808], wires: MCP_WIRES});
-        console.log(JSON.stringify(report.parts[0].device));
+        const {inputHighVolts, inputLowVolts, ...silent} = C3;
+        console.log(JSON.stringify([silent, {...C3, i2c: false}, C3].map((supply) => {
+          const {device, reason} = analyse(
+            {supply, pads: BUS, parts: [MCP9808], wires: MCP_WIRES}).parts[0];
+          return {device, reason};
+        })));
     """)
-    assert got is None, got
+    silent, busless, bus = got
+    assert silent["device"] is None and "no input levels" in silent["reason"], silent
+    assert busless["device"] is None and "no I2C bus" in busless["reason"], busless
+    assert "no input levels" not in busless["reason"], busless
+    assert bus["device"] is not None, bus
 
 
 def test_an_i2c_device_model_without_its_input_ratios_is_refused_with_what_it_states(tmp_path):
@@ -2465,16 +2506,6 @@ def test_the_high_threshold_is_rounded_where_it_rounds_up(tmp_path):
     assert got["device"]["address_pins"]["A1"] == "high", got
 
 
-def test_a_device_on_a_board_that_states_no_input_levels_says_so(tmp_path):
-    """The Uno's supply states no input levels, so no bus is modelled; a
-    fully wired MCP9808 there said nothing at all (an empty reason)."""
-    got = run(tmp_path, """
-        const report = analyse({supply: UNO, pads: BUS, parts: [MCP9808], wires: MCP_WIRES});
-        console.log(JSON.stringify(report.parts[0].reason));
-    """)
-    assert "no input levels" in got and "bus" in got, got
-
-
 def test_a_stated_device_is_unanswerable_whatever_state_its_pads_are_in(tmp_path):
     """**It has no lens and no current**, so its drive is the word nobody can
     answer for, and its reason is the device's own and not the "no published
diff --git a/webui/api.py b/webui/api.py
index b5894f82..16d94774 100644
--- a/webui/api.py
+++ b/webui/api.py
@@ -959,9 +959,15 @@ def level_keys(board: str, description: types.ModuleType | None,
     return frozenset(description.HEADER)
 
 
+#: What a description's `HEADER` resolves a pad name to, and what its
+#: `drive_pins`, `hold_volts` and `hold_bus` are told: a GPIO's number, or on
+#: an AVR a port letter and a bit (OH-444).
+Pad = int | tuple[str, int]
+
+
 def drive_table(board: str, description: types.ModuleType,
-                layout: pinmap.PinMap | None) -> dict[str, int]:
-    """Each name `BoardSession.drive` accepts, and the GPIO it drives: on a
+                layout: pinmap.PinMap | None) -> dict[str, Pad]:
+    """Each name `BoardSession.drive` accepts, and the pad it drives: on a
     manifest row, its own board file's pads with a `chip_index`, keyed by
     `header_key(pad.label, {})`; elsewhere the description's `HEADER`.
 
@@ -1047,9 +1053,20 @@ def supply_view(board: str, description: types.ModuleType | None,
     it by. So `pad_ohms` goes out as `pins`, name -> `source_ohms` and
     `sink_ohms`, resolved through `drive_table`, the table `drive` resolves
     the same names with. A pad not in it drives at the supply's own two.
+
+    **`adc` and `i2c` say what the description can be told beside a level**
+    (OH-444): whether it has a `hold_volts` and a `hold_bus`. `drive` refuses
+    a whole post for one voltage or one device the board has nowhere to put,
+    a button's level with it, so the page has to know before it posts. Read
+    off the description and never written in a `SUPPLY`, where they could
+    disagree with it.
     """
     supply = getattr(description, "SUPPLY", None)
-    if supply is None or "pad_ohms" not in supply:
+    if supply is None:
+        return None
+    supply = {**supply, "adc": callable(getattr(description, "hold_volts", None)),
+              "i2c": callable(getattr(description, "hold_bus", None))}
+    if "pad_ohms" not in supply:
         return supply
     by_gpio = supply["pad_ohms"]
     pins = {name: {"source_ohms": by_gpio[gpio][0], "sink_ohms": by_gpio[gpio][1]}
@@ -1579,8 +1596,8 @@ class BoardSession:
                 f"{self.board}: no board file under webui/boards/ gives its "
                 f"pads a GPIO, so no name can be resolved to drive")
         gpios = drive_table(self.board, self.runtime.description, layout)
-        driven: dict[int, bool] = {}
-        by_gpio: dict[int, str] = {}
+        driven: dict[Pad, bool] = {}
+        by_gpio: dict[Pad, str] = {}
         for label, level in levels.items():
             if level not in DRIVE_LEVELS:
                 raise ValueError(
@@ -1596,8 +1613,8 @@ class BoardSession:
             gpio = gpios[label]
             if gpio in driven and driven[gpio] != (level == "high"):
                 raise ValueError(
-                    f"{self.board}: {by_gpio[gpio]!r} and {label!r} are both "
-                    f"GPIO{gpio}, driven {levels[by_gpio[gpio]]!r} and {level!r}")
+                    f"{self.board}: {by_gpio[gpio]!r} and {label!r} are one "
+                    f"GPIO, driven {levels[by_gpio[gpio]]!r} and {level!r}")
             driven[gpio] = level == "high"
             by_gpio[gpio] = label
         holder = getattr(self.runtime.description, "hold_volts", None)
@@ -1609,8 +1626,8 @@ class BoardSession:
             raise ValueError(
                 f"{self.board}: its description converts no voltage, so none "
                 f"can be held on its pads: {reprlib.repr(dict(volts))}")
-        held: dict[int, float] = {}
-        held_by: dict[int, str] = {}
+        held: dict[Pad, float] = {}
+        held_by: dict[Pad, str] = {}
         for label, value in volts.items():
             refusal = (f"{self.board}: {reprlib.repr(label)} held at {reprlib.repr(value)}; "
                        f"a pad is held at a finite number of volts, 0 or more")
@@ -1632,8 +1649,8 @@ class BoardSession:
             gpio = gpios[label]
             if gpio in held and held[gpio] != as_float:
                 raise ValueError(
-                    f"{self.board}: {held_by[gpio]!r} and {label!r} are both "
-                    f"GPIO{gpio}, held at {held[gpio]!r} and {reprlib.repr(value)} V")
+                    f"{self.board}: {held_by[gpio]!r} and {label!r} are one "
+                    f"GPIO, held at {held[gpio]!r} and {reprlib.repr(value)} V")
             held[gpio] = as_float
             held_by[gpio] = label
         wired, recorded = self._wired_devices(devices, gpios)
@@ -1667,8 +1684,8 @@ class BoardSession:
     DEVICE_ID_LENGTH = 64
 
     def _wired_devices(self, devices: typing.Mapping[str, typing.Mapping[str, object]] | None,
-                       gpios: typing.Mapping[str, int],
-                       ) -> tuple[dict[str, tuple[int, int, mcp9808.Mcp9808]],
+                       gpios: typing.Mapping[str, Pad],
+                       ) -> tuple[dict[str, tuple[Pad, Pad, mcp9808.Mcp9808]],
                                   dict[str, dict[str, object]]]:
         """Validate every device and build the parts to wire, touching
         nothing: (id -> (sda_gpio, scl_gpio, part), id -> the record's entry).
@@ -1689,9 +1706,9 @@ class BoardSession:
                 f"{reprlib.repr(devices)}")
         if devices and getattr(self.runtime.description, "hold_bus", None) is None:
             raise ValueError(
-                f"{self.board}: its description has no I2C bus, so no device can be "
-                f"wired to its pads: {reprlib.repr(sorted(map(str, devices)))}")
-        wired: dict[str, tuple[int, int, mcp9808.Mcp9808]] = {}
+                f"{self.board}: its description has no I2C bus to put a device "
+                f"on, so none can be wired to its pads: {reprlib.repr(sorted(map(str, devices)))}")
+        wired: dict[str, tuple[Pad, Pad, mcp9808.Mcp9808]] = {}
         recorded: dict[str, dict[str, object]] = {}
         for name, device in devices.items():
             if not isinstance(name, str) or not name:
@@ -1727,7 +1744,7 @@ class BoardSession:
             if pads[0] == pads[1]:
                 raise ValueError(
                     f"{where} has sda {device['sda']!r} and scl {device['scl']!r} on "
-                    f"one GPIO, {pads[0]}")
+                    "one GPIO")
             vdd, celsius = (self._finite(where, field, device.get(field))
                             for field in ("vdd", "celsius"))
             if vdd < 0:
diff --git a/webui/boards/atmega328p.py b/webui/boards/atmega328p.py
index 49702807..6c175dae 100644
--- a/webui/boards/atmega328p.py
+++ b/webui/boards/atmega328p.py
@@ -72,7 +72,7 @@ read the *electrical level on the pins*: a pin driven as an output follows its
 `PORTx`, and an input follows whatever is wired to it, or its pull-up. They
 used to be stored zeroes, so `digitalRead` answered low about every pin
 whatever was on it. `map_port` in `core/avr` answers for them now, and
-`drive_gpio` below says what is wired to the header.
+`drive_pins` below says what is wired to the header.
 
 **A pad the USART, a timer or the TWI holds is still read from its port.** The
 pads in `USART_PINS`, `TIMER_PINS` and `TWI_PINS` are `unknown` to `pin_states`
@@ -475,6 +475,10 @@ PIN_NAMES: dict[str, str] = {
     label: f"P{port}{bit}" for label, (port, bit) in HEADER.items()
 }
 
+#: The pads `drive_pins` accepts, as `HEADER` gives them: the port and the bit.
+#: The name is the ESP32 descriptions', which `webui/api.py`'s drive shares.
+IO_MUX_PADS: frozenset[tuple[str, int]] = frozenset(HEADER.values())
+
 #: What a pin of this part can actually drive, so that a circuit can be solved.
 #:
 #: **Read out of the PDFs on 2026-08-27, not recalled.** `webui/api.py` sends
@@ -493,8 +497,9 @@ PIN_NAMES: dict[str, str] = {
 #: `volts` is a fact about the BOARD and the rest are facts about the chip.
 #: They are together because the Arduino Uno is the only ATmega328P board here
 #: and splitting them would be a second file to keep in step for no reader's
-#: benefit -- but the day a 3.3 V ATmega328P board arrives, `volts` is the
-#: field that moves and the two 3 V rows quoted below are what it moves to.
+#: benefit -- but the day a 3.3 V ATmega328P board arrives, `volts` moves, the
+#: two 3 V rows quoted below are what it moves to, and the two input levels,
+#: which are fractions of VCC, move with it.
 SUPPLY: dict[str, object] = {
     "chip": "ATmega328P",
     "volts": 5.0,
@@ -502,6 +507,8 @@ SUPPLY: dict[str, object] = {
     "sink_ohms": 45.0,
     "rated_amps": 0.020,
     "absolute_amps": 0.040,
+    "input_high_volts": 3.0,
+    "input_low_volts": 1.5,
     "cited": {
         "volts": (
             "Arduino's own tech specs for the UNO R3, `I/O Voltage: 5V` under "
@@ -537,6 +544,18 @@ SUPPLY: dict[str, object] = {
             "`DC Current per I/O Pin . . . 40.0mA`. A stress rating -- the "
             "page above it says operation at these conditions is not implied"
         ),
+        "input_high_volts": (
+            "0.6 * 5.0. DS40002061B Table 30-1 on page 322: VIH, Input High "
+            "Voltage, except XTAL1 and RESET pins, min 0.6 VCC at "
+            "VCC = 2.4 V - 5.5 V. Note 2 on page 323: the minimum is the "
+            "lowest value where the pin is ensured to be read as high"
+        ),
+        "input_low_volts": (
+            "0.3 * 5.0. Same table and page: VIL, Input Low Voltage, except "
+            "XTAL1 and RESET pin, max 0.3 VCC at VCC = 2.4 V - 5.5 V. Note 1 "
+            "on page 323: the maximum is the highest value where the pin is "
+            "ensured to be read as low"
+        ),
     },
 }
 
@@ -658,7 +677,7 @@ def install(cpu: Cpu) -> None:
         cpu.map_port(pin=pin, direction=direction, output=output)
 
 
-def drive_gpio(
+def drive_pins(
     cpu: Cpu, levels: typing.Mapping[tuple[str, int], bool]
 ) -> None:
     """Hold the pins in `levels` at those levels from outside the chip.
@@ -670,12 +689,8 @@ def drive_gpio(
     A whole statement, not an edit: a pin left out of `levels` is no longer
     driven, and reads its pull-up or low. A pin that is not on the header is
     refused.
-
-    Named `drive_gpio` and not `drive_pins` because `webui/api.py` offers a
-    board's `drive_pins` to the page, and the page's bench needs more than
-    this board states yet (OH-444).
     """
-    unknown = set(levels) - set(HEADER.values())
+    unknown = set(levels) - IO_MUX_PADS
     if unknown:
         raise ValueError(f"no header pin of the Uno is {sorted(unknown, key=repr)}")
     for letter, (pin, _, _) in PORTS.items():
diff --git a/webui/static/board3d.js b/webui/static/board3d.js
index 7897eb47..3320b6a7 100644
--- a/webui/static/board3d.js
+++ b/webui/static/board3d.js
@@ -2098,6 +2098,10 @@ function supplyOf(layout) {
     typical: spec.typical === true,
     inputHighVolts: spec.input_high_volts ?? null,
     inputLowVolts: spec.input_low_volts ?? null,
+    //: Whether the board's description can be told a voltage, and a device on
+    //: a bus (OH-444). `webui/api.py`'s `supply_view` always sends both.
+    adc: spec.adc !== false,
+    i2c: spec.i2c !== false,
     //: The pads that drive unlike the rest, by the name the page drives them
     //: by -- `webui/api.py`'s `supply_view` resolves them (OH-161).
     pins: Object.fromEntries(Object.entries(spec.pins ?? {}).map(
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 6452f38a..40308ded 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -78,7 +78,11 @@
 // solved voltage, which is what an ADC on that pin converts. A pad "open"
 // because nothing reaches it, or because a value nobody published would
 // decide it, carries none: the board's description says what a pin held at
-// nothing converts to. `board3d.js` posts it beside the levels.
+// nothing converts to. `board3d.js` posts it beside the levels. A board whose
+// supply says `adc` is false has nothing that converts one, so `volts` stays
+// empty there and the levels are posted alone: the server refuses a whole
+// post for a voltage its board cannot hold (OH-444). `i2c` false says the
+// same of a device on a bus.
 //
 // **And a bench that does not solve -- a short across two supplies, a solve
 // that does not settle -- answers every input "open" with `ok` false.** There
@@ -405,7 +409,9 @@ export function milliamps(amps) {
  *           or null for a board that publishes no electrical model; and
  *           `typical`, `inputHighVolts`, `inputLowVolts` and `pins` -- pad
  *           name -> `{sourceOhms, sinkOhms}` -- where the board states them
- *           (OH-161)
+ *           (OH-161); and `adc` and `i2c`, false where the board converts no
+ *           voltage or puts no device on a bus, and taken as true where
+ *           absent (OH-444)
  *   pads    `[{name, state}]` — the four states `webui/api.py` defines
  *   parts   `[{label, model}]` — index is the identity, `model` may be null
  *   wires   `[{pad, part, terminal}]` — `part` is an index into `parts`
@@ -419,7 +425,8 @@ export function milliamps(amps) {
  * for every pad in state `input`, on a board whose supply states both input
  * levels, and empty on any other: the file header says what each word
  * means. `volts` is pad name -> solved volts for each of those pads whose
- * node the solve decided, and empty wherever `ok` is false.
+ * node the solve decided, and empty wherever `ok` is false or the supply's
+ * `adc` is.
  */
 export function analyse(bench) {
   const report = bench.parts.map((part) => (part.destroyed ? {
@@ -443,6 +450,7 @@ export function analyse(bench) {
   // board description that reads input to send it to.
   const supply = bench.supply;
   const reads = supply?.inputHighVolts != null && supply?.inputLowVolts != null;
+  const hasBus = reads && supply.i2c !== false;
   const inputs = {};
   for (const pad of bench.pads) {
     if (reads && pad.state === "input") inputs[pad.name] = "open";
@@ -692,6 +700,9 @@ export function analyse(bench) {
       if (!reads) {
         entry.reason = "this board states no input levels, so no I2C bus is " +
                        "modelled and nothing is stated of this device";
+      } else if (!hasBus) {
+        entry.reason = "this board's description has no I2C bus to put a " +
+                       "device on, so nothing is stated of this one";
       }
       continue;
     }
@@ -863,9 +874,8 @@ export function analyse(bench) {
   }
   notes.push(...readInputs(supply, inputs, volts, nodeOf, solved, grouped,
                            blindGroups));
-  // Only where the board has a bus to state a device to: its supply states
-  // the input levels, as its description reads input and holds a bus.
-  if (reads) {
+  // Only where the board has a bus to state a device to.
+  if (hasBus) {
     notes.push(...readDevices(bench, report, wiring, nodeOf, solved, grouped,
                               blindGroups));
   }
@@ -897,9 +907,11 @@ export function analyse(bench) {
  *
  * **Every decided voltage goes into `volts` as well**, between the levels or
  * past one (step 4): it is what an ADC converts, and a divider's midpoint is
- * exactly the voltage a digital input cannot read.
+ * exactly the voltage a digital input cannot read. Not on a board whose
+ * supply says `adc` is false, where nothing converts one (OH-444).
  */
 function readInputs(supply, inputs, volts, nodeOf, solved, grouped, blindGroups) {
+  const converts = supply.adc !== false;
   const between = [];
   const blind = [];
   for (const name of Object.keys(inputs)) {
@@ -908,7 +920,7 @@ function readInputs(supply, inputs, volts, nodeOf, solved, grouped, blindGroups)
     if (group !== null && blindGroups.has(group)) { blind.push(name); continue; }
     if (!grouped.decided(at)) continue;
     const solvedVolts = solved.volts[at];
-    volts[name] = Math.round(solvedVolts * MICROVOLTS) / MICROVOLTS;
+    if (converts) volts[name] = Math.round(solvedVolts * MICROVOLTS) / MICROVOLTS;
     if (solvedVolts >= supply.inputHighVolts) inputs[name] = "high";
     else if (solvedVolts <= supply.inputLowVolts) inputs[name] = "low";
     else between.push(`${name} is at ${solvedVolts.toFixed(2)} V`);
@@ -918,9 +930,9 @@ function readInputs(supply, inputs, volts, nodeOf, solved, grouped, blindGroups)
     notes.push(`${between.join(" and ")}, between the ${supply.inputLowVolts} V ` +
                `the ${supply.chip} is guaranteed to read as low and the ` +
                `${supply.inputHighVolts} V it is guaranteed to read as high, so ` +
-               `the board's digital input is told nothing drives it -- and an ` +
-               `analogRead of it, where the pin has an ADC channel, samples ` +
-               `that voltage.`);
+               `the board's digital input is told nothing drives it` +
+               (converts ? ` -- and an analogRead of it, where the pin has an ` +
+                           `ADC channel, samples that voltage.` : `.`));
   }
   if (blind.length) {
     notes.push(`${blind.join(" and ")} would read whatever a part with no ` +
@@ -934,7 +946,7 @@ function readInputs(supply, inputs, volts, nodeOf, solved, grouped, blindGroups)
  * What the bench states of each I2C device on it, into `report[i].device`, and
  * the bench-note sentences for a device that cannot be stated (OH-161 step 5).
  * Called by `analyse` only once the circuit has solved, and only on a board
- * whose supply states input levels -- the boards whose descriptions hold a bus.
+ * whose supply states input levels and does not say `i2c` is false.
  *
  * A device is stated when everything the board needs to place it is decided:
  * `sda` and `scl` are the one board pad each line's net reaches (by wires
diff --git a/webui/static/parts.js b/webui/static/parts.js
index 4cb194f6..88051c38 100644
--- a/webui/static/parts.js
+++ b/webui/static/parts.js
@@ -17,18 +17,15 @@
 // one leg on D13 and the other in mid-air came on. A pin state is now one
 // input to a circuit rather than an answer about a part.
 //
-// The other direction is a genuinely different piece of work. A button pulling
-// a pin low would have to reach `PINB`, `PINC` and `PIND` on an AVR and
-// `PORT_IN` on a SAMD21, and `webui/boards/atmega328p.py` already records that
-// all of those return the stored zero rather than the electrical level. OH-73
-// says so in as many words and leaves it to its own ticket.
-//
-// **On the three ESP32s that work is done (OH-161), and still not here.**
-// Their descriptions read `GPIO_IN`, so `circuit.js` solves what the bench
-// puts on each input and `board3d.js` posts it to the board: a resistor from
-// an input to ground on a XIAO ESP32-C3 changes what its `digitalRead` sees.
-// A part is still only a consumer; the solve and the post are the parts of
-// the page that drive a pin.
+// The other direction is a genuinely different piece of work, and it is not
+// here either. On a board whose description reads its pins -- the three ESP32s
+// (OH-161), and the Uno, whose `PINB`, `PINC` and `PIND` read the pads since
+// OH-435 -- `circuit.js` solves what the bench puts on each input and
+// `board3d.js` posts it to the board (OH-444): a resistor from an input to
+// ground changes what its `digitalRead` sees. A SAMD21's `IN` is unmapped, so
+// a sketch that reads it stops there and nothing is posted. A part is still
+// only a consumer; the solve and the post are the parts of the page that
+// drive a pin.
 //
 // ## The part is a real part
 //
```

**Note 2026-12-24:** No blocker MOI can check, per MOI's blocked sweep: MOI cannot tell what it waits on: The ticket is cut off at the third milestone, so the rest of its done-criteria are not visible. The only blocker it names is OH-161, and the newer parts.js comment in the diff describes OH-161's ESP32 work as done, so that hold looks lifted. The diff also shows OH-444's changes already in the tree,. The sweep rechecks it on 2026-12-31; a note naming what it waits on (a ticket, an owner decision or an outside dependency) is read before then, and if its rechecks find no change it goes to the owner to close.

**Note 2027-01-02:** No blocker MOI can check, per MOI's blocked sweep: MOI cannot tell what it waits on: The ticket's only stated block was OH-161, and the latest diff rewrites the parts.js comment to say OH-161's ESP32 work is done, so that wait appears cleared. The milestone list is cut off in the middle, so I cannot tell what work remains or whether anything else blocks it. The sweep rechecks it on 2027-01-09; a note naming what it waits on (a ticket, an owner decision or an outside dependency) is read before then, and if its rechecks find no change it goes to the owner to close.
