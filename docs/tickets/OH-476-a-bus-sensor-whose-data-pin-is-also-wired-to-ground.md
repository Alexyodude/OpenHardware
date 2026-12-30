---
id: OH-476
title: A bus sensor whose data pin is also wired to ground is still reported as a
  device
status: blocked
priority: P2
owner: worker/oh-476
created: '2026-12-24'
---

Found in OH-460. `readDevices` in webui/static/circuit.js finds the pads a sensor's SDA and SCL reach with `padsOn`, which skips the rails. So an MCP9808 whose SDA is on D4 and is also wired to GND is reported to the board as a working device, with no note, and the sketch reads a temperature. On the board that line is held low and nothing answers. Needs: a bus line on a net with a rail gives no device, and the part says why. Done when a test in tests/webui/test_circuit.py gives that bench and gets no device and a reason naming the rail, and it fails on the code before. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py. OH-161 claims them now, so touches is empty and this waits for it.

**Note 2026-12-24:** Skipped by batch-oh-472 and set open at P2. It needs webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 (in progress) still claims on origin/master. Nothing was changed. Take it once OH-161 gives those files up.

## Milestones

- [x] A test in tests/webui/test_circuit.py wires an MCP9808's SDA to D4 and to GND and gets no device and a reason naming GND, and it fails on the code before
- [x] The same holds for SCL, and for a line wired to a supply rail, each shown by a test that fails on the code before
- [x] A sensor whose lines reach only their two pads is still stated: every test that was in tests/webui/test_circuit.py passes unchanged
- [x] The patch in this ticket applies to origin/master with `git apply --3way`, and tests/webui and `tools/checkall.py` there fail nothing that origin/master does not
- [x] An opus reviewer has read the patch against this ticket and approved it

## Where it stands, 2026-12-24

**The fix is written, reviewed and tested, and it is not on master.** It is the patch below, and this ticket is `blocked`: OH-161 claims both files. Every other module on the way from the bench to the board is claimed too, so there was no free place for it.

### What it does

- `readDevices` looks for a rail on the net of SDA and of SCL before it looks for the line's pad. Where it finds one, the part gets no device and says, for example, "its SDA is wired to GND, which holds it at one level, and a bus line has to move". The bench note says the same.
- It asks by net, so a rail reached by way of another part's leg counts. A pull-up through a resistor is a different net and is still a device.
- With both lines on rails only SDA is named, as the function's other checks name one line at a time.
- `padsOn` keeps its own filter for rails, which this makes unnecessary, because OH-459's patch rewrites those lines.

### What was run

- **The five cases, on the code before:** SDA on GND, SDA on 3V3_OUT, SCL on GND, SCL on 3V3_OUT, and SDA on GND through a resistor's leg. All five gave a device there, and none does now. The test stops at the first that fails, so they were read one by one in a copy.
- **tests/webui/test_circuit.py:** 97 pass, 95 of them the tests that were there, unchanged.
- **Every suite, and all of `tools/checkall.py`,** on master at ef455019 with the patch and the cores built: nothing fails. Three `checkall.py` rows skip for want of a PICSimLab source checkout.
- **Over the waiting patches:** the commit cherry-picks onto `oh-471-owner`, which holds the patches of OH-444, OH-459, OH-460 and OH-471, with no conflict, and test_circuit.py passes there, 120 tests.
- **An opus review approved it.** It also ran 40,000 random benches through the old code and the new: a device was lost only where a line was wired to a rail.
- On master at 8516690d the patch taken out of this file still applies, and test_circuit.py passes. Only that file was run there.
- Not run: the page in a browser.
- Found on the way and filed as OH-481: a small resistor from a bus line to ground is still a device.

### To land it

1. Check that OH-161 no longer claims the two files, then `tickets.py set OH-476 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
2. Take the patch out of this file and `git apply --3way` it, or cherry-pick the local branch `oh-476-owner`. It does not depend on any other waiting patch and can go before or after them.
3. Run tests/webui/test_circuit.py, then the suites and `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 2788eeef..689d54d9 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -2318,6 +2318,49 @@ def test_a_bus_line_on_no_pad_or_on_two_pads_is_not_stated(tmp_path):
         assert answer["word"] in answer["reason"], (name, answer)
 
 
+def test_a_bus_line_wired_to_a_rail_as_well_as_its_pad_is_no_device(tmp_path):
+    """**A line on a rail never moves, so nothing on it can answer** (OH-476).
+    SDA or SCL on its own pad and also on ground or the 3.3 V rail, by a wire
+    to the part, or by way of another part's leg, leaves the MCP9808 with no
+    device, and the reason and the bench note name the line and the rail."""
+    got = run(tmp_path, """
+        const cases = [];
+        for (const line of ["SDA", "SCL"]) {
+          for (const rail of ["GND", "3V3_OUT"]) {
+            cases.push([line, rail, [{pad: rail, part: 0, terminal: line}]]);
+          }
+        }
+        cases.push(["SDA", "GND", [{pad: "GND", part: 1, terminal: "lead A"},
+          {from: {part: 1, terminal: "lead A"}, part: 0, terminal: "SDA"}]]);
+        console.log(JSON.stringify(cases.map(([line, rail, extra]) => {
+          const report = analyse({supply: C3, pads: BUS, parts: [MCP9808, RESISTOR],
+                                  wires: [...MCP_WIRES, ...extra]});
+          return {line, rail, ok: report.ok, device: report.parts[0].device,
+                  reason: report.parts[0].reason, note: report.note};
+        })));
+    """)
+    assert len(got) == 5, got
+    for case in got:
+        assert case["ok"] is True and case["device"] is None, case
+        assert f"its {case['line']} is wired to {case['rail']}" in case["reason"], case
+        assert case["reason"] in case["note"], case
+
+
+def test_a_bus_line_pulled_up_to_a_rail_through_a_resistor_is_still_a_device(tmp_path):
+    """A pull-up is how an I2C bus is meant to be wired: a resistor from each
+    line to 3.3 V leaves the line free to move, so the device is stated."""
+    got = run(tmp_path, """
+        const report = analyse({supply: C3, pads: BUS, parts: [MCP9808, RESISTOR, RESISTOR],
+          wires: [...MCP_WIRES,
+            {pad: "3V3_OUT", part: 1, terminal: "lead A"},
+            {pad: "D4", part: 1, terminal: "lead B"},
+            {pad: "3V3_OUT", part: 2, terminal: "lead A"},
+            {pad: "D5", part: 2, terminal: "lead B"}]});
+        console.log(JSON.stringify(report.parts[0].device));
+    """)
+    assert got == MCP_STATED, got
+
+
 def test_a_supply_nothing_holds_leaves_the_part_with_no_device_and_names_the_pin(tmp_path):
     """VDD with no wire, or GND with none, is a supply the solve did not
     decide: the part states no VDD and the reason names the pin."""
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 6452f38a..481bc117 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -945,6 +945,7 @@ function readInputs(supply, inputs, volts, nodeOf, solved, grouped, blindGroups)
  * between the two levels, leaves the part with no address and no device; so
  * does a node a stood-in value decides, as for any input (`readInputs`).
  * `celsius` is not here: the bench's part carries it, `board3d.js` adds it.
+ * A line whose net a rail is on cannot move, so it leaves no device (OH-476).
  */
 function readDevices(bench, report, wiring, nodeOf, solved, grouped, blindGroups) {
   const notes = [];
@@ -986,6 +987,14 @@ function readDevices(bench, report, wiring, nodeOf, solved, grouped, blindGroups
       }
       const lines = {};
       for (const line of ["SDA", "SCL"]) {
+        // A rail holds the line still, whatever else is on it (OH-476).
+        const net = wiring.find(terminalKey(index, line));
+        const rail = bench.pads.find((pad) => RAILS[pad.name] !== undefined
+                                              && wiring.find(`pad:${pad.name}`) === net);
+        if (rail) {
+          return { why: `its ${line} is wired to ${rail.name}, which holds it at ` +
+                        `one level, and a bus line has to move` };
+        }
         const on = padsOn(line);
         if (on.length === 0) return { why: `its ${line} reaches no board pad` };
         if (on.length > 1) {
```

**Note 2026-12-24:** Waits for OH-161 to give back its files, and for nothing else. The branch is `oh-476-owner` at 236ba147, local to this machine. Files: webui/static/circuit.js and tests/webui/test_circuit.py. OH-474 is being worked on now and also changes circuit.js.

**Note 2026-12-31:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-24. The sweep rechecks it on 2027-01-07; if that is not what blocks it, add a note saying what does.
