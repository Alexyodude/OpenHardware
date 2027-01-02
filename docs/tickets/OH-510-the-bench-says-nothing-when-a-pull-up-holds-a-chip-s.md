---
id: OH-510
title: The bench says nothing when a pull-up holds a chip's pad above its own supply
status: blocked
priority: P2
owner: worker/oh-510
created: '2026-12-25'
---

Found in OH-493. When something outside holds an input or bus pad above the chip's supply, the page's bench says nothing about it. The ESP32-C3's pads take at most VDD + 0.3 V, 3.6 V on these boards (datasheet v2.5, Table 5-4, p.56, `High-level input voltage` max), so a pull-up to the 5V pad is past what the chip is published to take. The bench reads the pad as high and its note stays empty.

Reproduced on 2026-12-24 on OH-493's branch `oh-493-over-481`, with the test's ESP32-C3 board:

- 4.7k from D4 to 5V, D4 an input: D4 reads "high" at 5 V, note null.
- 4.7k from D4 and from D5 to 5V beside an MCP9808, on its bus: the sensor is a device at 5 V and at 3.3 V, note null.

It was not run on plain master, where the solver does not yet have the patches that branch stands on.

What it takes: a figure for each chip that publishes one, beside `input_high_volts` in its `SUPPLY` and cited the same way (`webui/boards/esp32c3.py`, `esp32c5.py`, `esp32c6.py`, `samd21.py`, `atmega328p.py`, each from its own datasheet), and a sentence from `analyse` in `webui/static/circuit.js` where a pad is held past it. A chip that publishes none gets no sentence. The board modules cite v2.4 of the C3's datasheet; read the figure in the edition you cite.

OH-161 claims `webui/static/circuit.js`, `tests/webui/test_circuit.py` and ESP32 board modules today, so this ticket names no touches. Take it after OH-161 gives them back and the waiting patches on circuit.js land.

**Note 2026-12-25:** Skipped by the OH-506 batch on 2026-12-25: waits for OH-161, which is in progress and claims webui/static/circuit.js, tests/webui/test_circuit.py and the ESP32 board modules, and for the patches waiting on circuit.js. It is also more than one slice: a cited figure in five board modules and a new sentence from analyse. Nothing was changed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. OH-161 still claims `webui/static/circuit.js`, `webui/static/board3d.js`, `tests/webui/test_circuit.py` and the three ESP32 board modules, so nothing is claimed here. The change is built and tested in a copy outside the repository, and its patch goes into this ticket. `tools/tickets/tickets.mjs` is not in the repository; `tools/tickets.py` is what is used, and the milestones are written by hand.

## Milestones

- [x] Each board module with a `SUPPLY` states the highest voltage its datasheet lets a pad be held at, cited to the edition, table and page it was read in, or says in `cited` that there is none, shown by a test that fails on the code before
- [x] A 3.3 V board with 4.7k from an input pad to 5V gets a bench note that names the pad, the voltage it is held at and the 3.6 V the ESP32-C3 publishes, and the same for each line of an MCP9808's bus, shown by tests that fail on the code before
- [x] A pad at or under the figure, a pad held through a part with no model, and a chip that publishes no figure each get no such note, shown by tests
- [x] tests/webui/test_circuit.py passes with the change, and every other suite and checker fails only where its base does
- [x] A reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies over the ones it waits for and its tests pass from it

## Where it stands, 2026-12-25

**The fix is written, reviewed and tested, and it is not on master.** It is the patch below, and this ticket is `blocked`: OH-161 claims most of its files, and the patch stands on OH-493's, which is not on master either.

### What it does

- An input pad held past the figure gets a sentence in the bench note: "Left to what is wired, D1 sits at about 5.000 V, past the 3.6 V the ESP32-C3's datasheet gives as the most a pad may be held at."
- Each line of an MCP9808's bus gets the same, judged as it sits when the bus is let go. With 4.7k from D4 and D5 to 5V, both are named at about 4.839 V, whether or not the sensor is stated to the board. Two sensors on one bus name each line once.
- The figure is `pad_max_volts` in each `SUPPLY`, cited there, and `supplyOf` in `board3d.js` hands it to `analyse` as `padMaxVolts`. A supply without one gets no sentence.

| Chip | Figure | Where it was read |
| --- | --- | --- |
| ESP32-C3 | 3.6 V | v2.4 Table 5-4, p.55, VIH max |
| ESP32-C5 | 3.6 V | v1.5 Table 5-4, p.71, VIH max |
| ESP32-C6 | 3.6 V | v1.5 Table 5-4, p.65, VIH max |
| SAM D21 | 3.9 V | DS40001882L Table 37-2, p.907, absolute maximum |
| ATmega328P | 5.5 V | DS40002061B section 30.1, p.322, absolute maximum |

### What it does not do

- **No 3.3 V board on the page can reach the sentence today.** `RAILS` leaves `VBUS` and `+5V` out on purpose, because they are five volts only while a USB cable is in, and the one board with a pad named `5V` is the Uno, whose limit is 5.5 V. The sentence is reached from `analyse` with a `5V` pad on the bench, which is how the tests and this ticket's own reproduction build it.
- The solve has no protection diode, and a real one may hold the pad lower. The current that takes is not checked against the SAM D21's rating (Table 37-17, page 917).
- The three ESP32 figures are operating limits and the other two are stress ratings. The sentence calls each "the most a pad may be held at".
- A pad the chip drives is not asked about, nor a bus with a line on a rail or a line on two pads.

### What was run

- **The new tests on the code before:** the two that expect the sentence, the page test and the supply test fail there. The two that expect no sentence pass there, as they should.
- **tests/webui/test_circuit.py:** 138 pass.
- **test_circuit.py with test_bench_drive.py, cores built:** 171 pass, 3 skip, 1 fails: `test_what_an_uno_cannot_hold_does_not_stop_a_button_beside_it`, which fails the same way on the branch this stands on.
- **Every other suite:** 17 failures, 15 of them in tests/avr and 2 in `test_bench_board_change.py`, the same ones as the branch this stands on.
- **The checkers:** licences, deltas, banned symbols and board claims pass. The layering, board contract and part schema checkers skip for want of a PICSimLab source checkout. `ruff` finds what it found before.
- **Fourteen clauses of the change broken in turn:** a test fails for every one.
- **An opus review** rejected the first version, over a false comment and an untested guard among others, and approved this one. On 60,000 random benches, everything `analyse` returns besides the note was the same as before, and the sentence agreed with the reviewer's own check for input pads.
- Not run: the page in a browser, and the change on plain master.

### To land it

1. Wait for OH-161 to give the files back and for OH-493 to land, which itself waits for OH-481, OH-471 and OH-476. Then `tickets.py set OH-510 --touch webui/static/circuit.js webui/static/board3d.js webui/boards/esp32c3.py webui/boards/esp32c5.py webui/boards/esp32c6.py webui/boards/samd21.py webui/boards/atmega328p.py tests/webui/test_circuit.py tests/webui/test_bench_drive.py`. OH-530 names `webui/boards/samd21.py` too, for one page number in another citation; if it is open, land after it or beside it.
2. Take the patch out of this file and `git apply --3way` it, or cherry-pick the local branch that fits the tree:
   - `oh-510-over-493`, over `oh-493-over-481`. This is the patch below.
   - `oh-510-owner`, over `oh-493-owner`, where OH-483 has not landed. That tree has no `isBlind`, so the loop asks `!blindGroups.has(grouped.group(at))`.
   - `oh-510-over-516-over-493` and `oh-510-over-515-over-493`, where OH-516, or OH-516 and OH-515, landed first; the second is also clean over OH-523. The new note goes before that tree's `if (standIns.length)` note, and the old `if (assumed)` note stays gone.
3. Run tests/webui/test_circuit.py and tests/webui/test_bench_drive.py, then the suites and `python tools/checkall.py`.

Over OH-492 or OH-504 it conflicts in three places, and that is not worked out, because those branches do not hold OH-493. OH-504 renames the inner solve to `answers`, so `letGo` has to call `answers` there.

## The patch

```diff
diff --git a/tests/webui/test_bench_drive.py b/tests/webui/test_bench_drive.py
index f7df0e2c..92e47c03 100644
--- a/tests/webui/test_bench_drive.py
+++ b/tests/webui/test_bench_drive.py
@@ -355,6 +355,21 @@ def test_a_board_that_states_no_input_levels_is_posted_nothing(tmp_path):
     assert got["posted"] == [], got["posted"]
 
 
+def test_the_most_a_pad_may_be_held_at_reaches_the_solve(tmp_path):
+    """`supplyOf` hands the board's own figure on (OH-510). No 3.3 V board has
+    a pad that solves to 5 V, so the board's 3.6 V is lowered to 3 V here, and
+    a resistor from D1 to 3V3_OUT is then past it."""
+    steps = [["levels", {"D1": "input"}], ["add"],
+             ["connect", "D1", "lead A"], ["connect", "3V3_OUT", "lead B"]]
+    low = layout()
+    assert low["supply"]["pad_max_volts"] == 3.6
+    low["supply"]["pad_max_volts"] = 3.0
+    said = [run_page(tmp_path, STEPS, {"layout": board, "steps": steps})["notes"][-1]
+            for board in (layout(), low)]
+    assert said[0] is None, said
+    assert "D1 sits at about 3.300 V, past the 3 V the ESP32-C3's" in said[1], said
+
+
 def test_a_pull_up_reaches_the_solve_from_the_drawing_and_from_the_poll(tmp_path):
     """**The page's half of OH-471.** A 220 ohm resistor from D1 to D2, both
     inputs, is what tells a pull-up from none without a second part: with
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 9a07a0fe..4ec515a7 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -52,7 +52,7 @@ UNO = {
     "chip": "ATmega328P", "volts": 5.0, "sourceOhms": 40.0, "sinkOhms": 45.0,
     "ratedAmps": 0.020, "absoluteAmps": 0.040,
     "inputHighVolts": 3.0, "inputLowVolts": 1.5,
-    "pullUpOhms": 50000.0, "pullUpMinOhms": 20000.0,
+    "pullUpOhms": 50000.0, "pullUpMinOhms": 20000.0, "padMaxVolts": 5.5,
 }
 
 #: A 5 mm LED as `tools/import_3d_model.py`'s `LED_ELECTRICAL` describes it.
@@ -145,6 +145,7 @@ C3 = {
     "chip": "ESP32-C3", "volts": 3.3, "sourceOhms": 33.0, "sinkOhms": 35.4,
     "ratedAmps": None, "absoluteAmps": None, "typical": True,
     "inputHighVolts": 2.475, "inputLowVolts": 0.825, "pullUpOhms": 45000.0,
+    "padMaxVolts": 3.6,
 }
 
 #: A XIAO ESP32-C3's pads as `webui/api.py` sends them while a sketch runs
@@ -981,10 +982,10 @@ def test_the_bench_uses_the_boards_own_published_supply(tmp_path):
         supply = module.SUPPLY
         # Every value carries its provenance, the rule `Electrical` and `SPECS`
         # both keep: a number without one is the defect this area re-learns.
-        # The three a board states only where it has them -- `typical` and the
-        # two input levels (OH-161) -- are held to the same rule when present.
+        # The ones a board states only where it has them, `typical` and the two
+        # input levels (OH-161) first, are held to the same rule when present.
         for name in ("volts", "source_ohms", "sink_ohms", "rated_amps",
-                     "absolute_amps", *(name for name in (
+                     "absolute_amps", "pad_max_volts", *(name for name in (
                          "typical", "input_high_volts", "input_low_volts",
                          "pad_ohms", "pull_up_ohms", "pull_up_min_ohms")
                          if name in supply)):
@@ -1003,6 +1004,9 @@ def test_the_bench_uses_the_boards_own_published_supply(tmp_path):
         assert supply.get("input_low_volts") == want.get("inputLowVolts")
         assert supply.get("pull_up_ohms") == want.get("pullUpOhms")
         assert supply.get("pull_up_min_ohms") == want.get("pullUpMinOhms")
+        assert supply["pad_max_volts"] == want["padMaxVolts"]
+    # VDD + 0.6 V, and no expected supply above holds it.
+    assert samd21.SUPPLY["pad_max_volts"] == 3.9
 
 
 def test_each_pad_drives_at_the_current_its_reset_drive_strength_gives():
@@ -2828,6 +2832,99 @@ def test_a_sensor_sure_to_hear_its_lines_gets_no_word_about_it(tmp_path):
         assert "guaranteed to read a line" not in (got["note"] or ""), (case, got)
 
 
+def test_a_pad_held_past_what_the_chip_may_take_is_named(tmp_path):
+    """**4.7 kohm to 5V is past an ESP32-C3's 3.6 V** (OH-510), and an input
+    pad there used to read "high" with nothing said. The note names the pad,
+    where it sits and the figure. It asks nothing of the input levels, which
+    the SAMD21 does not state."""
+    up = [[4700, "D1", "5V"]]
+    says = ("Left to what is wired, D1 sits at about {} V, past the 3.6 V the "
+            "ESP32-C3's datasheet gives as the most a pad may be held at.")
+    cases = [
+        (up, {}, "5.000"),
+        (up, {"inputHighVolts": None}, "5.000"),
+        ([[1000, "D1", "5V"], [3000, "D1", "GND"]], {}, "3.750"),
+    ]
+    got = idles(tmp_path, [{"resistors": given, "supply": supply}
+                           for given, supply, _ in cases])
+    for (given, supply, held), answer in zip(cases, got, strict=True):
+        assert answer["note"] == says.format(held), (given, supply, answer)
+
+
+def test_a_bus_line_held_past_what_the_chip_may_take_is_named(tmp_path):
+    """**A bus line is judged let go**, since `Wire.begin()` leaves its pad in
+    a state the bench cannot answer for. 4.7 kohm to 5V beside the chip's own
+    45 kohm to 3.3 V leaves it at 4.839 V. It is named beside a stated device
+    and beside one with no address or no supply; once with two sensors on the
+    bus, and once where the pad is also still an input."""
+    lone = (45_000 * 5 + 4700 * 3.3) / 49_700
+    ups = [[4700, "D4", "5V"], [4700, "D5", "5V"]]
+    both = f"D4 sits at about {lone:.3f} V and D5 sits at about {lone:.3f} V, past the 3.6 V"
+    cases = [
+        ({"resistors": ups}, both, True),
+        ({"resistors": ups, "on": {"VDD": "5V"}}, both, True),
+        ({"resistors": ups[1:]}, f"wired, D5 sits at about {lone:.3f} V, past the 3.6 V", True),
+        ({"resistors": ups, "on": {"A0": "D1"}}, both, False),
+        ({"resistors": ups, "on": {"VDD": "D1"}}, both, False),
+        ({"resistors": ups, "states": {"D4": {"state": "input"}}},
+         f"D4 sits at about 5.000 V and D5 sits at about {lone:.3f} V, past the 3.6 V", True),
+    ]
+    got = idles(tmp_path, [case for case, *_ in cases])
+    for (case, held, stated), answer in zip(cases, got, strict=True):
+        assert answer["note"].count("Left to what is wired") == 1, (case, answer)
+        assert held in answer["note"], (case, answer)
+        assert (answer["device"] is not None) is stated, (case, answer)
+    twice = run(tmp_path, """
+        const ups = ["D4", "D5"].flatMap((pad, at) => [
+          {pad, part: at + 2, terminal: "a"}, {pad: "5V", part: at + 2, terminal: "b"}]);
+        const pull = {label: "R", terminals: ["a", "b"], model: {kind: "resistor", ohms: 4700}};
+        const report = analyse({supply: C3, pads: [...BUS, {name: "5V", state: "unknown"}],
+          parts: [MCP9808, MCP9808, pull, pull],
+          wires: [...MCP_WIRES, ...MCP_WIRES.map((wire) => ({...wire, part: 1})), ...ups]});
+        console.log(JSON.stringify(report.note));
+    """)
+    assert twice.count("D4 sits at about") == 1 and both in twice, twice
+
+
+def test_a_pad_the_chip_may_take_is_not_named(tmp_path):
+    """The bound is inclusive and compared at the millivolt the note prints:
+    3 V of a 5 V divider and exactly 3.6 V of one are within it. A pad held
+    through a part with no model, or through a pad this board cannot answer
+    for, sits where nobody published; a pad the chip drives is not held by
+    what is wired; and a chip that publishes no figure gets no sentence, on a
+    pad or on a bus line."""
+    up = [4700, "D1", "5V"]
+    cases = [
+        {"resistors": [[2000, "D1", "5V"], [3000, "D1", "GND"]]},
+        {"resistors": [[1400, "D1", "5V"], [3600, "D1", "GND"]]},
+        {"resistors": [[1400, "D1", "5V"], [3600.5, "D1", "GND"]]},
+        {"resistors": [[4700, "D1", "3V3_OUT"], [4700, "D4", "3V3_OUT"]]},
+        {"resistors": [[None, "D1", "5V"]]},
+        {"resistors": [up, [4700, "D1", "VBUS"]]},
+        {"resistors": [[10, "D1", "5V"]], "states": {"D1": {"state": "high"}},
+         "supply": {"typical": True}},
+        *({"resistors": [up, [4700, "D4", "5V"]], "supply": {"padMaxVolts": none}}
+          for none in (None, 0)),
+    ]
+    for case, got in zip(cases, idles(tmp_path, cases), strict=True):
+        assert got["ok"] is True, (case, got)
+        assert "Left to what is wired" not in (got["note"] or ""), (case, got)
+
+
+def test_a_pad_behind_an_led_that_is_off_is_not_said_to_be_held(tmp_path):
+    """An LED from 5V to a pad nothing else holds carries no current. The solve
+    puts the pad at 4.995 V, but only through the stand-in for an LED that is
+    off, so nothing holds the pad and the note does not say where it sits."""
+    got = run(tmp_path, """
+        const report = analyse({supply: C3, parts: [LED],
+          pads: [...BUS, {name: "5V", state: "unknown"}],
+          wires: [{pad: "5V", part: 0, terminal: "anode"},
+                  {pad: "D1", part: 0, terminal: "cathode"}]});
+        console.log(JSON.stringify({ok: report.ok, level: report.inputs.D1, note: report.note}));
+    """)
+    assert got == {"ok": True, "level": "open", "note": None}, got
+
+
 def test_a_bus_line_nobody_can_place_is_not_refused(tmp_path):
     """No verdict rests on a value nobody published: a line held through a
     part with no model, or through a resistor to a pad this board cannot
diff --git a/webui/boards/atmega328p.py b/webui/boards/atmega328p.py
index 2711d6d1..cdc5b143 100644
--- a/webui/boards/atmega328p.py
+++ b/webui/boards/atmega328p.py
@@ -786,6 +786,7 @@ SUPPLY: dict[str, object] = {
     "input_low_volts": 1.5,
     "pull_up_ohms": 50000.0,
     "pull_up_min_ohms": 20000.0,
+    "pad_max_volts": 5.5,
     "cited": {
         "volts": (
             "Arduino's own tech specs for the UNO R3, `I/O Voltage: 5V` under "
@@ -844,6 +845,11 @@ SUPPLY: dict[str, object] = {
             "have, which a pad has to read low against before the bench calls "
             "it low"
         ),
+        "pad_max_volts": (
+            "5.0 + 0.5: DS40002061B section 30.1, Absolute Maximum Ratings, page "
+            "322: `Voltage on any Pin except RESET with respect to Ground . . . "
+            "-0.5V to VCC+0.5V`. Table 30-1 on the same page gives VIH the same max"
+        ),
     },
 }
 
diff --git a/webui/boards/esp32c3.py b/webui/boards/esp32c3.py
index b712b77a..ee08daf0 100644
--- a/webui/boards/esp32c3.py
+++ b/webui/boards/esp32c3.py
@@ -728,6 +728,7 @@ SUPPLY: dict[str, object] = {
     "input_high_volts": 2.475,
     "input_low_volts": 0.825,
     "pull_up_ohms": 45000.0,
+    "pad_max_volts": 3.6,
     "cited": {
         "volts": (
             "every XIAO ESP32-C3 pad map's `3V3_OUT` pad, from Seeed's own "
@@ -783,6 +784,10 @@ SUPPLY: dict[str, object] = {
             "pull-up resistor, 45 kohm in the Typ column and nothing in Min "
             "or Max. TYPICAL, not a bound"
         ),
+        "pad_max_volts": (
+            "3.3 + 0.3: datasheet v2.4 Table 5-4, p.55, VIH `High-level input "
+            "voltage` max VDD + 0.3"
+        ),
     },
 }
 
diff --git a/webui/boards/esp32c5.py b/webui/boards/esp32c5.py
index e67ad43e..0adc9fa4 100644
--- a/webui/boards/esp32c5.py
+++ b/webui/boards/esp32c5.py
@@ -784,6 +784,7 @@ SUPPLY: dict[str, object] = {
     "input_high_volts": 2.475,
     "input_low_volts": 0.825,
     "pull_up_ohms": 45000.0,
+    "pad_max_volts": 3.6,
     "cited": {
         "volts": (
             "every XIAO ESP32-C5 pad map's `3V3_OUT` pad, from Seeed's own "
@@ -839,6 +840,10 @@ SUPPLY: dict[str, object] = {
             "pull-up resistor, 45 kohm in the Typ column and nothing in Min "
             "or Max. TYPICAL, not a bound"
         ),
+        "pad_max_volts": (
+            "3.3 + 0.3: datasheet v1.5 Table 5-4, p.71, VIH `High-level input "
+            "voltage` max VDD + 0.3"
+        ),
     },
 }
 
diff --git a/webui/boards/esp32c6.py b/webui/boards/esp32c6.py
index c84e9886..5c1d4cf9 100644
--- a/webui/boards/esp32c6.py
+++ b/webui/boards/esp32c6.py
@@ -747,6 +747,7 @@ SUPPLY: dict[str, object] = {
     "input_high_volts": 2.475,
     "input_low_volts": 0.825,
     "pull_up_ohms": 45000.0,
+    "pad_max_volts": 3.6,
     "cited": {
         "volts": (
             "every XIAO ESP32-C6 pad map's `3V3_OUT` pad, from Seeed's own "
@@ -801,6 +802,10 @@ SUPPLY: dict[str, object] = {
             "pull-up resistor, 45 kohm in the Typ column and nothing in Min "
             "or Max. TYPICAL, not a bound"
         ),
+        "pad_max_volts": (
+            "3.3 + 0.3: datasheet v1.5 Table 5-4, p.65, VIH `High-level input "
+            "voltage` max VDD + 0.3"
+        ),
     },
 }
 
diff --git a/webui/boards/samd21.py b/webui/boards/samd21.py
index f1e9c26e..ca95637a 100644
--- a/webui/boards/samd21.py
+++ b/webui/boards/samd21.py
@@ -260,6 +260,7 @@ SUPPLY: dict[str, object] = {
     # models no clusters. Filling this in with a plausible number would be the
     # invention `circuit.js` exists to stop.
     "absolute_amps": None,
+    "pad_max_volts": 3.9,
     "cited": {
         "volts": (
             "the board's own silkscreen: both XIAO SAMD21 pad maps carry a "
@@ -289,6 +290,11 @@ SUPPLY: dict[str, object] = {
             "`Maximum source current is 46mA and maximum sink current is 65mA "
             "per cluster` -- a group of GPIOs, not a pin"
         ),
+        "pad_max_volts": (
+            "3.3 + 0.6: DS40001882L Table 37-2, `Absolute Maximum Ratings`, on "
+            "page 907: VPIN, `Pin voltage with respect to GND and VDD`, max "
+            "VDD + 0.6 V. A stress rating, for the 85 C part chapter 37 covers"
+        ),
     },
 }
 
diff --git a/webui/static/board3d.js b/webui/static/board3d.js
index 08e34f7a..b2fccc0b 100644
--- a/webui/static/board3d.js
+++ b/webui/static/board3d.js
@@ -2118,6 +2118,8 @@ function supplyOf(layout) {
     //: strongest where the datasheet bounds it (OH-471).
     pullUpOhms: spec.pull_up_ohms ?? null,
     pullUpMinOhms: spec.pull_up_min_ohms ?? null,
+    //: The most a pad may be held at (OH-510).
+    padMaxVolts: spec.pad_max_volts ?? null,
     //: Whether the board's description can be told a voltage, and a device on
     //: a bus (OH-444). `webui/api.py`'s `supply_view` always sends both.
     adc: spec.adc !== false,
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 8cca9471..bc9edf9f 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -100,6 +100,17 @@
 // leaves the device unstated: a real bus there answers nobody. The pull-up is
 // the typical one, so near the level this is an estimate, and the note says so.
 //
+// ## A pad held past what the chip may take (OH-510)
+//
+// A pull-up to 5 V on a 3.3 V chip reads "high" and is still past the most its
+// datasheet lets a pad be held at, `supply.padMaxVolts`, so the note says so.
+// It is asked of every input, and of each line of a bus whose two lines each
+// reach one pad, as that line sits let go whatever the chip does with it. It is
+// not asked of any other pad the chip drives. The solve has no protection diode
+// in it, and a real one may hold the pad lower; the SAM D21 rates the current
+// that takes (DS40001882L Table 37-17, page 917), and nothing here checks it. A
+// supply that states no figure gets no sentence.
+//
 // ## A push button is a join or nothing (OH-460)
 //
 // Held down, its two terminals are one net; up, they are two. It stamps no
@@ -466,8 +477,10 @@ function kilohms(ohms) {
  *           voltage or puts no device on a bus, and taken as true where
  *           absent (OH-444); and `pullUpOhms` and `pullUpMinOhms`, the largest
  *           and the smallest a pad's pull-up may be, where it states them
- *           (OH-471); and `idles`, true only from `readDevices`, which wants
- *           `volts` to hold a pad that nothing but its pull-up holds (OH-493)
+ *           (OH-471); and `padMaxVolts`, the most a pad may be held at,
+ *           where it states one (OH-510); and `idles`, true only from
+ *           `readDevices`, which wants `volts` to hold a pad that nothing but
+ *           its pull-up holds (OH-493)
  *   pads    `[{name, net, state, pullUp}]` — the four states `webui/api.py`
  *           defines; `pullUp` is true or false where the board says whether
  *           the pad's pull-up is on, and absent where it does not (OH-471);
@@ -1013,12 +1026,32 @@ export function analyse(bench) {
     const sentence = pinSentence(name, amps, bench.supply);
     if (sentence) notes.push(sentence);
   }
-  const solution = { nodeOf, solved, strongest, grouped, unpulled, isBlind };
+  //: Pad -> volts, for each held past the most the chip may take, at the
+  //: millivolt it is printed to, so the note cannot contradict itself (OH-510).
+  const past = new Map();
+  const sitsAt = (pad, at) => {
+    const shown = at?.toFixed(3);
+    if (supply.padMaxVolts && Number(shown) > supply.padMaxVolts
+        && !past.has(printed(pad))) past.set(printed(pad), shown);
+  };
+  for (const pad of bench.pads) {
+    const at = nodeOf(`pad:${pad.name}`);
+    if (pad.state === "input" && !isBlind(at) && grouped.decided(at)) {
+      sitsAt(pad, solved.volts[at]);
+    }
+  }
+  const solution = { nodeOf, solved, strongest, grouped, unpulled, isBlind, sitsAt };
   notes.push(...readInputs(supply, bench.pads, inputs, volts, solution));
   // Only where the board has a bus to state a device to.
   if (hasBus) {
     notes.push(...readDevices(bench, report, wiring, solution));
   }
+  if (past.size) {
+    const each = [...past].map(([pad, at]) => `${pad} sits at about ${at} V`);
+    notes.push(`Left to what is wired, ${each.join(" and ")}, past the ` +
+               `${supply.padMaxVolts} V the ${supply.chip}'s datasheet gives as ` +
+               `the most a pad may be held at.`);
+  }
   if (assumed) {
     notes.push("One part on this bench publishes no electrical model, so no " +
                "current is reported for any of them: a value stood in for it " +
@@ -1179,7 +1212,7 @@ function readInputs(supply, pads, inputs, volts, solution) {
  * so: many such buses work, and the datasheet does not promise it (OH-493).
  */
 function readDevices(bench, report, wiring, solution) {
-  const { nodeOf, solved, strongest, grouped, unpulled, isBlind } = solution;
+  const { nodeOf, solved, strongest, grouped, unpulled, isBlind, sitsAt } = solution;
   const { supply } = bench;
   const notes = [];
   for (const [index, part] of bench.parts.entries()) {
@@ -1239,6 +1272,14 @@ function readDevices(bench, report, wiring, solution) {
       if (lines.SDA === lines.SCL) {
         return { why: `its SCL is on ${printed(lines.SCL)}, as its SDA is` };
       }
+      // The same bench with this bus let go; a line it cannot place has no entry.
+      const letGo = supply.pullUpOhms ? analyse({
+        ...bench,
+        supply: { ...supply, adc: true, i2c: false, idles: true },
+        pads: bench.pads.map((pad) => (pad === lines.SDA || pad === lines.SCL
+          ? { ...pad, state: "input", pullUp: true } : pad)),
+      }).volts : {};
+      for (const line of Object.values(lines)) sitsAt(line, letGo[line.labels[0]]);
       for (const word of ["blind", "open"]) {
         const names = ["VDD", "GND"].filter((name) => holding(name, unpulled) === word);
         if (!names.length) continue;
@@ -1253,13 +1294,6 @@ function readDevices(bench, report, wiring, solution) {
       // 0.7 * 3.3 is 2.3099999999999996, where a 3k/7k divider solves to 2.31.
       const low = micro(model.inputLowRatio * vdd);
       const high = micro(model.inputHighRatio * vdd);
-      // The same bench with this bus let go; a line it cannot place has no entry.
-      const letGo = supply.pullUpOhms ? analyse({
-        ...bench,
-        supply: { ...supply, adc: true, i2c: false, idles: true },
-        pads: bench.pads.map((pad) => (pad === lines.SDA || pad === lines.SCL
-          ? { ...pad, state: "input", pullUp: true } : pad)),
-      }).volts : {};
       // High to the chip and to the sensor both. A level above the chip's own
       // supply is not asked for: the chip's pull-up alone cannot reach it. A
       // line short only of the sensor's own level is noted instead (OH-493).
```

**Note 2026-12-25:** Blocked. Waits for OH-161 to release webui/static/circuit.js, webui/static/board3d.js, tests/webui/test_circuit.py, tests/webui/test_bench_drive.py and the three ESP32 board modules, and for OH-493 (after OH-481, OH-471 and OH-476) to land. The change is on the local branches `oh-510-over-493` (e184c42c), `oh-510-owner` (a9c6a9de), `oh-510-over-516-over-493` (9ca7d6e5) and `oh-510-over-515-over-493` (cd895577), and in the patch above. Nothing is left to write.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-493 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-161 to stop claiming webui/static/board3d.js, OH-536 to stop claiming tests/webui/test_circuit.py, OH-161 to stop claiming tests/webui/test_bench_drive.py, OH-161 to stop claiming webui/boards/esp32c3.py, OH-161 to stop claiming webui/boards/esp32c5.py, OH-161 to stop claiming webui/boards/esp32c6.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
