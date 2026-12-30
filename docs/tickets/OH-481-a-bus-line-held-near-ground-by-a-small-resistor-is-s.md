---
id: OH-481
title: A bus line held near ground by a small resistor is still reported as a device
status: blocked
priority: P2
owner: worker/oh-481
created: '2026-12-24'
---

Found in OH-476, with that fix applied. `readDevices` in webui/static/circuit.js decides a bus line by its wires alone, so a small resistor from the line to a rail is not looked at. Measured with `analyse` under node: the MCP9808 bench of tests/webui/test_circuit.py with the 220 ohm resistor (231 ohm in its model) from D4 to GND still gives the device, "SDA on D4", with no note. A board with a pull-up of kilohms on that line would have it held near ground, so it never reads high and nothing answers (reasoned, not measured). Needs: a line that its resistors hold below the logic-high level gives no device and a reason naming the line, with the level and the pull-up taken from a cited source, and a line pulled up to 3.3 V is still a device. Done when a test in tests/webui/test_circuit.py gives that bench and fails on the code before. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py. OH-161 claims them now, so touches is empty and this waits for it. OH-471 puts the own pull-ups of the pads on the bench, and OH-476 checks for a rail in the same loop, so take this after both.

**Note 2026-12-24:** Skipped by batch-oh-478, not started, and raised from P3 to P2. It needs webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 (in-progress) claims, so they could not be claimed here and nothing was changed. OH-471 and OH-476, which the text above says to take it after, are both blocked. Take it once OH-161 has given those two files back and OH-471 and OH-476 have landed.

## Milestones

- [x] A test in tests/webui/test_circuit.py puts the 220 ohm resistor from D4 to GND beside the MCP9808 and gets no device and a reason naming SDA, its voltage and the level it has to reach, and it fails on the code before
- [x] The same holds for SCL, and the bench note says it, shown by a test that fails on the code before
- [x] A line pulled up to 3.3 V through a resistor, a bare line, and a line with a resistor to ground too large to hold it below the level are each still a device, shown by tests
- [x] The level and the pull-up are read from values that carry a cited source, and no new number is written into circuit.js
- [x] Every suite and every row of `python tools/checkall.py` passes with the change, or fails only where its base does
- [x] A reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies over the ones it waits for and its tests pass from it

**Note 2026-12-24:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches of OH-471 and OH-476.

## Where it stands, 2026-12-24

**The fix is written, reviewed and tested, and it is not on master.** It is the patch below, and this ticket is `blocked`: OH-161 claims both files. The patch also needs OH-471's pull-ups and stands on OH-476's check, and neither is on master.

### What it does

- For each device, `readDevices` solves the same bench once more with the two bus pads let go and the chip's own pull-up on both, which is how `Wire.begin()` leaves them. A line that then sits below the level it has to reach gives no device. The bench of this ticket now says "its SDA idles at about 0.016 V, held there by what is wired to it against the ESP32-C3's typical 45 kohm pull-up, and a bus line has to reach 2.475 V to read high". The bench note says it too.
- The level is the higher of the chip's own (`input_high_volts`) and the sensor's (its `inputHighRatio` of VDD, above its own ground). Those values and `pull_up_ohms` are read from the board and the part, where each carries its source. `circuit.js` gains no number.
- A line the solver cannot place, for example one on a part with no model, is not refused.

### An existing test was changed

`test_an_i2c_device_stamps_nothing_so_an_input_on_its_pad_reads_the_same` asserted a device and no note for this ticket's own bench, 220 ohm from D4 to GND. It now asserts no device and the reason. What it is there for, that the sensor changes no voltage, input or current, is still compared as before.

### What was run

- **The new tests on the code before:** the three that expect a refusal fail there, and so does the changed one. The two that only expect a device pass there, as they should.
- **tests/webui/test_circuit.py:** 125 pass over OH-471 and OH-476. 131 pass over OH-474 and OH-483 as well.
- **Each clause of the change taken out in turn:** a test fails for every one.
- **Every suite, over OH-471 and OH-476:** 18 tests fail, and the same 18 fail without this change: 14 in tests/avr/test_pin_interrupts.py, 1 in tests/avr/test_spi.py, 2 in tests/webui/test_bench_board_change.py and 1 in tests/webui/test_bench_drive.py. They belong to that stack, not to master.
- **`tools/checkall.py`:** every other row passes, and three skip for want of a PICSimLab source checkout. The whole command was run on an earlier form of the change; on the final form the suites were run again, and eight of the checkers by themselves.
- **An opus review** approved the final form of both branches. It ran 20,000 random benches through the code before and after: a device was lost only for this reason, and in the benches it worked out by hand no working bus was refused. It also gave the shorter form that is used here.
- Not run: the page in a browser, and `ruff`, which is not installed here.

### What it does not do

- A sensor on 5 V asks 3.5 V of a bus the chip pulls to 3.3 V. That level is not held against the line, so the sensor is still a device, as before. That is OH-493. A sensor with too low a supply, such as 0 V, is also still a device, as before; that is OH-492.
- The pull-up is the typical one, the only figure published for these boards, so close to the level the answer is an estimate. The reason says "typical".
- With both lines held, only SDA is named.

### To land it

1. Wait for OH-161 to give the two files back, and for OH-471 (which waits for OH-444, OH-459 and OH-460) and OH-476 to land. Then `tickets.py set OH-481 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
2. Take the patch out of this file and `git apply --3way` it, or cherry-pick a local branch: `oh-481-owner`, or `oh-481-over-483` where OH-474 and OH-483 have landed too. Over OH-483 the patch conflicts in one place, the line of `readDevices` that takes `isBlind` where this has `blindGroups`: keep `isBlind`, and keep `const { supply } = bench;` under it. The branch has that done.
3. Run tests/webui/test_circuit.py, then the suites and `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 00973ed9..91d545ab 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -2541,6 +2541,114 @@ def test_a_bus_line_pulled_up_to_a_rail_through_a_resistor_is_still_a_device(tmp
     assert got == MCP_STATED, got
 
 
+def idles(tmp_path, cases: list) -> list:
+    """The MCP9808 on `BUS` beside each case's own parts and wires, with the
+    case's `supply` and `model` over the usual ones, its `states` over the
+    pads' and its `on` over the pads the part's terminals are wired to. A
+    resistor is `[ohms, one pad, the other]`."""
+    return run(tmp_path, """
+        const cases = %s;
+        console.log(JSON.stringify(cases.map((given) => {
+          const pads = [...BUS, {name: "5V", state: "unknown"}, {name: "VBUS", state: "unknown"}]
+            .map((pad) => ({...pad, ...(given.states?.[pad.name] ?? {})}));
+          const sensor = {...MCP9808, model: {...MCP9808.model, ...given.model}};
+          const parts = [sensor, ...given.resistors.map(([ohms]) => ({label: "R",
+            terminals: ["a", "b"], model: ohms === null ? null : {kind: "resistor", ohms}}))];
+          const wires = [...MCP_WIRES.map((wire) => (
+              {...wire, pad: given.on?.[wire.terminal] ?? wire.pad})),
+            ...given.resistors.flatMap(([, a, b], at) => [
+              {pad: a, part: at + 1, terminal: "a"}, {pad: b, part: at + 1, terminal: "b"}])];
+          const report = analyse({supply: {...C3, ...given.supply}, pads, parts, wires});
+          const {device, reason} = report.parts[0];
+          return {ok: report.ok, device, reason, note: report.note};
+        })));
+    """ % json.dumps(cases))
+
+
+def test_a_bus_line_a_resistor_holds_near_ground_is_no_device(tmp_path):
+    """**A line that cannot read high carries no bus** (OH-481). A bus line is
+    let go to be high, and what lifts it is the chip's own pull-up, 45 kohm
+    typical: 220 ohm to ground beside it leaves the line at 0.016 V. For each
+    line, whatever its pad is doing at the time, the part is stated no
+    device; the reason and the bench note name the line, its voltage and the
+    level it has to reach."""
+    held = C3["volts"] * 220 / (220 + C3["pullUpOhms"])
+    cases = [(line, {"resistors": [[220, pad, "GND"]], "states": {pad: state}})
+             for line, pad in (("SDA", "D4"), ("SCL", "D5"))
+             for state in ({"state": "unknown"}, {"state": "input"},
+                           {"state": "input", "pullUp": True}, {"state": "high"},
+                           {"state": "low"})]
+    for (line, case), got in zip(cases, idles(tmp_path, [c for _, c in cases]), strict=True):
+        assert got["ok"] is True and got["device"] is None, (case, got)
+        assert f"its {line} idles at about {held:.3f} V" in got["reason"], (case, got)
+        assert "typical 45 kohm" in got["reason"], (case, got)
+        assert "2.475 V" in got["reason"], (case, got)
+        assert got["reason"] in got["note"], (case, got)
+
+
+def test_a_bus_line_has_to_reach_the_level_both_ends_read_as_high(tmp_path):
+    """The level is the higher of the chip's 2.475 V and the sensor's VIH,
+    0.7 VDD: 110 kohm to ground leaves 2.34 V, past the sensor's 2.31 V and
+    short of the chip's. A sensor asking 0.8 VDD, 2.64 V, refuses the 2.54 V
+    that 150 kohm leaves, which the chip would read. So does one asking 0.75
+    VDD whose own ground a divider lifts to 0.33 V, so that high is 2.56 V. A
+    resistor to ground too large to matter, and one a real pull-up or another
+    pad's own outweighs, are each a device."""
+    refused = [
+        ({"resistors": [[110_000, "D4", "GND"]]}, "2.342 V", "2.475 V"),
+        ({"resistors": [[150_000, "D4", "GND"]], "model": {"inputHighRatio": 0.8}},
+         "2.538 V", "2.64 V"),
+        ({"resistors": [[9000, "D1", "3V3_OUT"], [1000, "D1", "GND"], [150_000, "D4", "GND"]],
+          "on": {"GND": "D1"}, "model": {"inputHighRatio": 0.75}}, "2.538 V", "2.5575 V"),
+        ({"resistors": [[4700, "D4", "3V3_OUT"], [220, "D4", "GND"]]}, "0.162 V", "2.475 V"),
+    ]
+    stated = [
+        {"resistors": []},
+        {"resistors": [[150_000, "D4", "GND"]]},
+        {"resistors": [[200_000, "D5", "GND"]], "model": {"inputHighRatio": 0.8}},
+        {"resistors": [[4700, "D4", "3V3_OUT"], [100_000, "D4", "GND"]]},
+        {"resistors": [[110_000, "D4", "GND"], [10_000, "D4", "D1"]],
+         "states": {"D1": {"state": "input", "pullUp": True}}},
+    ]
+    got = idles(tmp_path, [case for case, *_ in refused] + stated)
+    for (case, at, level), answer in zip(refused, got, strict=False):
+        assert answer["device"] is None, (case, answer)
+        assert at in answer["reason"] and level in answer["reason"], (case, answer)
+    for case, answer in zip(stated, got[len(refused):], strict=True):
+        assert answer["device"] == MCP_STATED, (case, answer)
+
+
+def test_a_bus_line_exactly_at_the_level_is_a_device(tmp_path):
+    """Both bounds are inclusive. 45 kohm against 135 kohm is 0.75 of 3.3 V,
+    which is the chip's 2.475 V exactly."""
+    (got,) = idles(tmp_path, [{"resistors": [[135_000, "D4", "GND"]]}])
+    assert got["device"] == MCP_STATED, got
+
+
+def test_a_level_the_pull_up_cannot_reach_alone_is_not_held_against_the_line(tmp_path):
+    """A sensor on 5 V asks 3.5 V of a bus the chip pulls to 3.3 V. That is no
+    resistor's doing, so a bare line there stays the device it was; one that
+    a resistor holds down is still refused, at the chip's own level."""
+    bare, held = idles(tmp_path, [
+        {"on": {"VDD": "5V"}, "resistors": []},
+        {"on": {"VDD": "5V"}, "resistors": [[220, "D4", "GND"]]}])
+    assert bare["device"] == {**MCP_STATED, "vdd": 5}, bare
+    assert held["device"] is None and "2.475 V" in held["reason"], held
+
+
+def test_a_bus_line_nobody_can_place_is_not_refused(tmp_path):
+    """No verdict rests on a value nobody published: a line held through a
+    part with no model, or through a resistor to a pad this board cannot
+    answer for, is a device as it was, and so is any line of a chip whose
+    pull-up is not stated."""
+    for case, got in zip(cases := [
+            {"resistors": [[None, "D4", "GND"]]},
+            {"resistors": [[220, "D4", "VBUS"], [220, "D4", "GND"]]},
+            {"resistors": [[220, "D4", "GND"]], "supply": {"pullUpOhms": None}},
+    ], idles(tmp_path, cases), strict=True):
+        assert got["device"] == MCP_STATED, (case, got)
+
+
 def test_a_supply_nothing_holds_leaves_the_part_with_no_device_and_names_the_pin(tmp_path):
     """VDD with no wire, or GND with none, is a supply the solve did not
     decide: the part states no VDD and the reason names the pin."""
@@ -2564,7 +2672,8 @@ def test_an_i2c_device_stamps_nothing_so_an_input_on_its_pad_reads_the_same(tmp_
     input reads the same, with the same volts and the same current through
     the resistor, and the resistor's own report is the one it had. A part
     with no model would have stood in as 1 kohm between SDA and SCL and
-    blinded D4 and D5 both."""
+    blinded D4 and D5 both. The part itself is no device, because that
+    resistor leaves its SDA no way to read high (OH-481)."""
     got = run(tmp_path, """
         const resistor = [{pad: "D4", part: 0, terminal: "lead A"},
                           {pad: "GND", part: 0, terminal: "lead B"}];
@@ -2581,8 +2690,9 @@ def test_an_i2c_device_stamps_nothing_so_an_input_on_its_pad_reads_the_same(tmp_
     assert beside["volts"] == alone["volts"], beside["volts"]
     assert beside["parts"][0] == alone["parts"][0], beside["parts"][0]
     assert beside["parts"][0]["device"] is None
-    assert beside["parts"][1]["device"] == MCP_STATED, beside["parts"][1]
-    assert beside["note"] is None, beside["note"]
+    assert alone["note"] is None, alone["note"]
+    assert beside["parts"][1]["device"] is None, beside["parts"][1]
+    assert beside["parts"][1]["reason"].startswith("its SDA idles at"), beside["parts"][1]
 
 
 def test_a_bench_that_does_not_solve_states_no_device(tmp_path):
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 8f995e76..1defb975 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -90,6 +90,16 @@
 // both and a pad is "low" only where both say so. `volts` carries the first,
 // the lowest the pad can sit at. Pull-downs are not modelled.
 //
+// ## A bus line has to be able to read high (OH-481)
+//
+// An I2C line is only ever pulled low or let go, so what it reads when let go
+// is what else is on it. `Wire.begin()` turns the chip's own pull-up on at
+// both pads (arduino-esp32's `esp32-hal-i2c-ng.c`, `enable_internal_pullup`),
+// so for each device the bench is solved again with its two pads let go and
+// `supply.pullUpOhms` on each, and a line that something holds short of high
+// leaves the device unstated: a real bus there answers nobody. The pull-up is
+// the typical one, so near the level this is an estimate, and the note says so.
+//
 // ## A push button is a join or nothing (OH-460)
 //
 // Held down, its two terminals are one net; up, they are two. It stamps no
@@ -1140,10 +1150,13 @@ function readInputs(supply, pads, inputs, volts, solution) {
  * does a node a stood-in value decides, as for any input (`readInputs`). A
  * pad's pull-up may hold an address pin and is not a supply (OH-471).
  * `celsius` is not here: the bench's part carries it, `board3d.js` adds it.
- * A line whose net a rail is on cannot move, so it leaves no device (OH-476).
+ * A line whose net a rail is on cannot move, so it leaves no device (OH-476),
+ * and nor does one that something holds short of high when it is let go: the
+ * file header says how that is asked (OH-481).
  */
 function readDevices(bench, report, wiring, solution) {
   const { nodeOf, solved, strongest, grouped, unpulled, blindGroups } = solution;
+  const { supply } = bench;
   const notes = [];
   for (const [index, part] of bench.parts.entries()) {
     const model = part.model;
@@ -1216,6 +1229,25 @@ function readDevices(bench, report, wiring, solution) {
       // 0.7 * 3.3 is 2.3099999999999996, where a 3k/7k divider solves to 2.31.
       const low = micro(model.inputLowRatio * vdd);
       const high = micro(model.inputHighRatio * vdd);
+      // The same bench with this bus let go; a line it cannot place has no entry.
+      const letGo = supply.pullUpOhms ? analyse({
+        ...bench,
+        supply: { ...supply, adc: true, i2c: false },
+        pads: bench.pads.map((pad) => (pad === lines.SDA || pad === lines.SCL
+          ? { ...pad, state: "input", pullUp: true } : pad)),
+      }).volts : {};
+      // High to the chip and to the sensor both. A level above the chip's own
+      // supply is not asked for: the chip's pull-up alone cannot reach it.
+      const needs = Math.max(...[supply.inputHighVolts, micro(ground + high)]
+        .filter((level) => level <= supply.volts));
+      for (const line of ["SDA", "SCL"]) {
+        const sits = letGo[lines[line].labels[0]];
+        if (sits === undefined || sits >= needs) continue;
+        return { why: `its ${line} idles at about ${sits.toFixed(3)} V, held ` +
+                      `there by what is wired to it against the ${supply.chip}'s typical ` +
+                      `${kilohms(supply.pullUpOhms)} pull-up, and a bus line has to ` +
+                      `reach ${needs} V to read high` };
+      }
       const address = {};
       for (const pin of ["A0", "A1", "A2"]) {
         const holds = holding(pin, grouped);
```

**Note 2026-12-24:** Waits for OH-161 to give back its files, and for OH-471 and OH-476 to land. The branches are `oh-481-owner` at 05fc1728 and `oh-481-over-483` at 0140757a, local to this machine. Files: webui/static/circuit.js and tests/webui/test_circuit.py.

**Note 2026-12-31:** Still waiting, per MOI's blocked sweep: it waits on OH-471 to be done, OH-476 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-24. The sweep rechecks it on 2027-01-07; if that is not what blocks it, add a note saying what does.
