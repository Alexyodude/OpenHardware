---
id: OH-471
title: The page's bench leaves out a pad's pull-up, so a resistor to ground reads
  0 V
status: blocked
priority: P2
owner: worker/oh-471
created: '2026-12-24'
---

A person who puts a resistor from a pad to ground, under a sketch that has set
that pad to `INPUT_PULLUP`, gets the wrong voltage from the page. The part's
pull-up and the resistor are a divider. The page's bench leaves the pull-up out,
solves the resistor alone, and answers 0 V.

`webui/static/circuit.js` says so itself, in `analyse`: an `input` pad "stamps
nothing", and "Its pull-up is not modelled and this is the one place that would
change if it were."

## What was measured

`analyse` under node, through `tests/webui/test_circuit.py`'s own `run`, with
pad D1 `input` and one 10 kohm resistor from D1 to GND, on the C3's supply:

```
{"ok": true, "inputs": {"D1": "low"}, "volts": {"D1": 0}, "note": null}
```

The state the page is given for a pad is the one word `input`
(`webui/api.py`, the pads list), whether or not the pull-up is on. So the bench
cannot tell the two cases apart, and its answer is right for only one of them.

With a pull-up R to a supply V, the pad sits at V * 10k / (10k + R). The page
posts what it solves to the ADC, so `analogRead` reads the wrong code too.

## Why it is worth a ticket

OH-458 gives the simulated Uno's pad one rule: a voltage held on it wins over the
pull-up, because the voltage is taken to be the solved one, with the pull-up
already in it. That holds for a stiff source, a supply or a potentiometer well
under the pull-up's resistance. It does not hold for a resistor ladder of
buttons on a pulled-up pin, which is a common circuit.

## Acceptance

- The page is told that a pad's pull-up is on, for a board that knows it, and a
  board that does not know says nothing rather than "off".
- `analyse` stamps the pull-up as a resistor to the supply, at the resistance
  that part's datasheet gives, cited where it is written.
- A test holds the divider above, and one holds that a pad with no pull-up still
  gives what it gives now.
- An open pulled-up pad still reads high through the board's own rule, not as a
  voltage somebody is holding.

## Files it needs

`webui/static/circuit.js`, `webui/api.py`, `tests/webui/test_circuit.py`, and
the board that says its pull-up is on. OH-161 claims the first three, so nothing
is claimed here until it is through.

Found in OH-458.

**Note 2026-12-24:** Skipped by the OH-468 batch, not started. webui/static/circuit.js, webui/api.py and tests/webui/test_circuit.py are claimed by OH-161 (P1, in-progress), and the board file that would say its pull-up is on, webui/boards/atmega328p.py, by OH-440 (in-progress). It is also more than a P3: it changes what a board tells the page, the API and the solver. Raised from P3 to P2. No touches added: a second claim on those files would fail the claim check.

## Milestones

- [x] Through webui/api.py a pad whose pull-up is on says so, a pad whose pull-up is off says so, and a board that does not know sends nothing about it, in tests that fail without the change
- [x] `analyse` given pad D1 `input` with its pull-up on and 10 kohm to GND answers V * 10k / (10k + R), with R from the board's `SUPPLY` and its datasheet cited beside it, in a test that fails without the change
- [x] The same circuit with no pull-up stated, or with it off, still answers 0 V, and every test already in tests/webui/test_circuit.py passes
- [x] A pulled-up pad that nothing else reaches stays `open` with no volts posted, and the board's own rule reads it high
- [x] Every suite and every row of `python tools/checkall.py` passes with the change, or fails only where its base does
- [x] A reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies over the ones it waits for and its tests pass from it

**Note 2026-12-24:** Taken. webui/static/circuit.js, webui/api.py, webui/static/board3d.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches it has to follow.

## Where it stands, 2026-12-24

**The change is written, reviewed and tested, and none of it is on master.** It is the patch below, over OH-444's, OH-459's and OH-460's, and this ticket is `blocked`.

- OH-444, OH-459 and OH-460 are `blocked` themselves. This patch is a diff over all three.
- OH-161 claims ten of the thirteen files. OH-479 claims webui/static/board3d-panel.js. Nobody claims webui/boards/atmega328p.py or tests/webui/test_board3d.py.

### What it does

- **The board says it.** `pull_up_on` in atmega328p.py, esp32c3.py, esp32c5.py and esp32c6.py reads the pad's own registers. `webui/api.py` sends the answer with the layout and with each poll. A board with no `pull_up_on` sends nothing. A pad the board cannot answer for is left out: on the ESP32s, one with its pull-down on as well, and a USB pad whose own pull-up bit is clear.
- **`analyse` stamps it** as a resistor to the supply. The resistances are cited in each board's `SUPPLY`: 20 to 50 kohm for the ATmega328P (DS40002061B Table 30-1, page 323), 45 kohm typical for the ESP32s (Table 5-4 of each datasheet).
- **The Uno's bench is solved twice**, at 50 and at 20 kohm. A pad is `low` only where both say so. The voltage posted is the 50 kohm one, and the page's note gives both.
- **A pulled-up pad that nothing else decides** stays `open` with no volts, so the board's own rule reads it high.
- Not modelled: pull-downs, and `PUD` in the AVR core. With `PUD` set the board says "off", but the core still reads an open pad high.

### What was run

- **The new tests hold every part.** With circuit.js put back to its base 9 of them fail, with api.py 4, with the board files 6, with the page files 5.
- **End to end on the Uno:** a sketch with `INPUT_PULLUP` and 10 kohm to ground reads `digitalRead` high and `analogRead` 170, which is 0.83 V. With plain `INPUT` it reads low and 0.
- **On master at 63660ee4 with the four patches, cores rebuilt:** every suite was run. 18 tests fail, and the same 18 fail without this patch. In `tools/checkall.py` the suites' row fails for those 18, three rows skip for want of a PICSimLab source checkout, and the others pass.
- **From this file:** the patch taken out of it applies with `git apply --3way` over the other three, gives the branch's tree exactly, and its four test files pass but for OH-444's own test named below.
- An architect review rejected the first version: a pulled-up pad wired to ground made the page word another part's current as set by the pull-up. That is fixed with a test, and the review approved the fixed version.
- Not run: the ESP32 tests that need `riscv32-esp-elf-gcc`, so the ESP32s are held by register and solver tests and not by a compiled sketch; ruff; and any browser.

### To land it

1. Land OH-444, OH-459 and OH-460 first, by the steps in their tickets. **OH-444's patch needs work on today's master**, and the 18 failures are all its own:
   - It renames `drive_gpio` in webui/boards/atmega328p.py to `drive_pins`. tests/avr/test_pin_interrupts.py and tests/avr/test_spi.py landed since and call the old name: 15 failures. With the calls renamed in those two files, all of tests/avr passes.
   - Two of OH-477's tests in tests/webui/test_bench_board_change.py expect the Uno to post nothing. OH-444 puts the Uno on the bench.
   - Its test `test_what_an_uno_cannot_hold_does_not_stop_a_button_beside_it` expects no volts. OH-440 gave the Uno `hold_volts`.
2. Check that OH-161 and OH-479 are done or no longer claim the files, then `tickets.py set OH-471 --touch` with all thirteen.
3. Take the patch out of this file and `git apply --3way` it. The same change is on the local branch `oh-471-owner`, in its last two commits.
4. If OH-437 landed first, one conflict is to be expected in webui/static/emulator.js: both patches change the `levels(...)` call. The line here already passes `state.duties` third, as OH-437 does, so keep this one.
5. `python tools/build_core.py`, then the suites and `python tools/checkall.py`.

**Note 2026-12-24:** Waits for OH-444, OH-459 and OH-460 to land, and for OH-161 and OH-479 to give back their files. The branch is `oh-471-owner` at a99edae8. Files: webui/api.py, webui/boards/atmega328p.py, webui/boards/esp32c3.py, webui/boards/esp32c5.py, webui/boards/esp32c6.py, webui/static/circuit.js, webui/static/board3d.js, webui/static/board3d-panel.js, webui/static/emulator.js, tests/webui/test_circuit.py, tests/webui/test_board3d.py, tests/webui/test_pin_view.py and tests/webui/test_bench_drive.py.

## The patch

```diff
diff --git a/tests/webui/test_bench_drive.py b/tests/webui/test_bench_drive.py
index d01688b2..f7df0e2c 100644
--- a/tests/webui/test_bench_drive.py
+++ b/tests/webui/test_bench_drive.py
@@ -123,7 +123,7 @@ view.palette = { surface: grey, line: grey, halt: grey, ground: grey,
 """
 
 
-def resistor_glb(path: pathlib.Path) -> None:
+def resistor_glb(path: pathlib.Path, ohms: float = 231.0) -> None:
     """The narrowest part `readGlb` and `dressPart` accept: one triangle,
     two leads, and the 220 ohm resistor's electrical model as the importer
     writes it into `asset.extras`."""
@@ -131,7 +131,7 @@ def resistor_glb(path: pathlib.Path) -> None:
         "chip": "probe_resistor", "label": "220 ohm resistor", "lens": None,
         "terminals": [{"name": "lead A", "at": [-3.8, -0.5, 0]},
                       {"name": "lead B", "at": [3.8, -0.5, 0]}],
-        "electrical": {"kind": "resistor", "ohms": 231.0, "note": "",
+        "electrical": {"kind": "resistor", "ohms": ohms, "note": "",
                        "cited": {"ohms": "RESISTOR_ELECTRICAL's"}}})
 
 
@@ -216,6 +216,9 @@ def run_page(directory: pathlib.Path, probe: str, case: dict) -> dict:
     resistor = directory / "resistor.glb"
     mcp9808 = directory / "mcp9808.glb"
     resistor_glb(resistor)
+    # 10 kohm, which a chip's own pull-up is not negligible beside (OH-471).
+    weak = directory / "weak.glb"
+    resistor_glb(weak, 10_000.0)
     mcp9808_glb(mcp9808)
     button = directory / "button.glb"
     button_glb(button)
@@ -227,7 +230,8 @@ def run_page(directory: pathlib.Path, probe: str, case: dict) -> dict:
     hooks.write_text(HOOKS, encoding="utf-8")
     script.write_text(PRELUDE + probe, encoding="utf-8")
     listing.write_text(json.dumps({**case, "parts": {
-        "probe_resistor": str(resistor), "probe_mcp9808": str(mcp9808),
+        "probe_resistor": str(resistor), "probe_weak": str(weak),
+        "probe_mcp9808": str(mcp9808),
         "probe_twin": str(twin), "probe_button": str(button)}}), encoding="utf-8")
     done = subprocess.run([node, str(script), str(STATIC), str(hooks), str(listing)],
                           capture_output=True, text=True, check=False, timeout=120)
@@ -277,7 +281,7 @@ const unreached = [];
 const last = (at) => at ?? parts.length - 1;
 for (const [verb, ...rest] of given.steps) {
   if (verb === "show") page.showBoard(layouts[rest[0]], null);
-  if (verb === "levels") page.setLevels(rest[0]);
+  if (verb === "levels") page.setLevels(rest[0], rest[1]);
   if (verb === "add") parts.push(await page.addPart(rest[0] ?? "probe_resistor"));
   if (verb === "connect") {
     const wire = page.connect(rest[0], parts[last(rest[2])], rest[1]);
@@ -351,6 +355,39 @@ def test_a_board_that_states_no_input_levels_is_posted_nothing(tmp_path):
     assert got["posted"] == [], got["posted"]
 
 
+def test_a_pull_up_reaches_the_solve_from_the_drawing_and_from_the_poll(tmp_path):
+    """**The page's half of OH-471.** A 220 ohm resistor from D1 to D2, both
+    inputs, is what tells a pull-up from none without a second part: with
+    D1's off and D2's off each floats, with D1's on D2 is held high through
+    it. The states are the poll's second argument, a poll that leaves them out
+    says nothing of any pad, and a board drawn while a program is stopped
+    solves with the ones the drawing carries, so the first post is right."""
+    running = {"D1": "input", "D2": "input", "D10": "high"}
+    drawn = layout()
+    for pad in drawn["pads"]:
+        pad["state"] = running.get(pad["pin"], "unknown")
+        if pad["pin"] in ("D1", "D2"):
+            pad["pull_up"] = pad["pin"] == "D1"
+    got = run_page(tmp_path, STEPS, {"layouts": [layout(), drawn], "steps": [
+        ["levels", running, {"D1": False, "D2": False}],   # 1: both float
+        ["add"], ["connect", "D1", "lead A"],
+        ["connect", "D2", "lead B"],                       # still both open
+        ["levels", running, {"D1": True, "D2": False}],    # 2: D2 through D1's
+        ["levels", running],                               # 3: not said, so none
+        ["show", 1],                                       # 4: a board change
+        ["connect", "D1", "lead A"],
+        ["connect", "D2", "lead B"],                       # 5: from the drawing
+    ]})
+    both = {"D1": "open", "D2": "open"}
+    held = {"D1": "open", "D2": "high"}
+    assert [post["levels"] for post in got["posted"]] == [
+        both, held, both, both, held], got["posted"]
+    assert got["after"] == [1, 1, 1, 1, 2, 3, 4, 4, 5], got["after"]
+    for post in (got["posted"][1], got["posted"][4]):
+        assert list(post["volts"]) == ["D2"], post
+        assert abs(post["volts"]["D2"] - 3.3) < 0.001, post
+
+
 def test_what_an_uno_cannot_hold_does_not_stop_a_button_beside_it(tmp_path):
     """**What the page posts for an Uno, an Uno's session accepts** (OH-444).
     Its description converts no voltage and puts no device on a bus, and
@@ -1168,7 +1205,7 @@ console.log(JSON.stringify({ seen, warned }));
 """
 
 
-def echoed(tmp_path, core, rows, probe=END_TO_END):
+def echoed(tmp_path, core, rows, probe=END_TO_END, sketch=ECHO_SKETCH):
     """What the page saw, warned and had the session record, for each row of
     `(board, input, output, mode, rail)`: `ECHO_SKETCH` compiled for the
     board, loaded on a real server, and `probe` run against it."""
@@ -1188,7 +1225,7 @@ def echoed(tmp_path, core, rows, probe=END_TO_END):
         for board, pin_in, pin_out, mode, rail in rows:
             try:
                 built = compiler.build(
-                    board, ECHO_SKETCH.format(input=pin_in, output=pin_out, mode=mode))
+                    board, sketch.format(input=pin_in, output=pin_out, mode=mode))
             except compiler.ToolchainMissing as exc:
                 pytest.skip(str(exc))
             assert built.ok, (board, built.diagnostics)
@@ -1201,7 +1238,7 @@ def echoed(tmp_path, core, rows, probe=END_TO_END):
             with urllib.request.urlopen(request, timeout=30):
                 pass
             directory = tmp_path / str(len(watched))
-            directory.mkdir()
+            directory.mkdir(parents=True)
             got = run_page(directory, probe, {
                 "server": base, "board": board, "input": pin_in, "output": pin_out, "rail": rail})
             record = [levels.get(pin_in) for _, levels, _volts, _devices
@@ -1259,6 +1296,61 @@ def test_a_button_pressed_on_the_page_reads_low_in_an_uno_sketch(tmp_path):
         ["open", "low", "open", "low", "open"])}
 
 
+#: `ECHO_SKETCH`, printing each new `analogRead` of the input as well.
+PULLED_SKETCH = """
+int last = -1;
+void setup() {{ Serial.begin(9600); pinMode({output}, OUTPUT); pinMode({input}, {mode}); }}
+void loop() {{
+  digitalWrite({output}, digitalRead({input}));
+  int code = analogRead({input});
+  if (code != last) {{ Serial.println(code); last = code; }}
+}}
+"""
+
+#: The page's own path with 10 kohm from the input to the rail: what the
+#: output reads and what the console holds after it is wired, and the note.
+PULLED_END_TO_END = r"""
+api = (url, options) => network(given.server + url, options);
+const json = async (url, body) => (await api(url, body === undefined ? {} : {
+  method: "POST", headers: { "Content-Type": "application/json" },
+  body: JSON.stringify(body) })).json();
+page.showBoard(await json(`/api/board/pins?board=${encodeURIComponent(given.board)}`), null);
+const poll = async () => {
+  await json("/api/board/run", { steps: 20000 });
+  const state = await json("/api/board/state");
+  page.setLevels(state.pins, state.pull_ups);
+  await settled();
+  await json("/api/board/run", { steps: 20000 });
+  const after = await json("/api/board/state");
+  return [after.pins[given.output], after.uart.text.trim().split(/\s+/).at(-1)];
+};
+await poll();
+const part = await page.addPart("probe_weak");
+page.connect(given.input, part, "lead A");
+page.connect(given.rail, part, "lead B");
+await settled();
+console.log(JSON.stringify({ seen: [...await poll(), page.circuit().note], warned }));
+"""
+
+
+def test_a_weak_resistor_on_a_pulled_up_uno_pad_is_a_divider_in_a_sketch(tmp_path):
+    """**The ticket's bench, watched** (OH-471): `INPUT_PULLUP` on A0 and 10
+    kohm to ground, in a sketch compiled for the Uno. With the pull-up at its
+    50 kohm, `analogRead` samples 5 * 10 / 60 = 0.833 V, which is 170 of 1024
+    and was 0; the level is between the two the datasheet guarantees, so the
+    bench states none, the pad's own pull-up answers `digitalRead`, and the
+    note says so. With no pull-up the same bench is 0 V and low, as it was."""
+    watched = {mode: echoed(tmp_path / mode, "avr", [("Arduino Uno", "A0", "13", mode, "GND")],
+                            PULLED_END_TO_END, PULLED_SKETCH)["Arduino Uno", "GND"]
+               for mode in ("INPUT_PULLUP", "INPUT")}
+    (level, code, note), warned, record = watched["INPUT_PULLUP"]
+    assert (level, code, warned, record[-1]) == ("high", "170", [], "open"), watched
+    assert "A0 is at 0.83 V, or 1.67 V" in note, note
+    (level, code, note), warned, record = watched["INPUT"]
+    assert (level, code, warned, record[-1]) == ("low", "0", [], "low"), watched
+    assert note is None, note
+
+
 # --- a voltage, end to end (OH-161 step 4) -----------------------------------
 
 #: Prints each code `analogRead(A0)` gives that differs from the last.
diff --git a/tests/webui/test_board3d.py b/tests/webui/test_board3d.py
index ea0e00a9..e0ba6b8f 100644
--- a/tests/webui/test_board3d.py
+++ b/tests/webui/test_board3d.py
@@ -896,7 +896,7 @@ def test_every_change_to_the_bench_solves_the_circuit_again():
     `unknown` itself, so it looks handled.
     """
     source = RENDERER.read_text(encoding="utf-8")
-    for name in ("export function setLevels(levels) {",
+    for name in ("export function setLevels(levels, pullUps) {",
                  "export function disconnect(id) {",
                  "export async function addPart(kind) {",
                  "export function removePart(index) {",
@@ -2621,7 +2621,7 @@ def test_the_board_s_own_led_is_lit_from_the_same_levels_the_table_reads():
     )
 
     # Lit from the level poll, inside `setLevels` rather than anywhere else.
-    levels = code.split("export function setLevels(levels) {", 1)[1]
+    levels = code.split("export function setLevels(levels, pullUps) {", 1)[1]
     levels = levels.split("\n}", 1)[0]
     assert "lightLeds(levels)" in levels, (
         "the board's LEDs are not lit from the levels the table reads"
@@ -4412,13 +4412,16 @@ def test_a_refused_model_is_said_under_the_canvas_until_the_next_board_is_drawn(
 
 
 def test_the_page_hands_the_devices_of_the_state_to_the_panel():
-    """`emulator.js` passes `state.devices` beside `state.pins` and nothing
-    else: the pass-through is the whole of its part, and it stays optional
-    (`?.`) as every call into the panel is."""
+    """`emulator.js` passes `state.devices`, `state.duties` and
+    `state.pull_ups` beside `state.pins` and nothing else: the pass-through is
+    the whole of its part, and it stays optional (`?.`) as every call into the
+    panel is. The panel hands the pull-ups on to the renderer (OH-471)."""
     emulator = stripped((STATIC / "emulator.js").read_text(encoding="utf-8"))
-    assert "window.boardPins?.levels(state.pins, state.devices);" in emulator
+    assert ("window.boardPins?.levels(state.pins, state.devices, state.duties, "
+            "state.pull_ups);") in emulator
     panel = stripped(PANEL.read_text(encoding="utf-8"))
-    assert "function levels(pins, devices, duties)" in panel
+    assert "function levels(pins, devices, duties, pullUps)" in panel
+    assert "scene.setLevels(pins, pullUps);" in panel
 
 
 def test_a_pad_with_a_duty_says_it_and_every_other_pad_keeps_its_words(tmp_path):
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index b77815f4..cddea262 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -52,6 +52,7 @@ UNO = {
     "chip": "ATmega328P", "volts": 5.0, "sourceOhms": 40.0, "sinkOhms": 45.0,
     "ratedAmps": 0.020, "absoluteAmps": 0.040,
     "inputHighVolts": 3.0, "inputLowVolts": 1.5,
+    "pullUpOhms": 50000.0, "pullUpMinOhms": 20000.0,
 }
 
 #: A 5 mm LED as `tools/import_3d_model.py`'s `LED_ELECTRICAL` describes it.
@@ -143,7 +144,7 @@ PADS = [
 C3 = {
     "chip": "ESP32-C3", "volts": 3.3, "sourceOhms": 33.0, "sinkOhms": 35.4,
     "ratedAmps": None, "absoluteAmps": None, "typical": True,
-    "inputHighVolts": 2.475, "inputLowVolts": 0.825,
+    "inputHighVolts": 2.475, "inputLowVolts": 0.825, "pullUpOhms": 45000.0,
 }
 
 #: A XIAO ESP32-C3's pads as `webui/api.py` sends them while a sketch runs
@@ -897,7 +898,7 @@ def test_the_bench_uses_the_boards_own_published_supply(tmp_path):
         for name in ("volts", "source_ohms", "sink_ohms", "rated_amps",
                      "absolute_amps", *(name for name in (
                          "typical", "input_high_volts", "input_low_volts",
-                         "pad_ohms")
+                         "pad_ohms", "pull_up_ohms", "pull_up_min_ohms")
                          if name in supply)):
             assert name in supply, f"{module.__name__} publishes no {name}"
             assert supply["cited"].get(name), f"{module.__name__}: {name} uncited"
@@ -912,6 +913,8 @@ def test_the_bench_uses_the_boards_own_published_supply(tmp_path):
         assert supply.get("typical", False) == want.get("typical", False)
         assert supply.get("input_high_volts") == want.get("inputHighVolts")
         assert supply.get("input_low_volts") == want.get("inputLowVolts")
+        assert supply.get("pull_up_ohms") == want.get("pullUpOhms")
+        assert supply.get("pull_up_min_ohms") == want.get("pullUpMinOhms")
 
 
 def test_each_pad_drives_at_the_current_its_reset_drive_strength_gives():
@@ -2931,3 +2934,189 @@ def test_a_button_on_a_pad_nobody_can_answer_for_decides_no_input(tmp_path):
     # One lead wired is one lead wired, held down or not.
     assert got["loose"]["inputs"]["2"] == "open"
     assert "mid-air" in got["loose"]["parts"][0]["reason"]
+
+
+#: A 10 kohm and a 4.7 kohm resistor at their round values, not at the tops of
+#: their bands as `RESISTOR` is, because the arithmetic is what is tested.
+#: `pulled` marks pads as pulled up.
+PULL_BENCH = """
+    const ohms = (value) => ({label: `${value} ohm`, terminals: ["lead A", "lead B"],
+                              model: {kind: "resistor", ohms: value}});
+    const TEN = ohms(10000), WEAKER = ohms(4700);
+    const uno = PADS.concat([{name: "2", state: "input"}, {name: "3", state: "input"}]);
+    const pulled = (pads, ...names) => pads.map((pad) =>
+      names.includes(pad.name) ? {...pad, pullUp: true} : pad);
+    const wire = (pad, part, terminal) => ({pad, part, terminal});
+    const across = (one, other, part = 0) => [wire(one, part, "lead A"),
+                                              wire(other, part, "lead B")];
+    const onUno = (pads, parts, wires) => analyse({supply: UNO, pads, parts, wires});
+    const onXiao = (pads, parts, wires, supply = C3) =>
+      analyse({supply, pads, parts, wires});
+"""
+
+
+def test_a_resistor_to_ground_on_a_pulled_up_pad_is_a_divider(tmp_path):
+    """**The ticket's bug, as a number** (OH-471). `INPUT_PULLUP` and 10 kohm
+    to ground is V * 10k / (10k + R), and was said to be 0 V.
+
+    On a C3 that is 0.6 V, under VIL, and low. On an Uno the pull-up is 20 to
+    50 kohm by its datasheet, so the pad is at 0.83 V or 1.67 V and VIL is
+    1.5 V between them: the bench states no level, posts the lower voltage
+    and says both. 4.7 kohm is low whichever it is."""
+    got = run(tmp_path, PULL_BENCH + """
+        console.log(JSON.stringify({
+          c3: onXiao(pulled(XIAO, "D1"), [TEN], across("D1", "GND")),
+          uno: onUno(pulled(uno, "2"), [TEN], across("2", "GND")),
+          low: onUno(pulled(uno, "2"), [WEAKER], across("2", "GND"))}));
+    """)
+    c3, uno, low = got["c3"], got["uno"], got["low"]
+    assert abs(c3["volts"]["D1"] - C3["volts"] * 10_000 / (10_000 + C3["pullUpOhms"])) < 1e-6
+    assert c3["inputs"]["D1"] == "low" and c3["note"] is None, c3
+    assert abs(uno["volts"]["2"] - UNO["volts"] * 10_000 / (10_000 + UNO["pullUpOhms"])) < 1e-6
+    assert uno["inputs"]["2"] == "open", uno
+    assert "2 is at 0.83 V, or 1.67 V, as a pull-up is 50 kohm or 20 kohm" in uno["note"]
+    assert "answers its own pull-up, high" in uno["note"], uno["note"]
+    assert abs(low["volts"]["2"] - 5 * 4_700 / 54_700) < 1e-6
+    assert low["inputs"]["2"] == "low" and low["note"] is None, low
+
+
+def test_a_pad_whose_pull_up_is_off_or_unstated_answers_as_before(tmp_path):
+    """No `pullUp`, or false, or a supply that states no resistance: 10 kohm
+    to ground is 0 V and low, and the whole report is the same three times."""
+    got = run(tmp_path, PULL_BENCH + """
+        const off = uno.map((pad) => ({...pad, pullUp: false}));
+        const {pullUpOhms, pullUpMinOhms, ...without} = UNO;
+        const wires = across("2", "GND");
+        console.log(JSON.stringify([
+          onUno(uno, [TEN], wires), onUno(off, [TEN], wires),
+          analyse({supply: without, pads: pulled(uno, "2"), parts: [TEN], wires})]));
+    """)
+    assert got[0]["inputs"]["2"] == "low" and got[0]["volts"]["2"] == 0
+    assert got[0] == got[1] == got[2]
+
+
+def test_a_pulled_up_pad_nothing_else_decides_is_open_with_no_voltage(tmp_path):
+    """The board pulls its own pad, so the bench states no level and holds no
+    voltage: bare, joined to another pulled pad, on a button that is up, or
+    on a resistor with a leg in mid-air. One joined to a pad with NO pull-up
+    is open for the same reason, and that pad is held high by it."""
+    got = run(tmp_path, PULL_BENCH + """
+        const two = pulled(uno, "2", "3");
+        const button = (pressed) => onUno(pulled(uno, "2"), [{...BUTTON, pressed}],
+                                          across("2", "GND"));
+        console.log(JSON.stringify({
+          bare: onUno(two, [LED], []),
+          joined: onUno(two, [TEN], across("2", "3")),
+          air: onUno(two, [TEN], [wire("2", 0, "lead A")]),
+          up: button(false), down: button(true),
+          reached: onUno(pulled(uno, "2"), [TEN], across("2", "3"))}));
+    """)
+    for case in ("bare", "joined", "air", "up"):
+        assert got[case]["inputs"]["2"] == "open", (case, got[case])
+        assert "2" not in got[case]["volts"], (case, got[case])
+    assert got["joined"]["inputs"]["3"] == "open"
+    assert got["down"]["inputs"]["2"] == "low" and got["down"]["volts"]["2"] == 0
+    reached = got["reached"]
+    assert reached["inputs"]["2"] == "open" and "2" not in reached["volts"], reached
+    assert reached["inputs"]["3"] == "high", reached
+    assert abs(reached["volts"]["3"] - 5) < 0.001, reached
+
+
+def test_a_pull_up_against_a_pin_driven_low_is_solved_through_its_drive(tmp_path):
+    """10 kohm from a pulled C3 pad to one driven low sits a hair above the
+    same resistor to ground: 3.3 * 10,035.4 / 55,035.4 = 0.602 V."""
+    got = run(tmp_path, PULL_BENCH + """
+        console.log(JSON.stringify(
+          onXiao(pulled(XIAO, "D1"), [TEN], across("D1", "D9"))));
+    """)
+    assert abs(got["volts"]["D1"] - 3.3 * 10_035.4 / 55_035.4) < 1e-6
+    assert got["inputs"]["D1"] == "low"
+
+
+def test_labels_of_one_pad_that_disagree_on_the_pull_up_leave_it_unsaid(tmp_path):
+    """`A4` and `SDA` are one pad (OH-459). Told of alike they are one
+    pull-up and not two in parallel; told of differently there is none."""
+    got = run(tmp_path, PULL_BENCH + """
+        const at = (one, other) => onXiao([
+          {name: "A4", net: "A4", state: "input", pullUp: one},
+          {name: "SDA", net: "A4", state: "input", pullUp: other},
+          {name: "GND", state: "unknown"}], [TEN], across("SDA", "GND"));
+        console.log(JSON.stringify({alike: at(true, true).volts,
+                                    apart: at(true, false).volts}));
+    """)
+    assert got["alike"] == {"A4": 0.6, "SDA": 0.6}, got
+    assert got["apart"] == {"A4": 0, "SDA": 0}, got
+
+
+def test_the_current_a_pull_up_gives_a_part_is_said_and_not_drawn(tmp_path):
+    """A pull-up feeds an LED tens of microamps. It is not drawn as lit, and
+    "no current flows" would be false, so the figure is said: a lower bound
+    from the Uno's 50 kohm, (5 - 2.2) / 50,030 = 56 uA, and "about" from the
+    C3's typical 45 kohm, (3.3 - 2.2) / 45,030 = 24 uA."""
+    got = run(tmp_path, PULL_BENCH + """
+        const lit = (pad) => [wire(pad, 0, "anode"), wire("GND", 0, "cathode")];
+        console.log(JSON.stringify({
+          uno: onUno(pulled(uno, "2"), [LED], lit("2")).parts[0],
+          c3: onXiao(pulled(XIAO, "D1"), [LED], lit("D1")).parts[0]}));
+    """)
+    for part in got.values():
+        assert part["drive"] == "off" and part["amps"] is None, part
+        assert part["reason"].endswith("too little to draw as lit"), part
+    assert got["uno"]["reason"].startswith("at least 0.06 mA"), got["uno"]
+    assert got["c3"]["reason"].startswith("about 0.02 mA"), got["c3"]
+    assert "pull-up at its typical 45 kohm" in got["c3"]["reason"], got["c3"]
+
+
+def test_a_typical_pull_up_on_the_node_lifts_no_verdict(tmp_path):
+    """An LED straight across a C3's rails is destroyed by a lower bound on
+    its current (37 mA), and a pulled-up pad borrowed as a node on the same
+    wire changes that by nothing a verdict may turn on."""
+    got = run(tmp_path, PULL_BENCH + """
+        console.log(JSON.stringify(onXiao(pulled(XIAO, "D1"), [LED], [
+          wire("3V3_OUT", 0, "anode"), wire("D1", 0, "cathode"),
+          wire("GND", 0, "cathode")]).parts[0]));
+    """)
+    assert got["drive"] == "damaged" and got["destroyed"], got
+
+
+def test_a_pulled_up_pad_held_to_ground_changes_no_other_part(tmp_path):
+    """`INPUT_PULLUP` with its button down is a pad on ground, and what a
+    resistor straight across the C3's rails carries is still a lower bound."""
+    got = run(tmp_path, PULL_BENCH + """
+        const wires = [...across("3V3_OUT", "GND"), ...across("D1", "GND", 1)];
+        const said = (pads) => onXiao(pads, [RESISTOR, {...BUTTON, pressed: true}],
+                                      wires).parts[0].reason;
+        console.log(JSON.stringify([said(XIAO), said(pulled(XIAO, "D1"))]));
+    """)
+    assert got[0] == got[1] and "at least 14 mA" in got[1], got
+
+
+def test_a_pull_up_is_not_a_supply_but_does_hold_an_address_pin(tmp_path):
+    """VDD on a pulled-up pad is a part fed through 45 kohm, which is no
+    supply; an address pin there draws nothing, is at 3.3 V, and is high."""
+    got = run(tmp_path, PULL_BENCH + """
+        const pads = pulled(BUS, "D1");
+        const on = (terminal, pads) => onXiao(pads, [MCP9808], MCP_WIRES.map((each) =>
+          each.terminal === terminal ? {...each, pad: "D1"} : each)).parts[0];
+        console.log(JSON.stringify({vdd: on("VDD", pads), a0: on("A0", pads),
+                                    bare: on("A0", BUS)}));
+    """)
+    assert got["vdd"]["device"] is None and "VDD" in got["vdd"]["reason"], got["vdd"]
+    assert got["a0"]["device"]["address_pins"]["A0"] == "high", got["a0"]
+    assert got["bare"]["device"] is None and "A0 is open" in got["bare"]["reason"], got["bare"]
+
+
+def test_an_address_pin_is_low_only_where_the_strongest_pull_up_leaves_it_low(tmp_path):
+    """The two ends again, on a part's own levels: 10 kohm to ground from a
+    pulled pad is 0.55 V at 50 kohm and 1.1 V at 20 kohm, and an MCP9808 on
+    3.3 V reads low at 0.99 V and under."""
+    got = run(tmp_path, PULL_BENCH + """
+        const supply = {...C3, pullUpOhms: 50000, pullUpMinOhms: 20000};
+        const wires = [...MCP_WIRES.filter((each) => each.terminal !== "A0"),
+                       wire("D1", 0, "A0"), ...across("D1", "GND", 1)];
+        const at = (value) => onXiao(pulled(BUS, "D1"), [MCP9808, ohms(value)],
+                                     wires, supply).parts[0];
+        console.log(JSON.stringify({ten: at(10000), four: at(4700)}));
+    """)
+    assert got["ten"]["device"] is None and "A0 is at 1.10 V" in got["ten"]["reason"], got["ten"]
+    assert got["four"]["device"]["address_pins"]["A0"] == "low", got["four"]
diff --git a/tests/webui/test_pin_view.py b/tests/webui/test_pin_view.py
index 4e3e6860..3d8f8c45 100644
--- a/tests/webui/test_pin_view.py
+++ b/tests/webui/test_pin_view.py
@@ -36,7 +36,8 @@ import types
 import pytest
 
 from webui import api, pinmap
-from webui.boards import atmega328p, catalogue, contract, samd21
+from webui.boards import (atmega328p, catalogue, contract, esp32c3, esp32c5,
+                          esp32c6, nrf52840, samd21)
 
 UNO = "Arduino Uno"
 XIAO = "XIAO-SAMD21-DIP"
@@ -323,6 +324,114 @@ def test_every_reported_state_is_one_of_the_four_the_api_names():
         assert pad["state"] in api.PIN_STATES
 
 
+# --- a pad's pull-up (OH-471) ------------------------------------------------
+
+#: `sbi PORTD,2`: pin 2 as an input with its pull-up on, which is what
+#: `pinMode(2, INPUT_PULLUP)` leaves; `sbi DDRD,2`; `cbi DDRD,2`; then
+#: `ldi r16,0x10` and `out MCUCR,r16`, which sets `PUD`; and `rjmp .`.
+UNO_PULLS = b"".join(word.to_bytes(2, "little") for word in (
+    0x9A5A, 0x9A52, 0x9852, 0xE100, 0xBF05, 0xCFFF))
+
+TESTS = pathlib.Path(__file__).resolve().parent
+
+#: Each ESP32 description, a board on it, a committed image for that board,
+#: the pads whose USB pull-up its model does not map, and one that has none.
+ESP32_PULLS = (
+    (esp32c3, "Adafruit QT Py ESP32-C3", "qtpy_esp32c3/qtpy_blink.bin", {19}, 4),
+    (esp32c5, "SparkFun Thing Plus ESP32-C5",
+     "sparkfun_esp32c5/sparkfun_c5_blink.bin", {14}, 7),
+    (esp32c6, "SparkFun Thing Plus ESP32-C6",
+     "sparkfun_esp32c6/sparkfun_blink.bin", {12, 13}, 2),
+)
+
+
+def loaded(board: str, image: bytes, base: int = 0) -> api.BoardSession:
+    """`board` running `image`, or a skip where its core is not built."""
+    try:
+        return api.load_firmware(board, image, base=base)
+    except api.BoardRunError as error:
+        if error.reason != "core-not-built":
+            raise
+        pytest.skip(str(error))
+
+
+def test_an_uno_says_which_pads_are_pulled_up_and_which_are_not():
+    """**A program running, a step at a time.** `PORTD2` set over a clear
+    `DDRD2` is a pull-up; the same pad as an output is not, whatever `PORTD2`
+    holds; an input again it is; and `PUD` turns every one off, which the
+    part does and this core does not model. The poll says so under
+    `pull_ups` and the drawing on each pad, and neither says it of a pad that
+    is not a GPIO."""
+    seen = []
+    with loaded(UNO, UNO_PULLS) as session:
+        for _ in range(6):
+            polled = session.state()["pull_ups"]
+            view = api.pin_view(session.runtime, session.cpu, UNO)
+            drawn = {pad["pin"]: pad["pull_up"] for pad in view["pads"] if "pull_up" in pad}
+            assert drawn == {name: polled[name] for name in drawn}, drawn
+            assert {"2", "13", "A0", "SDA"} <= set(drawn), drawn
+            assert not {"GND", "5V", "AREF"} & set(drawn), drawn
+            assert not any(on for name, on in polled.items() if name != "2"), polled
+            seen.append(polled["2"])
+            session.step()
+    assert seen == [False, True, False, True, True, False]
+
+
+def test_an_esp32_says_which_pads_are_pulled_up_and_which_it_cannot_say():
+    """`FUN_PU` on is a pull-up and off is none, but for three cases the
+    board does not know and says nothing of: both pulls on, a USB pad whose
+    pull-up another block may hold, and a GPIO with no pad register."""
+    for chip, board, image, usb, plain in ESP32_PULLS:
+        on, down = chip.IO_MUX_FUN_PU, chip.IO_MUX_FUN_PD
+        with loaded(board, (TESTS / image).read_bytes(), chip.IROM) as session:
+            def told(gpio, word, chip=chip, cpu=session.cpu):
+                cpu.write_word(
+                    chip.IO_MUX + chip.IO_MUX_GPIO0 + gpio * chip.IO_MUX_STRIDE, word)
+                return chip.pull_up_on(cpu, gpio)
+            assert [told(plain, word) for word in (on, 0, down, on | down)] == [
+                True, False, False, None], board
+            for gpio in usb:
+                assert [told(gpio, word) for word in (on, 0)] == [True, None], (board, gpio)
+            assert chip.pull_up_on(session.cpu, 99) is None, board
+            # And through the poll, under the board's own names: GPIO `plain`
+            # was left with both on, so its name is not in the answer.
+            pads = api.drive_table(board, chip, pinmap.load(board))
+            names = {name for name, gpio in pads.items() if gpio == plain}
+            assert names, (board, plain)
+            assert not names & set(session.state()["pull_ups"]), board
+            told(plain, on)
+            polled = session.state()["pull_ups"]
+            assert all(polled[name] is True for name in names), (board, polled)
+
+
+def test_every_board_that_states_a_pull_up_says_how_strong_it_is():
+    """`pull_up_on` with no `pull_up_ohms` would be a pull-up the bench cannot
+    solve, and a figure with no citation one nobody can check. The supply
+    reaches the page through `/api/board/pins`."""
+    stated = set()
+    for board in catalogue.board_names():
+        description = api.description_for(board)
+        if getattr(description, "pull_up_on", None) is None:
+            continue
+        stated.add(description.__name__.rsplit(".", 1)[1])
+        supply = api.pad_view(board, description, None)["supply"]
+        assert supply["pull_up_ohms"] > 0, board
+        for key in {"pull_up_ohms", "pull_up_min_ohms"} & set(supply):
+            assert "Table" in supply["cited"][key], (board, key)
+    assert stated == {"atmega328p", "esp32c3", "esp32c5", "esp32c6"}
+
+
+def test_a_board_that_does_not_know_its_pull_ups_says_nothing_of_them():
+    """Nothing, and not "off": no key in the poll and none on any pad."""
+    image = TESTS / "nrf52840" / "blink.bin"
+    board = "XIAO-nRF52840-DIP"
+    with loaded(board, image.read_bytes(), nrf52840.FLASH) as session:
+        assert api.pull_ups(session.runtime, session.cpu) is None
+        assert "pull_ups" not in session.state()
+        view = api.pin_view(session.runtime, session.cpu, board)
+        assert view["pads"] and not any("pull_up" in pad for pad in view["pads"])
+
+
 # --- a board that cannot answer ---------------------------------------------
 
 
diff --git a/webui/api.py b/webui/api.py
index b4eb6da4..f97d6622 100644
--- a/webui/api.py
+++ b/webui/api.py
@@ -870,6 +870,19 @@ def pin_levels(runtime: Runtime, cpu: Core) -> dict[str, str] | None:
     return None if reader is None else reader(cpu)
 
 
+def pull_ups(runtime: Runtime, cpu: Core) -> dict[str, bool] | None:
+    """Which pads have their pull-up on, by the name `drive` takes, or `None`
+    for a board that does not know -- which is not "off", so a caller sends
+    nothing. A pad its board cannot answer for is left out for that reason.
+    `webui/static/circuit.js` solves each as a resistor (OH-471)."""
+    reader = getattr(runtime.description, "pull_up_on", None)
+    if reader is None:
+        return None
+    pads = drive_table(runtime.board, runtime.description, pinmap.load(runtime.board))
+    answers = {name: reader(cpu, pad) for name, pad in pads.items()}
+    return {name: on for name, on in answers.items() if on is not None}
+
+
 def is_row(board: str) -> bool:
     """A board from `tools/board_manifest.py`, whose chip module's pin table
     is keyed by another board's labels (rules/board-claims.md §6)."""
@@ -1077,7 +1090,8 @@ def supply_view(board: str, description: types.ModuleType | None,
 
 
 def pad_view(board: str, description: types.ModuleType | None,
-             live: dict[str, str] | None) -> dict[str, object]:
+             live: dict[str, str] | None,
+             pulled: dict[str, bool] | None = None) -> dict[str, object]:
     """Where a board's pads are, and what each one is doing if anything is.
 
     Two sources joined on the pad label, and neither of them is this function's
@@ -1200,6 +1214,12 @@ def pad_view(board: str, description: types.ModuleType | None,
                 "group": "on-board", "state": live[name],
             })
 
+    # Only on a pad the board answers for: no key is "not known", as in
+    # `pull_ups`, and is not False.
+    for entry in pads:
+        if pulled and entry["pin"] in pulled:
+            entry["pull_up"] = pulled[entry["pin"]]
+
     return {
         "present": True,
         "board": board,
@@ -1280,7 +1300,8 @@ def pin_view(runtime: Runtime, cpu: Core, board: str) -> dict[str, object]:
     # nothing more -- the answer a board with no module gets. So the coalesce
     # changes no word on the page. What it keeps is `read_levels` true for a
     # board that is running, which is the fact that field states.
-    return pad_view(board, runtime.description, pin_levels(runtime, cpu) or {})
+    return pad_view(board, runtime.description, pin_levels(runtime, cpu) or {},
+                    pull_ups(runtime, cpu))
 
 
 #: How many instructions a listing carries. Enough to fill the pane without
@@ -1980,8 +2001,9 @@ class BoardSession:
                     "note": faulted("uart", "reading the UART's output", error)}
         try:
             pins = pin_levels(self.runtime, self.cpu)
+            pulled = pull_ups(self.runtime, self.cpu)
         except host as error:
-            pins = None
+            pins = pulled = None
             faulted("pins", "reading the pin levels", error)
         if view is None:
             listing = {"present": False, "lines": [],
@@ -2026,6 +2048,8 @@ class BoardSession:
             # geometry comes once from `/api/board/pins`; see `pin_levels` for
             # why the two are not one call.
             "pins": pins,
+            # Absent for a board that does not know; see `pull_ups`.
+            **({} if pulled is None else {"pull_ups": pulled}),
             # Around the program counter rather than the load address: what a
             # debugger shows is where execution *is*, and after a run that is
             # nowhere near where the image started.
diff --git a/webui/boards/atmega328p.py b/webui/boards/atmega328p.py
index 6eb88c6c..2711d6d1 100644
--- a/webui/boards/atmega328p.py
+++ b/webui/boards/atmega328p.py
@@ -268,6 +268,11 @@ PORTS: dict[str, tuple[int, int, int]] = {
     "D": (PIND, DDRD, PORTD),
 }
 
+#: `#define MCUCR _SFR_IO8(0x35)` and `#define PUD 4`: Pull-up Disable, which
+#: turns every port's pull-ups off. DS40002061B section 14.4.1, page 100.
+MCUCR_IO, MCUCR = 0x35, 0x55
+PUD = 4
+
 #: Timer 0, as **data** addresses. From `iom328p.h:141,221,229,237,438`:
 #:
 #:     #define TIFR0  _SFR_IO8(0x15)
@@ -779,6 +784,8 @@ SUPPLY: dict[str, object] = {
     "absolute_amps": 0.040,
     "input_high_volts": 3.0,
     "input_low_volts": 1.5,
+    "pull_up_ohms": 50000.0,
+    "pull_up_min_ohms": 20000.0,
     "cited": {
         "volts": (
             "Arduino's own tech specs for the UNO R3, `I/O Voltage: 5V` under "
@@ -826,6 +833,17 @@ SUPPLY: dict[str, object] = {
             "on page 323: the maximum is the highest value where the pin is "
             "ensured to be read as low"
         ),
+        "pull_up_ohms": (
+            "DS40002061B Table 30-1 on page 323: Rpu, I/O Pin Pull-up "
+            "Resistor, max 50 kohm. No typical is given. The largest pull-up "
+            "passes the least current, so currents stay lower bounds, and it "
+            "holds a pad lowest: a pad's voltage is stated at this end"
+        ),
+        "pull_up_min_ohms": (
+            "Table 30-1, the same row: Rpu min 20 kohm. The strongest pull-up the part may "
+            "have, which a pad has to read low against before the bench calls "
+            "it low"
+        ),
     },
 }
 
@@ -1244,6 +1262,21 @@ def pin_states(cpu: Cpu) -> dict[str, str]:
     return states
 
 
+def pull_up_on(cpu: Cpu, pad: tuple[str, int]) -> bool:
+    """Whether this pad's pull-up is on: `DDxn` clear, `PORTxn` set and `PUD`
+    clear, DS40002061B section 14.2.3.
+
+    **The core does not model `PUD`** (`core/avr/cpu.h`), so a pad an image
+    has turned it off for still reads high with nothing wired to it, and this
+    says "off" of it, as the part has it.
+    """
+    port, bit = pad
+    _, direction, output = PORTS[port]
+    return bool(cpu.read_data(output) & 1 << bit
+                and not cpu.read_data(direction) & 1 << bit
+                and not cpu.read_data(MCUCR) & 1 << PUD)
+
+
 def pin_duties(cpu: Cpu) -> dict[str, tuple[int, int]]:
     """How much of each PWM period a pad is high: label -> (high, period).
 
diff --git a/webui/boards/esp32c3.py b/webui/boards/esp32c3.py
index 9ae56b60..b712b77a 100644
--- a/webui/boards/esp32c3.py
+++ b/webui/boards/esp32c3.py
@@ -727,6 +727,7 @@ SUPPLY: dict[str, object] = {
     "absolute_amps": None,
     "input_high_volts": 2.475,
     "input_low_volts": 0.825,
+    "pull_up_ohms": 45000.0,
     "cited": {
         "volts": (
             "every XIAO ESP32-C3 pad map's `3V3_OUT` pad, from Seeed's own "
@@ -777,6 +778,11 @@ SUPPLY: dict[str, object] = {
             "0.25 * 3.3: Table 5-4, p.55, VIL `Low-level input voltage` max "
             "0.25 x VDD"
         ),
+        "pull_up_ohms": (
+            "datasheet v2.4 Table 5-4, p.55: RPU, the internal weak "
+            "pull-up resistor, 45 kohm in the Typ column and nothing in Min "
+            "or Max. TYPICAL, not a bound"
+        ),
     },
 }
 
@@ -914,11 +920,11 @@ def install_gpio_in(cpu: Cpu) -> None:
     of reset input-enabled and unpulled, so they float until something
     drives them.
     A pull-up reads 1 because `RPU` (typ 45 kohm, the same table) against
-    50 nA is a 2.25 mV drop. And a level from the outside beats a pull: the
-    bench's drive is taken as stronger than 45 kohm, which is right for a
-    rail, a switch or a resistor well under it and wrong for a weak
-    resistor fighting the pull -- the Thevenin form that would get that
-    right is deferred, as OH-161's step-3 note records.
+    50 nA is a 2.25 mV drop. And a level from the outside beats a pull: a
+    weak resistor fighting a pull-up is the bench's to solve, which it does
+    with `SUPPLY`'s `pull_up_ohms` on each pad `pull_up_on` answers for, so
+    what it drives here has already met the pull (OH-471). A pull-down is
+    not solved, and there the bench's drive is still taken as the stronger.
 
     Every pad is mapped at `IO_MUX_AT_RESET`, because this core enters an
     image with no ROM in front of it, so the pads are as reset leaves them.
@@ -1375,6 +1381,24 @@ def unrouted_level(cpu: Cpu, gpio: int) -> str | None:
     return None if routed == GPIO_OUT_SEL_GPIO else "unknown"
 
 
+#: The pads whose USB pull-up is a USB_SERIAL_JTAG register this model does
+#: not map: GPIO19's, the note on `IO_MUX_RESET_BITS`.
+USB_PULLED: frozenset[int] = frozenset({19})
+
+
+def pull_up_on(cpu: Cpu, gpio: int) -> bool | None:
+    """Whether this pad's pull-up is on, by its own `FUN_PU`, or None where
+    this board cannot say: a GPIO with no pad register, a pad with `FUN_PD`
+    on beside it -- two resistors, and the bench is told of one -- and a USB
+    pad whose own `FUN_PU` is clear, which `USB_PULLED` explains."""
+    if gpio not in IO_MUX_AT_RESET:
+        return None
+    word = cpu.read_word(IO_MUX + IO_MUX_GPIO0 + gpio * IO_MUX_STRIDE)
+    if not word & IO_MUX_FUN_PU:
+        return None if gpio in USB_PULLED else False
+    return None if word & IO_MUX_FUN_PD else True
+
+
 def pin_states(cpu: Cpu) -> dict[str, str]:
     """What every header pin this board knows about is doing, right now.
 
diff --git a/webui/boards/esp32c5.py b/webui/boards/esp32c5.py
index 76ace9a6..e67ad43e 100644
--- a/webui/boards/esp32c5.py
+++ b/webui/boards/esp32c5.py
@@ -783,6 +783,7 @@ SUPPLY: dict[str, object] = {
     "absolute_amps": None,
     "input_high_volts": 2.475,
     "input_low_volts": 0.825,
+    "pull_up_ohms": 45000.0,
     "cited": {
         "volts": (
             "every XIAO ESP32-C5 pad map's `3V3_OUT` pad, from Seeed's own "
@@ -833,6 +834,11 @@ SUPPLY: dict[str, object] = {
             "0.25 * 3.3: Table 5-4, p.71, VIL `Low-level input voltage` max "
             "0.25 x VDD"
         ),
+        "pull_up_ohms": (
+            "datasheet v1.5 Table 5-4, p.71: RPU, the internal weak "
+            "pull-up resistor, 45 kohm in the Typ column and nothing in Min "
+            "or Max. TYPICAL, not a bound"
+        ),
     },
 }
 
@@ -1349,6 +1355,22 @@ def unrouted_level(cpu: Cpu, gpio: int) -> str | None:
     return None if routed == GPIO_OUT_SEL_GPIO else "unknown"
 
 
+#: The pads whose USB pull-up is a USB_SERIAL_JTAG register this model does
+#: not map: GPIO14's, the note on `IO_MUX_RESET_BITS`.
+USB_PULLED: frozenset[int] = frozenset({14})
+
+
+def pull_up_on(cpu: Cpu, gpio: int) -> bool | None:
+    """Whether this pad's pull-up is on, or None where this board cannot say.
+    The C3's `pull_up_on` has the three cases."""
+    if gpio not in IO_MUX_AT_RESET:
+        return None
+    word = cpu.read_word(IO_MUX + IO_MUX_GPIO0 + gpio * IO_MUX_STRIDE)
+    if not word & IO_MUX_FUN_PU:
+        return None if gpio in USB_PULLED else False
+    return None if word & IO_MUX_FUN_PD else True
+
+
 def pin_states(cpu: Cpu) -> dict[str, str]:
     """What every header pin this board knows about is doing, right now.
 
diff --git a/webui/boards/esp32c6.py b/webui/boards/esp32c6.py
index e23b0835..c84e9886 100644
--- a/webui/boards/esp32c6.py
+++ b/webui/boards/esp32c6.py
@@ -746,6 +746,7 @@ SUPPLY: dict[str, object] = {
     "absolute_amps": None,
     "input_high_volts": 2.475,
     "input_low_volts": 0.825,
+    "pull_up_ohms": 45000.0,
     "cited": {
         "volts": (
             "every XIAO ESP32-C6 pad map's `3V3_OUT` pad, from Seeed's own "
@@ -795,6 +796,11 @@ SUPPLY: dict[str, object] = {
             "0.25 * 3.3: Table 5-4, p.65, VIL `Low-level input voltage` max "
             "0.25 x VDD"
         ),
+        "pull_up_ohms": (
+            "datasheet v1.5 Table 5-4, p.65: RPU, the internal weak "
+            "pull-up resistor, 45 kohm in the Typ column and nothing in Min "
+            "or Max. TYPICAL, not a bound"
+        ),
     },
 }
 
@@ -1312,6 +1318,22 @@ def unrouted_level(cpu: Cpu, gpio: int) -> str | None:
     return None if routed == GPIO_OUT_SEL_GPIO else "unknown"
 
 
+#: The pads whose USB pull-up is a USB_SERIAL_JTAG register this model does
+#: not map: GPIO12's and GPIO13's, as `IO_MUX_RESET_BITS`' comment says.
+USB_PULLED: frozenset[int] = frozenset({12, 13})
+
+
+def pull_up_on(cpu: Cpu, gpio: int) -> bool | None:
+    """Whether this pad's pull-up is on, or None where this board cannot say.
+    The C3's `pull_up_on` has the three cases."""
+    if gpio not in IO_MUX_AT_RESET:
+        return None
+    word = cpu.read_word(IO_MUX + IO_MUX_GPIO0 + gpio * IO_MUX_STRIDE)
+    if not word & IO_MUX_FUN_PU:
+        return None if gpio in USB_PULLED else False
+    return None if word & IO_MUX_FUN_PD else True
+
+
 def pin_states(cpu: Cpu) -> dict[str, str]:
     """What every header pin this board knows about is doing, right now.
 
diff --git a/webui/static/board3d-panel.js b/webui/static/board3d-panel.js
index 7e7e84a1..28e879bd 100644
--- a/webui/static/board3d-panel.js
+++ b/webui/static/board3d-panel.js
@@ -509,9 +509,10 @@ function renderCount() {
 /** Repaint from a state poll. `pins` is `{pinName: state}`, or null, and
  *  `devices` is `{partId: view}` for the parts on the board's I2C bus (OH-161
  *  step 5), or absent from a server that has none. `duties` is
- *  `{pinName: [high, period]}` for the pads under PWM (OH-437), or absent in
- *  the same way. */
-function levels(pins, devices, duties) {
+ *  `{pinName: [high, period]}` for the pads under PWM (OH-437), and `pullUps`
+ *  `{pinName: bool}` for the pads whose pull-up the board can state (OH-471),
+ *  each absent in the same way. */
+function levels(pins, devices, duties, pullUps) {
   served = devices ?? {};
   if (!layout) return;
   if (!pins) return;
@@ -542,7 +543,7 @@ function levels(pins, devices, duties) {
   renderTable(layout.pads);
   renderCount();
   if (scene) {
-    scene.setLevels(pins);
+    scene.setLevels(pins, pullUps);
     renderBench();
   }
 }
diff --git a/webui/static/board3d.js b/webui/static/board3d.js
index 57bb856c..08e34f7a 100644
--- a/webui/static/board3d.js
+++ b/webui/static/board3d.js
@@ -697,6 +697,10 @@ const view = {
   //: share one are labels of one pad. By name and not on the mesh, which
   //: `carvePins` replaces.
   nets: new Map(),
+  //: Pad name -> whether the board says its pull-up is on (OH-471), from the
+  //: layout and then from each poll. By name for the reason `nets` is, and a
+  //: pad the board says nothing about is not in it.
+  pullUps: new Map(),
   bench: null,       // parts and wires; outlives a board change
   parts: [],         // every part on the bench, in the order they arrived
   wires: [],         // every wire, connected or being dragged
@@ -1349,6 +1353,7 @@ export function showBoard(layout, model = null) {
   const top = BOARD_THICKNESS / 2 + PAD_LIFT + PAD_HEIGHT / 2;
   view.underside = [];
   view.nets = new Map(layout.pads.map((pad) => [pad.pin, pad.net]));
+  view.pullUps = new Map(layout.pads.map((pad) => [pad.pin, pad.pull_up]));
   // Until a model arrives nothing has set one (OH-216).
   view.placement = null;
   for (const pad of layout.pads) {
@@ -2109,6 +2114,10 @@ function supplyOf(layout) {
     typical: spec.typical === true,
     inputHighVolts: spec.input_high_volts ?? null,
     inputLowVolts: spec.input_low_volts ?? null,
+    //: The pull-up that gives the least current, or the typical one, and the
+    //: strongest where the datasheet bounds it (OH-471).
+    pullUpOhms: spec.pull_up_ohms ?? null,
+    pullUpMinOhms: spec.pull_up_min_ohms ?? null,
     //: Whether the board's description can be told a voltage, and a device on
     //: a bus (OH-444). `webui/api.py`'s `supply_view` always sends both.
     adc: spec.adc !== false,
@@ -2254,9 +2263,12 @@ function repaint(post) {
   post.material.color.copy(colour);
 }
 
-/** Recolour without rebuilding. `levels` is `{pinName: state}`. */
-export function setLevels(levels) {
+/** Recolour without rebuilding. `levels` is `{pinName: state}`, and `pullUps`
+ *  `{pinName: bool}` from the same poll, or absent from a board that cannot
+ *  say: a pad it leaves out has no pull-up in the circuit (OH-471). */
+export function setLevels(levels, pullUps) {
   if (!view.renderer || !levels) return;
+  view.pullUps = new Map(Object.entries(pullUps ?? {}));
   for (const [pin, posts] of view.pads) {
     for (const post of posts) {
       post.userData.state = levels[pin] ?? "unknown";
@@ -3317,6 +3329,7 @@ function applyCircuit() {
     pads: padMeshes().map((post) => ({
       name: post.userData.pin, net: view.nets.get(post.userData.pin),
       state: post.userData.state,
+      pullUp: view.pullUps.get(post.userData.pin),
     })),
     parts: view.parts.map((part) => ({
       label: part.userData.label,
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 362893ef..3fdc2809 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -73,12 +73,29 @@
 // solve: it invents no level, and "open" stays open. A board whose supply
 // states no input levels gets an empty map, and nothing is posted to it.
 //
+// ## A pad's pull-up is a resistor to the supply (OH-471)
+//
+// A pad left an input with its pull-up on is stamped as the chip's own
+// resistor to its supply, `supply.pullUpOhms`, so 10 kohm from it to ground is
+// a divider and not 0 V. A board that does not say whether a pull-up is on
+// gets none stamped, and so does one whose supply states no resistance.
+//
+// **The board already pulls its own pad**, so a pulled pad that nothing else
+// decides is still "open": what the sketch then reads is the board's rule, and
+// a voltage held on it here would be a second opinion of the same resistor.
+//
+// The figure is the datasheet's largest, which makes a current through it the
+// lower bound the header above asks for. A voltage has no such safe end, so
+// where the smallest is stated too, `pullUpMinOhms`, the bench is solved at
+// both and a pad is "low" only where both say so. `volts` carries the first,
+// the lowest the pad can sit at. Pull-downs are not modelled.
+//
 // ## A push button is a join or nothing (OH-460)
 //
 // Held down, its two terminals are one net; up, they are two. It stamps no
 // element either way, so an input it reaches while up is still "open" and the
-// pin's own pull-up, which is the board's and not the bench's, decides what
-// the sketch reads. Its contact resistance is not modelled.
+// board's own rule for that pin, its pull-up with it, decides what the sketch
+// reads. Its contact resistance is not modelled.
 //
 // **And the voltage itself, in `volts`** (OH-161 step 4): every input whose
 // node the solve decided -- past a level or between the two -- carries its
@@ -140,6 +157,11 @@ export const RAILS = {
 //: rather than quietly making this paragraph false.
 export const LIT_AMPS = 5e-4;
 
+//: Under this a part's current is taken as the solve's own leakage -- `GMIN`
+//: and `OFF_OHMS`, nanoamps -- and is said as none. It is a judgement: ten
+//: microamps, the least `milliamps` writes as anything.
+const FLOWING_AMPS = 1e-5;
+
 //: Where the wiper stands, as a fraction of the element from lead A. **A
 //: stated constant, not a measurement**: the bench has no knob to turn yet,
 //: so the trimmer sits at the middle of its travel and this is the one line
@@ -407,6 +429,11 @@ export function milliamps(amps) {
   return `${mA.toFixed(2)} mA`;
 }
 
+/** How a pull-up's resistance reads in a sentence. */
+function kilohms(ohms) {
+  return `${ohms / 1000} kohm`;
+}
+
 /**
  * What every part on the bench is doing, and why.
  *
@@ -418,8 +445,12 @@ export function milliamps(amps) {
  *           name -> `{sourceOhms, sinkOhms}` -- where the board states them
  *           (OH-161); and `adc` and `i2c`, false where the board converts no
  *           voltage or puts no device on a bus, and taken as true where
- *           absent (OH-444)
- *   pads    `[{name, net, state}]` — the four states `webui/api.py` defines;
+ *           absent (OH-444); and `pullUpOhms` and `pullUpMinOhms`, the largest
+ *           and the smallest a pad's pull-up may be, where it states them
+ *           (OH-471)
+ *   pads    `[{name, net, state, pullUp}]` — the four states `webui/api.py`
+ *           defines; `pullUp` is true or false where the board says whether
+ *           the pad's pull-up is on, and absent where it does not (OH-471);
  *           names with one `net` are labels of one pad, and a pad with none
  *           is its own (OH-459)
  *   parts   `[{label, model}]` — index is the identity, `model` may be null;
@@ -539,6 +570,8 @@ export function analyse(bench) {
   for (const key of wiring.keys()) nodeOf(key);
 
   const elements = [];
+  //: The nodes of the pads whose pull-up is on, for `pullUps`.
+  const pulledAt = [];
   const shorted = [];
   const railAt = new Map();
   for (const pad of bench.pads) {
@@ -572,10 +605,10 @@ export function analyse(bench) {
                         amps: bench.supply.volts * g });
       }
     }
-    // `input` is high impedance and stamps nothing, which is what a pin
-    // configured as an input is. Its pull-up is not modelled and this is the
-    // one place that would change if it were. `unknown` stamps nothing either,
-    // and every part that reaches it is reported unanswerable below.
+    // `input` is high impedance and stamps nothing but its own pull-up, where
+    // the board says that is on. `unknown` stamps nothing, and every part that
+    // reaches it is reported unanswerable below.
+    if (pulled(pad, supply)) pulledAt.push(where);
   }
 
   if (shorted.length) {
@@ -644,8 +677,18 @@ export function analyse(bench) {
     }
   }
 
-  const solved = solve({ nodes: count, elements });
-  if (!solved.ok) {
+  // Every pull-up at one resistance, each stamped as a pad driven high is.
+  const pullUps = (ohms) => pulledAt.flatMap((where, index) => [
+    { kind: "resistor", id: `pull:${index}`, a: where, b: 0, ohms },
+    { kind: "current", id: `pulled:${index}`, a: 0, b: where, amps: supply.volts / ohms },
+  ]);
+  const everything = [...elements, ...pullUps(supply.pullUpOhms)];
+  const solved = solve({ nodes: count, elements: everything });
+  // The same bench with every pull-up as strong as the datasheet lets it be.
+  const strongest = pulledAt.length && supply.pullUpMinOhms
+    ? solve({ nodes: count, elements: [...elements, ...pullUps(supply.pullUpMinOhms)] })
+    : solved;
+  if (!solved.ok || !strongest.ok) {
     for (const index of wired) report[index].reason = "in a circuit that could not be solved";
     return { ok: false, parts: report, inputs, volts,
              note: "This circuit did not settle in " + MAX_PASSES + " passes. " +
@@ -655,7 +698,9 @@ export function analyse(bench) {
   // Ground and every rail: the nodes a source holds. See `groups`.
   const fixed = new Set([0]);
   for (const element of elements) if (element.kind === "source") fixed.add(element.a);
-  const grouped = groups(elements, solved.on, fixed);
+  const grouped = groups(everything, solved.on, fixed);
+  // What is decided with no pull-up there: what a pulled pad is read from.
+  const unpulled = groups(elements, solved.on, fixed);
   // The groups a driven pin can move, and the groups a value nobody
   // published can: a pad this board cannot answer for, or either end of a
   // part with no model (OH-161).
@@ -684,9 +729,35 @@ export function analyse(bench) {
   }
   //: Whether a part's current ran through a pin whose drive is only
   //: typical: the file header says what is then said, and what is not.
-  const typical = (index, names) => supply.typical === true
-    && names.some((name) => drivenGroups.has(
+  const typical = (index, names, moved = drivenGroups) => supply.typical === true
+    && names.some((name) => moved.has(
       grouped.group(nodeOf(terminalKey(index, name)))));
+  // The groups a pull-up can move. Apart from `drivenGroups`, because a
+  // typical pull-up is a fraction of a milliamp and lifts no verdict. A pad
+  // wired to a rail is in no group, and its pull-up moves nothing.
+  const pulledGroups = new Set(pulledAt.map((where) => grouped.group(where))
+    .filter((group) => group !== null));
+  // What a part carries at the pull-up that gives it less, so that "at least"
+  // holds with every pull-up at the one figure and with every one at the other.
+  const through = (id) => {
+    const [one, other] = [solved, strongest].map(({ amps }) => amps[id] ?? 0);
+    return Math.abs(other) < Math.abs(one) ? other : one;
+  };
+  //: A part's current in words.
+  const carrying = (amps, index, names) => {
+    if (assumed) {
+      return "conducting, but a part with no electrical model is in the same circuit";
+    }
+    if (typical(index, names)) {
+      // Said as typical (OH-161): neither a lower bound nor an upper one.
+      return `about ${milliamps(amps)} through it, at the ${supply.chip}'s ` +
+             `typical drive -- not a bound`;
+    }
+    return typical(index, names, pulledGroups)
+      ? `about ${milliamps(amps)} through it, with the ${supply.chip}'s ` +
+        `pull-up at its typical ${kilohms(supply.pullUpOhms)}`
+      : `at least ${milliamps(amps)} through it`;
+  };
 
   // **What each DRIVEN PIN carries, which is not what any one part carries.**
   // Two LEDs across one pad each draw 25 mA and the pad delivers 51 mA, so a
@@ -771,9 +842,9 @@ export function analyse(bench) {
     // two halves carry different currents whenever the wiper is wired, and
     // the smaller one under-reports what the part is doing.
     const signed = model?.kind === "potentiometer"
-      ? Math.max(Math.abs(solved.amps[`part:${index}:aw`] ?? 0),
-                 Math.abs(solved.amps[`part:${index}:wb`] ?? 0))
-      : (solved.amps[`part:${index}`] ?? 0);
+      ? Math.max(Math.abs(through(`part:${index}:aw`)),
+                 Math.abs(through(`part:${index}:wb`)))
+      : through(`part:${index}`);
     // **A diode's current is signed and a resistor's is not**, and that is a
     // fact about the parts rather than a convenience. A diode has a forward
     // direction, so the sign of its current says whether it is being driven or
@@ -791,6 +862,12 @@ export function analyse(bench) {
                      "conductor of unknown value and no current is claimed";
       continue;
     }
+    if (amps > FLOWING_AMPS && amps <= LIT_AMPS) {
+      // What a pull-up can feed a part, for one: 5 V through 60 kohm.
+      entry.drive = "off";
+      entry.reason = `${carrying(amps, index, names)}; too little to draw as lit`;
+      continue;
+    }
     if (model.kind !== "diode" && amps <= LIT_AMPS) {
       // **Its own sentence rather than the diode's, and the branch earns its
       // place by saying something different.** A resistor carries current
@@ -829,12 +906,7 @@ export function analyse(bench) {
     // nor an upper one, so no warning and no verdict rests on it, and a limit
     // it passes is said as typically passed (`typicallyPast`).
     const rough = typical(index, names);
-    entry.reason = entry.amps === null
-      ? "conducting, but a part with no electrical model is in the same circuit"
-      : rough
-        ? `about ${milliamps(amps)} through it, at the ${supply.chip}'s ` +
-          `typical drive -- not a bound`
-        : `at least ${milliamps(amps)} through it`;
+    entry.reason = carrying(amps, index, names);
     // The busiest driven pin this part reaches. One part can touch two of
     // them -- an LED from a high pad to a low one -- and the one that is
     // closest to its limit is the one worth naming.
@@ -875,9 +947,9 @@ export function analyse(bench) {
   //: between two parts, so a series circuit has to borrow a pin.
   //:
   //: **That is not a trick and it is worth saying why**: a pad the firmware
-  //: leaves as an input is high impedance, stamps nothing into the netlist
-  //: above, and is therefore exactly a floating node. The circuit OH-80 exists
-  //: to make possible was verified that way.
+  //: leaves as an input, its pull-up off, is high impedance, stamps nothing
+  //: into the netlist above, and is therefore exactly a floating node. The
+  //: circuit OH-80 exists to make possible was verified that way.
   //:
   //: Shown only when there are two or more parts and one of them has a leg in
   //: mid-air, which is what somebody trying to chain them is looking at. On a
@@ -886,7 +958,7 @@ export function analyse(bench) {
   const JUNCTION_NOTE =
     "To put parts in series, drag from one part's terminal to another's --\n" +
     "a wire's ends may be two parts since OH-116 -- or borrow a pad the " +
-    "firmware leaves as an INPUT as the junction: an input is high "
+    "firmware leaves as an INPUT, its pull-up off, as the junction: it is high "
     + "impedance and stamps nothing into the netlist, so it is exactly a " +
     "floating node. D13 \u2192 resistor \u2192 D12 \u2192 LED \u2192 GND is a current-limited " +
     "LED wired the borrowed way.";
@@ -908,12 +980,11 @@ export function analyse(bench) {
     const sentence = pinSentence(name, amps, bench.supply);
     if (sentence) notes.push(sentence);
   }
-  notes.push(...readInputs(supply, bench.pads, inputs, volts, nodeOf, solved,
-                           grouped, blindGroups));
+  const solution = { nodeOf, solved, strongest, grouped, unpulled, blindGroups };
+  notes.push(...readInputs(supply, bench.pads, inputs, volts, solution));
   // Only where the board has a bus to state a device to.
   if (hasBus) {
-    notes.push(...readDevices(bench, report, wiring, nodeOf, solved, grouped,
-                              blindGroups));
+    notes.push(...readDevices(bench, report, wiring, solution));
   }
   if (assumed) {
     notes.push("One part on this bench publishes no electrical model, so no " +
@@ -928,30 +999,37 @@ export function analyse(bench) {
 }
 
 /**
- * The bench with one entry per pad, `{name, labels, state}`, and every wire on
- * the pad its label names (OH-459).
+ * The bench with one entry per pad, `{name, labels, state, pullUp}`, and every
+ * wire on the pad its label names (OH-459).
  *
  * An Uno prints PC4 as `A4` and again as `SDA`, and a XIAO's `D3` is drawn on
  * both its faces. An entry each made the first two nodes of one, solved apart,
  * and the second two drivers of one, at half the pad's resistance. `name` is
  * the net's, and `labels` the names it is drawn under, that one first. Entries
- * that disagree on the state leave the pad `unknown`.
+ * that disagree on the state leave the pad `unknown`, and on the pull-up leave
+ * that unsaid.
  */
 function onePadPerNet(bench) {
   const pads = new Map();
   const netOf = new Map();
-  for (const { name, net = name, state } of bench.pads) {
+  for (const { name, net = name, state, pullUp } of bench.pads) {
     netOf.set(name, net);
-    if (!pads.has(net)) pads.set(net, { name: net, labels: [net], state });
+    if (!pads.has(net)) pads.set(net, { name: net, labels: [net], state, pullUp });
     const pad = pads.get(net);
     if (!pad.labels.includes(name)) pad.labels.push(name);
     if (pad.state !== state) pad.state = "unknown";
+    if (pad.pullUp !== pullUp) pad.pullUp = undefined;
   }
   return { ...bench, pads: [...pads.values()],
            wires: bench.wires.map((wire) => ({
              ...wire, pad: netOf.get(wire.pad) ?? wire.pad })) };
 }
 
+/** Whether this pad's pull-up is on and what it is made of is published. */
+function pulled(pad, supply) {
+  return pad.state === "input" && pad.pullUp === true && Boolean(supply.pullUpOhms);
+}
+
 /** What a sentence calls a pad: every label it is drawn under, `A4/SDA`. */
 function printed(pad) {
   return pad.labels.join("/");
@@ -971,6 +1049,10 @@ function printed(pad) {
  * sits. Kept "open" rather than at the last level, because holding a level
  * would be a hysteresis these pads do not have by default.
  *
+ * **A pulled pad is decided by what is on it besides pull-ups** (OH-471), and
+ * any pad is "low" only where the strongest pull-up the datasheet allows
+ * leaves it so: the file header says why for both.
+ *
  * **Every decided voltage goes into `volts` as well**, between the levels or
  * past one (step 4): it is what an ADC converts, and a divider's midpoint is
  * exactly the voltage a digital input cannot read. Not on a board whose
@@ -979,9 +1061,14 @@ function printed(pad) {
  * Every label of a pad is answered, alike, and the note names the pad once,
  * by all of them (OH-459).
  */
-function readInputs(supply, pads, inputs, volts, nodeOf, solved, grouped, blindGroups) {
+function readInputs(supply, pads, inputs, volts, solution) {
+  const { nodeOf, solved, strongest, grouped, unpulled, blindGroups } = solution;
   const converts = supply.adc !== false;
   const between = [];
+  //: Pads that sit in different places at the two ends of the pull-up.
+  const spread = [];
+  //: Pads told open whose own pull-up is on.
+  const pulledOpen = [];
   const blind = [];
   for (const pad of pads) {
     const { name, labels } = pad;
@@ -990,17 +1077,33 @@ function readInputs(supply, pads, inputs, volts, nodeOf, solved, grouped, blindG
     const at = nodeOf(`pad:${name}`);
     const group = grouped.group(at);
     if (group !== null && blindGroups.has(group)) { blind.push(said); continue; }
-    if (!grouped.decided(at)) continue;
+    const own = pulled(pad, supply);
+    if (!(own ? unpulled : grouped).decided(at)) continue;
     const solvedVolts = solved.volts[at];
+    const topVolts = Math.max(solvedVolts, strongest.volts[at]);
     const level = solvedVolts >= supply.inputHighVolts ? "high"
-      : solvedVolts <= supply.inputLowVolts ? "low" : "open";
+      : topVolts <= supply.inputLowVolts ? "low" : "open";
     for (const label of labels) {
       inputs[label] = level;
       if (converts) volts[label] = Math.round(solvedVolts * MICROVOLTS) / MICROVOLTS;
     }
-    if (level === "open") between.push(`${said} is at ${solvedVolts.toFixed(2)} V`);
+    if (level !== "open") continue;
+    const [here, top] = [solvedVolts, topVolts].map((v) => `${v.toFixed(2)} V`);
+    if (here === top) between.push(`${said} is at ${here}`);
+    else spread.push(`${said} is at ${here}, or ${top}`);
+    if (own) pulledOpen.push(said);
   }
   const notes = [];
+  if (spread.length) {
+    notes.push(`${spread.join(" and ")}, as a pull-up is ` +
+               `${kilohms(supply.pullUpOhms)} or ${kilohms(supply.pullUpMinOhms)}. ` +
+               `The ${supply.chip} is guaranteed to read low at ` +
+               `${supply.inputLowVolts} V and under and high at ` +
+               `${supply.inputHighVolts} V and over, so the board's digital ` +
+               `input is told nothing drives it` +
+               (converts ? ` -- and an analogRead of it, where the pin has an ` +
+                           `ADC channel, samples the first voltage.` : `.`));
+  }
   if (between.length) {
     notes.push(`${between.join(" and ")}, between the ${supply.inputLowVolts} V ` +
                `the ${supply.chip} is guaranteed to read as low and the ` +
@@ -1009,6 +1112,10 @@ function readInputs(supply, pads, inputs, volts, nodeOf, solved, grouped, blindG
                (converts ? ` -- and an analogRead of it, where the pin has an ` +
                            `ADC channel, samples that voltage.` : `.`));
   }
+  if (pulledOpen.length) {
+    notes.push(`A digitalRead of ${pulledOpen.join(" or ")} then answers its ` +
+               `own pull-up, high.`);
+  }
   if (blind.length) {
     notes.push(`${blind.join(" and ")} would read whatever a part with no ` +
                `published model, or a pad this board cannot answer for, made ` +
@@ -1030,10 +1137,12 @@ function readInputs(supply, pads, inputs, volts, nodeOf, solved, grouped, blindG
  * GND; and each of A0 to A2 is "high" or "low" against the model's own VIH
  * and VIL ratios of that supply. An address pin nothing holds, or one
  * between the two levels, leaves the part with no address and no device; so
- * does a node a stood-in value decides, as for any input (`readInputs`).
+ * does a node a stood-in value decides, as for any input (`readInputs`). A
+ * pad's pull-up may hold an address pin and is not a supply (OH-471).
  * `celsius` is not here: the bench's part carries it, `board3d.js` adds it.
  */
-function readDevices(bench, report, wiring, nodeOf, solved, grouped, blindGroups) {
+function readDevices(bench, report, wiring, solution) {
+  const { nodeOf, solved, strongest, grouped, unpulled, blindGroups } = solution;
   const notes = [];
   for (const [index, part] of bench.parts.entries()) {
     const model = part.model;
@@ -1045,16 +1154,16 @@ function readDevices(bench, report, wiring, nodeOf, solved, grouped, blindGroups
 
     // "held", "open" (nothing decides the node) or "blind" (a value nobody
     // published does): the reader's next step differs, so the words do.
-    const holding = (name) => {
+    const holding = (name, by) => {
       const at = nodeOf(terminalKey(index, name));
       const group = grouped.group(at);
       if (group !== null && blindGroups.has(group)) return "blind";
-      return grouped.decided(at) ? "held" : "open";
+      return by.decided(at) ? "held" : "open";
     };
     const blindWords = "on a node that a part with no published model, or " +
                        "a pad this board cannot answer for, decides";
     const micro = (value) => Math.round(value * MICROVOLTS) / MICROVOLTS;
-    const volts = (name) => solved.volts[nodeOf(terminalKey(index, name))];
+    const volts = (name, from = solved) => from.volts[nodeOf(terminalKey(index, name))];
     const padsOn = (name) => {
       const root = wiring.find(terminalKey(index, name));
       return bench.pads.filter((pad) =>
@@ -1085,7 +1194,7 @@ function readDevices(bench, report, wiring, nodeOf, solved, grouped, blindGroups
         return { why: `its SCL is on ${printed(lines.SCL)}, as its SDA is` };
       }
       for (const word of ["blind", "open"]) {
-        const names = ["VDD", "GND"].filter((name) => holding(name) === word);
+        const names = ["VDD", "GND"].filter((name) => holding(name, unpulled) === word);
         if (!names.length) continue;
         const are = names.length > 1 ? "are" : "is";
         return { why: `its ${names.join(" and ")} ${are} ` +
@@ -1100,14 +1209,16 @@ function readDevices(bench, report, wiring, nodeOf, solved, grouped, blindGroups
       const high = micro(model.inputHighRatio * vdd);
       const address = {};
       for (const pin of ["A0", "A1", "A2"]) {
-        const holds = holding(pin);
+        const holds = holding(pin, grouped);
         if (holds === "blind") return { why: `its ${pin} is ${blindWords}, so it has no address` };
         if (holds === "open") return { why: `its ${pin} is open, so it has no address` };
         const level = micro(volts(pin) - ground);
-        if (level <= low) address[pin] = "low";
+        // At the strongest pull-up, as `readInputs` asks of a low pad.
+        const top = Math.max(level, micro(volts(pin, strongest) - volts("GND", strongest)));
+        if (top <= low) address[pin] = "low";
         else if (level >= high) address[pin] = "high";
         else {
-          return { why: `its ${pin} is at ${level.toFixed(2)} V, which it is ` +
+          return { why: `its ${pin} is at ${(level > low ? level : top).toFixed(2)} V, which it is ` +
                         `guaranteed to read as neither low (at most ` +
                         `${low.toFixed(2)} V) nor high (at least ` +
                         `${high.toFixed(2)} V), so it has no address` };
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index 232e89e9..35ad3371 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -1226,8 +1226,9 @@ function renderBoardState(state) {
   // page where it failed -- no WebGL, a vendored three.js that would not parse
   // -- behaves exactly as this file did before the pin view existed.
   // `devices` rides the same poll: the parts the bench has put on the board's
-  // I2C bus, and what each would report (OH-161 step 5).
-  window.boardPins?.levels(state.pins, state.devices);
+  // I2C bus, and what each would report (OH-161 step 5). `duties` is OH-437's,
+  // and `pull_ups` the pads whose pull-up the board can state (OH-471).
+  window.boardPins?.levels(state.pins, state.devices, state.duties, state.pull_ups);
   previousBoard = Object.fromEntries(
     state.registers.map((register) => [register.name, register.value]),
   );
```

**Note 2026-12-24:** No blocker MOI can check, per MOI's blocked sweep: MOI cannot tell what it waits on: The ticket text is cut off in the middle of its Acceptance list ("[…]"), and the pasted diff has no commit sha or note naming a blocker. Nothing visible names a ticket, date, commit or file it waits on. The diff already carries OH-471 changes to circuit.js and emulator.js, but without a commit sha I. The sweep rechecks it on 2026-12-31; a note naming what it waits on (a ticket, an owner decision or an outside dependency) is read before then, and if its rechecks find no change it goes to the owner to close.

**Note 2026-12-25:** OH-485 landed (f6c20709) and the waiting patch's part for webui/static/board3d-panel.js must change: levels() takes no arguments now and reads /api/board/state itself, painting only when state.board is the drawn board. A fourth argument pullUps would be ignored; inside levels() take state.pull_ups beside state.duties instead. The test lines asserting levels(pins, devices, duties, pullUps) change with it, and in tests/webui/test_board3d.py a scenario's state is what the poll() helper sets. Read in the patch, which was not run on this.

**Note 2026-12-25:** No blocker MOI can check, per MOI's blocked sweep: MOI cannot tell what it waits on: The latest note (2026-12-25) says OH-485 has landed at f6c20709, so the ticket no longer waits on it. The remaining blocker is a rewrite of the waiting patch for webui/static/board3d-panel.js: levels() now takes no arguments and should read state.pull_ups beside state.duties, and the test lines and. The sweep rechecks it on 2027-01-01; a note naming what it waits on (a ticket, an owner decision or an outside dependency) is read before then, and if its rechecks find no change it goes to the owner to close.

**Note 2027-01-02:** No blocker MOI can check, per MOI's blocked sweep: its notes name nothing MOI can check. The sweep rechecks it on 2027-01-09; a note naming what it waits on (a ticket, an owner decision or an outside dependency) is read before then, and if its rechecks find no change it goes to the owner to close.
