---
id: OH-493
title: A 5 V sensor on a 3.3 V board's bus is a device though its lines cannot reach
  its high level
status: blocked
priority: P2
owner: worker/oh-493
created: '2026-12-24'
---

Found while fixing OH-481, and older than that change; that ticket states it as a limit.

An MCP9808 reads a bus line as high from 0.7 VDD (DS25095A p.4, cited in `tools/import_3d_model.py`). On a 5 V supply that is 3.5 V. The XIAO ESP32-C3's bus is open-drain and pulled up to 3.3 V, so the line never reaches it, and the datasheet does not promise that the sensor hears the board. The bench (`readDevices` in `webui/static/circuit.js`) still states the sensor as a device at 5 V, with no note.

Reproduced on 2026-12-24 on OH-481's branch `oh-481-owner` (05fc1728): VDD on 5V with bare lines, and again with 4.7k from D4 to 5V and 4.7k from D4 to GND.

OH-481's check compares a line only with the levels at or below the board's supply (`.filter((level) => level <= supply.volts)`), which keeps a sensor on 5 V from being refused by that change. So this is a choice to make: refuse the sensor, or keep it as a device with a note that names both voltages. Many people wire a 5 V sensor this way and it often works, so a note may be the more honest answer. The line can also be pulled up to 5 V, which the ESP32-C3's pads do not allow; the ticket should say what the bench does then.

It will need `webui/static/circuit.js` and `tests/webui/test_circuit.py`. OH-161 claims both today, and OH-471, OH-476 and OH-481 have waiting patches on them, so this ticket names no touches. Take it after those land.

**Note 2026-12-25:** Skipped by the OH-490 batch, no code changed. The fix is in readDevices (webui/static/circuit.js) with tests in tests/webui/test_circuit.py, both claimed by OH-161, in progress, so no unclaimed file can carry it. It also has a choice to make first, refuse the sensor or keep it with a note that names both voltages; the ticket's own lean is the note. Take after OH-161 gives the files back and the waiting patches of OH-471, OH-476 and OH-481 land.

**Note 2026-12-25:** Taken. OH-161 still claims webui/static/circuit.js and tests/webui/test_circuit.py, and OH-487 claims webui/static/board3d-panel.js, which shows a device's reason, so no unclaimed file can carry this and nothing is claimed here. The change is built and tested in a copy outside the repository, over OH-481's waiting patch, whose solve with the bus let go gives the voltage each line idles at. The choice made is the one this ticket leans to: the sensor stays a device, with a note.

## Milestones

- [x] A test puts the MCP9808's VDD on 5V with bare lines on a 3.3 V board and gets the device, with a reason and a bench note that name 3.5 V and the 3.3 V the lines idle at, and it fails on the code before
- [x] The same holds for one line that a divider holds under 3.5 V, and only that line is named, shown by a test that fails on the code before
- [x] A sensor on 3.3 V, a 5 V sensor whose lines are pulled up to 5 V past 3.5 V, and a line the solver cannot place each get no such note, shown by tests
- [x] What the bench does with a line pulled up to 5 V on pads that do not allow it is written here from a run, and what is left of it has its own ticket
- [x] tests/webui/test_circuit.py passes with the change, and every other suite and checker fails only where its base does
- [x] A reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies over the ones it waits for and its tests pass from it

## Where it stands, 2026-12-25

**The fix is written, reviewed and tested, and it is not on master.** It is the patch below, and this ticket is `blocked`: OH-161 claims both files, and the patch stands on OH-481's, which is not on master either.

### What it does

- The MCP9808 on 5 V with bare lines is still a device. Its reason now ends "from its 5 V supply it is guaranteed to read a line as high only from 3.5 V, and its SDA idles at about 3.300 V and its SCL idles at about 3.300 V, so it may not hear the ESP32-C3". The bench note says the same after the part's name.
- **A note and not a refusal.** The datasheet does not promise that the sensor hears a 3.3 V line, and it does not say that it won't. Many such buses work, so refusing the part would claim something nobody published.
- Only a line that idles short of the level is named, and the level is counted from the sensor's own ground. The voltage each line idles at comes from OH-481's solve with the bus let go. `circuit.js` gains no number.
- There is no note where no published figure says one is due: a line on a part with no model, or a chip whose pull-up is not stated.

### A line pulled up to 5 V

Run on 2026-12-24 over OH-481, with 4.7k from D4 and from D5 to 5V beside the sensor: it is a device on 5 V and on 3.3 V, with no note. On 5 V that is right for the sensor, whose lines are past 3.5 V. For the ESP32-C3 it is not: its pads take at most VDD + 0.3 V, and the bench says nothing about that for any pad, on a bus or not. That is OH-510.

### What was run

- **The new tests on the code before:** two of the three fail there. The third holds that no note appears where none is due, and passes there, as it should.
- **tests/webui/test_circuit.py:** 128 pass over OH-481 (`oh-481-owner`), 134 where OH-474 and OH-483 are under it (`oh-481-over-483`), and 137 over OH-491 as well (`oh-491-over-481`).
- **Nine clauses of the change broken in turn:** a test fails for every one.
- **Every suite and the checkers, on the first two of those stacks:** the same failures with and without the change. On `oh-481-owner` they are the 18 that OH-481 lists. Three checkers skip for want of a PICSimLab source checkout. One comment was reworded after that run, and only test_circuit.py was run again.
- **`ruff` on test_circuit.py:** the 3 findings it had before.
- **An opus review** approved both branches. It compared the lines and voltages named with a solve of its own on about 34,000 devices, and gave the single loop used here.
- Not run: the page in a browser, and the change on plain master, which has no solve with the bus let go.

### What it does not do

- The review found one way the change can take a device away. The let-go solve now reads a held pad's voltage where it took the chip's supply before, so a line within about 0.15 mV of the needed level can fall to the other side of it. With real parts it happened only for a sensor on a 0 V supply, OH-492's case, in 2 of 125,000 random benches.
- Where the sensor's ground is lifted, the level in the sentence is measured from the board's ground, and the sentence does not say so.

### To land it

1. Wait for OH-161 to give the two files back and for OH-481 to land, which itself waits for OH-471 and OH-476. Then `tickets.py set OH-493 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
2. Take the patch out of this file and `git apply --3way` it, or cherry-pick the local branch `oh-493-over-481`. It is cut for a tree where OH-483 has landed. Without OH-483 it conflicts in one place, in `readInputs`: keep that tree's lines and change only `const own = pulled(pad, supply);` to `const own = pulled(pad, supply) && supply.idles !== true;`. The branch `oh-493-owner` has that done.
3. Run tests/webui/test_circuit.py, then the suites and `python tools/checkall.py`.

It applies before or after OH-491.

## The patch

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index ca9cc11a..9a07a0fe 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -2773,6 +2773,61 @@ def test_a_level_the_pull_up_cannot_reach_alone_is_not_held_against_the_line(tmp
     assert held["device"] is None and "2.475 V" in held["reason"], held
 
 
+def test_a_sensor_on_5_v_whose_lines_idle_short_of_its_level_says_so(tmp_path):
+    """**A 5 V sensor on a 3.3 V bus keeps its device and says what is not
+    promised** (OH-493). It is guaranteed to read a line as high from 0.7 of
+    its own 5 V. Bare lines idle at the board's 3.3 V, and a divider from 5V
+    leaves its line at 2.54 V: high to the chip, not surely to the sensor.
+    Only the lines short of 3.5 V are named, in the reason and in the note."""
+    five = {"VDD": "5V"}
+    divider = [[4700, "D4", "5V"], [4700, "D4", "GND"]]
+    up = [[4700, "D5", "5V"]]
+    says = "from its 5 V supply it is guaranteed to read a line as high only from 3.5 V, and its "
+    cases = [
+        ([], "SDA idles at about 3.300 V and its SCL idles at about 3.300 V"),
+        (divider, "SDA idles at about 2.540 V and its SCL idles at about 3.300 V"),
+        (divider + up, "SDA idles at about 2.540 V"),
+        ([[4700, "D4", "5V"]], "SCL idles at about 3.300 V"),
+    ]
+    got = idles(tmp_path, [{"on": five, "resistors": given} for given, _ in cases])
+    for (given, idle), answer in zip(cases, got, strict=True):
+        tail = f"{says}{idle}, so it may not hear the ESP32-C3"
+        assert answer["device"] == {**MCP_STATED, "vdd": 5}, (given, answer)
+        assert answer["reason"].endswith(f"5 V supply; {tail}"), (given, answer)
+        assert f"MCP9808: {tail}." in answer["note"], (given, answer)
+
+
+def test_the_level_a_sensor_asks_is_counted_from_its_own_ground(tmp_path):
+    """A divider lifts the sensor's ground to 0.5 V, which leaves it a 4.5 V
+    supply. High is then 0.7 of that above 0.5 V, 3.65 V at the board's own
+    ground: past the 3.3 V the lines idle at, though 3.15 V is not."""
+    (got,) = idles(tmp_path, [{"on": {"VDD": "5V", "GND": "D1"},
+                               "resistors": [[9000, "D1", "5V"], [1000, "D1", "GND"]]}])
+    assert got["device"] == {**MCP_STATED, "vdd": 4.5}, got
+    assert "from its 4.5 V supply" in got["reason"], got
+    assert "as high only from 3.65 V, and" in got["reason"], got
+
+
+def test_a_sensor_sure_to_hear_its_lines_gets_no_word_about_it(tmp_path):
+    """None of these is short of the sensor's level by a figure anybody
+    published: 3.3 V on both sides, 5 V with both lines pulled up to 5 V, a
+    bound met exactly, a line on a part with no model, and a chip whose
+    pull-up is not stated."""
+    five = {"on": {"VDD": "5V"}}
+    ups = [[4700, "D4", "5V"], [4700, "D5", "5V"]]
+    cases = [
+        ({"resistors": []}, 3.3),
+        ({**five, "resistors": ups}, 5),
+        ({**five, "resistors": [], "model": {"inputHighRatio": 0.66}}, 5),
+        ({**five, "resistors": [[None, "D4", "GND"], ups[1]]}, 5),
+        ({**five, "resistors": [], "supply": {"pullUpOhms": None}}, 5),
+    ]
+    for (case, vdd), got in zip(cases, idles(tmp_path, [c for c, _ in cases]), strict=True):
+        assert got["device"] == {**MCP_STATED, "vdd": vdd}, (case, got)
+        assert got["reason"].endswith(f"{vdd} V supply"), (case, got)
+        assert "guaranteed to read a line" not in (got["note"] or ""), (case, got)
+
+
 def test_a_bus_line_nobody_can_place_is_not_refused(tmp_path):
     """No verdict rests on a value nobody published: a line held through a
     part with no model, or through a resistor to a pad this board cannot
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 89c8ec84..8cca9471 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -466,7 +466,8 @@ function kilohms(ohms) {
  *           voltage or puts no device on a bus, and taken as true where
  *           absent (OH-444); and `pullUpOhms` and `pullUpMinOhms`, the largest
  *           and the smallest a pad's pull-up may be, where it states them
- *           (OH-471)
+ *           (OH-471); and `idles`, true only from `readDevices`, which wants
+ *           `volts` to hold a pad that nothing but its pull-up holds (OH-493)
  *   pads    `[{name, net, state, pullUp}]` — the four states `webui/api.py`
  *           defines; `pullUp` is true or false where the board says whether
  *           the pad's pull-up is on, and absent where it does not (OH-471);
@@ -1108,7 +1109,7 @@ function readInputs(supply, pads, inputs, volts, solution) {
     const said = printed(pad);
     const at = nodeOf(`pad:${name}`);
     if (isBlind(at)) { blind.push(said); continue; }
-    const own = pulled(pad, supply);
+    const own = pulled(pad, supply) && supply.idles !== true;
     if (!(own ? unpulled : grouped).decided(at)) continue;
     const solvedVolts = solved.volts[at];
     const topVolts = Math.max(solvedVolts, strongest.volts[at]);
@@ -1173,7 +1174,9 @@ function readInputs(supply, pads, inputs, volts, solution) {
  * `celsius` is not here: the bench's part carries it, `board3d.js` adds it.
  * A line whose net a rail is on cannot move, so it leaves no device (OH-476),
  * and nor does one that something holds short of high when it is let go: the
- * file header says how that is asked (OH-481).
+ * file header says how that is asked (OH-481). One short only of the sensor's
+ * own level, as on 5 V beside a 3.3 V board, keeps its device and a note says
+ * so: many such buses work, and the datasheet does not promise it (OH-493).
  */
 function readDevices(bench, report, wiring, solution) {
   const { nodeOf, solved, strongest, grouped, unpulled, isBlind } = solution;
@@ -1204,7 +1207,8 @@ function readDevices(bench, report, wiring, solution) {
         RAILS[pad.name] === undefined && wiring.find(`pad:${pad.name}`) === root);
     };
     // Either `{why}`, the sentence that leaves the part with no device, or
-    // `{device}` and `on`, the pads its lines reach.
+    // `{device}`, `on`, the pads its lines reach, and `deaf`, what keeps the
+    // part from being sure to hear them, or null.
     const state = () => {
       const { device: named, inputHighRatio: top, inputLowRatio: bottom } = model;
       if (!(typeof named === "string" && named !== ""
@@ -1252,22 +1256,31 @@ function readDevices(bench, report, wiring, solution) {
       // The same bench with this bus let go; a line it cannot place has no entry.
       const letGo = supply.pullUpOhms ? analyse({
         ...bench,
-        supply: { ...supply, adc: true, i2c: false },
+        supply: { ...supply, adc: true, i2c: false, idles: true },
         pads: bench.pads.map((pad) => (pad === lines.SDA || pad === lines.SCL
           ? { ...pad, state: "input", pullUp: true } : pad)),
       }).volts : {};
       // High to the chip and to the sensor both. A level above the chip's own
-      // supply is not asked for: the chip's pull-up alone cannot reach it.
-      const needs = Math.max(...[supply.inputHighVolts, micro(ground + high)]
+      // supply is not asked for: the chip's pull-up alone cannot reach it. A
+      // line short only of the sensor's own level is noted instead (OH-493).
+      const asks = micro(ground + high);
+      const needs = Math.max(...[supply.inputHighVolts, asks]
         .filter((level) => level <= supply.volts));
+      const short = [];
       for (const line of ["SDA", "SCL"]) {
         const sits = letGo[lines[line].labels[0]];
-        if (sits === undefined || sits >= needs) continue;
-        return { why: `its ${line} idles at about ${sits.toFixed(3)} V, held ` +
-                      `there by what is wired to it against the ${supply.chip}'s typical ` +
-                      `${kilohms(supply.pullUpOhms)} pull-up, and a bus line has to ` +
-                      `reach ${needs} V to read high` };
+        const idles = `its ${line} idles at about ${sits?.toFixed(3)} V`;
+        if (sits < needs) {
+          return { why: `${idles}, held ` +
+                        `there by what is wired to it against the ${supply.chip}'s typical ` +
+                        `${kilohms(supply.pullUpOhms)} pull-up, and a bus line has to ` +
+                        `reach ${needs} V to read high` };
+        }
+        if (sits < asks) short.push(idles);
       }
+      const deaf = short.length ? `from its ${vdd} V supply it is guaranteed to read a ` +
+        `line as high only from ${asks} V, and ${short.join(" and ")}, so it may not ` +
+        `hear the ${supply.chip}` : null;
       const address = {};
       for (const pin of ["A0", "A1", "A2"]) {
         const holds = holding(pin, grouped);
@@ -1287,13 +1300,14 @@ function readDevices(bench, report, wiring, solution) {
       }
       return { device: { part: model.device, sda: lines.SDA.name, scl: lines.SCL.name,
                          vdd, address_pins: address },
-               on: `SDA on ${printed(lines.SDA)}, SCL on ${printed(lines.SCL)}` };
+               deaf, on: `SDA on ${printed(lines.SDA)}, SCL on ${printed(lines.SCL)}` };
     };
-    const { why, device, on } = state();
+    const { why, device, on, deaf } = state();
     if (device) {
       entry.device = device;
       entry.reason = `${device.part} on the board's bus: ${on}, ` +
-                     `${device.vdd} V supply`;
+                     `${device.vdd} V supply` + (deaf ? `; ${deaf}` : "");
+      if (deaf) notes.push(`${part.label}: ${deaf}.`);
     } else {
       entry.reason = why;
       notes.push(`${part.label}: ${why}; the board is told of no device.`);
```

**Note 2026-12-25:** Blocked. Waits for OH-161 to release webui/static/circuit.js and tests/webui/test_circuit.py, and for OH-481 (after OH-471 and OH-476) to land. The change is on the local branches `oh-493-over-481` (e11352e2) and `oh-493-owner` (4629b395), and in the patch above. Nothing is left to write.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-471 to be done, OH-476 to be done, OH-481 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
