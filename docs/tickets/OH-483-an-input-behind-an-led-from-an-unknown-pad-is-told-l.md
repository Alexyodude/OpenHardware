---
id: OH-483
title: An input behind an LED from an unknown pad is told low when the pad could drive
  it
status: blocked
priority: P2
owner: worker/oh-483
created: '2026-12-24'
---

Found in OH-474. `readInputs` in webui/static/circuit.js withholds a reading where the input shares a `group` with an unknown pad, and a group stops at a diode the solve left off. The diode may be off only because the solve gave the pad no drive. Measured with `analyse` under node on an ESP32-C3 supply: A0 unknown, an LED (2.2 V, 30 ohm) from A0 to 11, 231 ohm from 11 to GND, 11 an input. The answer is "low" at 0 V, with no note. With A0 high the same bench gives 0.86 V, which that chip reads as neither low nor high, so the board is told a level nobody knows. `readDevices` asks the same groups for a sensor's supply and may have the same fault (read, not measured). It is so before and after OH-474's patch, which changes only what parts say. Needs: an input that an unknown pad can reach through a diode that is off gets the answer that an input beside an unknown pad gets now, and an input no unknown pad reaches keeps its reading. Done when a test in tests/webui/test_circuit.py gives that bench and fails on the code before, with the supply case of `readDevices` measured too. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py. OH-161 claims them now, so touches is empty and this waits for it. Take it after OH-474, whose `moves` groups join through such diodes.

## Milestones

- [x] `analyse` given the ticket's bench (A0 unknown, an LED from A0 to 11, 231 ohm from 11 to GND) gives input 11 "open", no voltage and the blind note, in a test in tests/webui/test_circuit.py that fails on the code before
- [x] An MCP9808 whose supply or address pin an unknown pad can reach through an LED that is off is given no device and says why, measured on the code before and held by a test
- [x] An input and a device that no unknown pad reaches keep their readings: a rail between them, or a known pad behind the LED, in a test, and every test already in tests/webui/test_circuit.py passes
- [x] The change applies over OH-474 on origin/master, and over the patches waiting for the same files (OH-444, OH-459, OH-460, OH-471, OH-476), failing nothing there that they do not already fail
- [x] Every suite and every row of `python tools/checkall.py` passes with the change, or fails only where its base does
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after OH-474's and its tests pass from it

**Note 2026-12-24:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over OH-474's patch.

## Where it stands, 2026-12-24

**The fix is written, reviewed and tested, and is not on master.** It is the patch below, and it goes on after OH-474's. OH-161 claims both files, so this ticket is `blocked` and claims nothing.

### What it does

- **The ticket's bench:** input 11 is now "open" with no voltage, and the bench note says it "would read whatever a part with no published model, or a pad this board cannot answer for, made of it".
- **A sensor had the same fault, on its supply and on its address pins.** Both were measured on the code before. An MCP9808 fed through 1 kohm, with an LED from its VDD to an unknown pad, was stated at 3.3 V; with that pad low it is at 2.27 V. One whose A1 has 10 kohm to GND, and an LED from an unknown pad, was given an address; with that pad high A1 is at 1.09 V, no longer low. Now neither gets a device, and the reason names the pin.
- **A part with no model blinds the same way.** A buzzer in the unknown pad's place can hold an LED off only because of the value stood in for it.
- **How:** the test for "a value nobody published can move this" asks OH-474's `moves`, which looks through a diode that is off, where it asked `group`, which stops there.
- **What keeps its reading:** an input or a sensor pin with a rail between it and the unknown value, and one behind an LED from a pad whose level is known. What parts say does not change.

### Readings it no longer gives

An LED that the unknown pad can never turn on counts as a path too. An input held at GND through a resistor, with the LED's cathode on the unknown pad, read "low" correctly and is now "open" with the note. On 20,000 random benches 1,133 readings are withheld that were given before. For 377 of them a level of the pad that was tried changes the reading; for the other 756 none did. OH-474 accepts the same cost. Keeping these needs a solve at each level the pad could have.

### What was run

- **Every suite passes** on master at 73068e83 with OH-474's patch and this one, cores rebuilt. The rows of `tools/checkall.py` were run one by one, not through it: three skip for want of a PICSimLab source checkout, and the others pass.
- **The two new tests fail on the code before.** Ten changes to the new lines and to `moves` were each tried, and each fails at least one test.
- **Random benches:** of the readings given, the number an unknown pad could change went from 377 to 0, and sensors stated wrongly from 34 to 0.
- **Over the waiting patches:** over OH-476 it applies and tests/webui/test_circuit.py passes. Over OH-444, OH-459, OH-460 and OH-471 it conflicts in the text of circuit.js and was put together by hand. test_circuit.py passes there, and the other tests that use circuit.js fail only `test_what_an_uno_cannot_hold_does_not_stop_a_button_beside_it`, as they do without this patch.
- **An opus reviewer who did not write it approved it**, after 34,207 random benches of its own: no reading left that an unknown pad or a part with no model could change, and none withheld without a path from one. It asked for three comments to be put right, and they are. It then approved those, this ticket, and the version over OH-471, where 59,038 more benches found no such reading left.
- **From this file:** the patch taken out of it applies to master after OH-474's with `git apply`, and tests/webui/test_circuit.py passes.
- Not run: a browser.

### Found on the way

OH-486: a part beside one with no published model is told "nothing is driving it", though a real value could light it. It is older than this patch and stays after it.

### To land it

1. Land OH-474 first, by the steps in its ticket. This patch uses its `moves`.
2. Check that OH-161 no longer claims the two files, then `tickets.py set OH-483 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
3. Take the patch out of this file and `git apply --3way` it, or cherry-pick the last commit of the local branch `oh-483-owner`.
4. **If OH-471 landed first**, expect conflicts in circuit.js. The local branch `oh-483-over-471` has them resolved, in its last commit: `isBlind` goes into `solution` where `blindGroups` was, and OH-460's `blindNodes` stays.
5. Run the suites and `python tools/checkall.py`.

**Note 2026-12-24:** Waits for OH-474 to land and for OH-161 to give back its files. The branches are `oh-483-owner` at c95df08a and `oh-483-over-471` at 4fe0e11d. Files: webui/static/circuit.js and tests/webui/test_circuit.py.

## The patch

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 78d9869e..e8ca9f1b 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -1979,6 +1979,55 @@ def test_an_input_a_value_nobody_published_could_move_is_left_open(tmp_path):
     assert got["across"]["D1"] == "low", "a rail passed a stood-in value across"
 
 
+def test_an_input_an_unknown_pad_reaches_through_a_diode_that_is_off_is_left_open(tmp_path):
+    """**A diode beside an unknown pad may be off only because the solve gave
+    that pad no drive** (OH-483). An LED from `VBUS` to D1, with a resistor
+    from D1 to GND: told "low", and with that pad high D1 is at 0.86 V, which
+    is neither level. The same behind a part with no model: a buzzer from
+    `3V3_OUT` against a resistor to GND leaves an LED on to D2 off at the value
+    stood in for it, and one of five ohms would light it. A pad the solve does
+    know keeps the reading it gives, and so does an input with a rail between
+    it and the unknown pad."""
+    buzzer = '{label: "12 mm buzzer", terminals: ["negative", "positive"], model: null}'
+    got = run(tmp_path, """
+        const at = (part, terminal, pad) => ({pad, part, terminal});
+        const read = (parts, wires, state = "unknown") => {
+          const pads = XIAO.map((pad) => (pad.name === "VBUS" ? {...pad, state} : pad));
+          const {inputs, volts, note} = analyse({supply: C3, pads, parts, wires});
+          return {inputs, volts, note};
+        };
+        const led = [at(0, "anode", "VBUS"), at(0, "cathode", "D1"),
+                     at(1, "lead A", "D1"), at(1, "lead B", "GND")];
+        const coil = {label: "coil", terminals: ["negative", "positive"],
+                      model: {kind: "resistor", ohms: 5}};
+        const behind = [at(3, "positive", "3V3_OUT"),
+                        {part: 3, terminal: "negative", from: {part: 0, terminal: "anode"}},
+                        {part: 2, terminal: "lead A", from: {part: 0, terminal: "anode"}},
+                        at(2, "lead B", "GND"), at(0, "cathode", "D2"),
+                        at(1, "lead A", "D2"), at(1, "lead B", "GND")];
+        console.log(JSON.stringify({
+          unknown: read([LED, RESISTOR], led),
+          low: read([LED, RESISTOR], led, "low"),
+          high: read([LED, RESISTOR], led, "high"),
+          buzzer: read([LED, RESISTOR, RESISTOR, %s], behind),
+          coil: read([LED, RESISTOR, RESISTOR, coil], behind),
+          rail: read([LED, RESISTOR], [
+            at(0, "anode", "VBUS"), at(0, "cathode", "GND"),
+            at(1, "lead A", "D1"), at(1, "lead B", "GND")]),
+        }));
+    """ % buzzer)
+    for case, name in (("unknown", "D1"), ("buzzer", "D2")):
+        assert got[case]["inputs"][name] == "open", (case, got[case])
+        assert name not in got[case]["volts"], (case, got[case])
+        assert f"{name} would read whatever" in got[case]["note"], (case, got[case])
+    assert got["low"]["inputs"]["D1"] == "low", got["low"]
+    for case, name in (("high", "D1"), ("coil", "D2")):
+        assert got[case]["volts"][name] > C3["inputLowVolts"], (case, got[case])
+    assert got["rail"]["inputs"]["D1"] == "low", got["rail"]
+    for case in ("low", "rail"):
+        assert "would read whatever" not in (got[case]["note"] or ""), (case, got[case])
+
+
 def test_a_rail_cuts_what_hangs_off_it_from_an_input_it_holds(tmp_path):
     """**A rail holds its voltage whatever hangs off it** -- `3V3_OUT` as
     much as ground -- so nothing on its far side moves an input it drives.
@@ -2591,6 +2640,40 @@ def test_a_node_a_stood_in_value_decides_is_said_to_be_blind_and_not_open(tmp_pa
     assert "VDD and GND are not held" in got["bare"], got["bare"]
 
 
+def test_a_device_an_unknown_pad_reaches_through_a_diode_that_is_off_is_not_stated(tmp_path):
+    """The same diode at an MCP9808's own pins (OH-483). An LED from the VDD
+    node, fed through a resistor, down to X: with X low it pulls the supply
+    down. And one from X to an address pin with a resistor to GND: with X high
+    the pin is no longer low. So with X unknown there is no device, and the
+    reason names the pin. With X driven the solve answers for it, as before."""
+    got = run(tmp_path, """
+        const drop = {label: "drop", terminals: ["a", "b"], model: {kind: "resistor", ohms: 1000}};
+        const found = {};
+        for (const [name, rail, far, near] of [["VDD", "3V3_OUT", "cathode", "anode"],
+                                                 ["A1", "GND", "anode", "cathode"]]) {
+          const wires = [
+            ...MCP_WIRES.map((wire) => (wire.terminal === name ? {...wire, pad: "D1"} : wire)),
+            {pad: rail, part: 1, terminal: "a"}, {pad: "D1", part: 1, terminal: "b"},
+            {pad: "X", part: 2, terminal: far}, {pad: "D1", part: 2, terminal: near}];
+          for (const state of ["unknown", "low", "high"]) {
+            const {parts, inputs} = analyse({supply: C3, wires, parts: [MCP9808, drop, LED],
+              pads: [...BUS, {name: "X", state}]});
+            found[`${name} ${state}`] = {device: parts[0].device, reason: parts[0].reason, inputs};
+          }
+        }
+        console.log(JSON.stringify(found));
+    """)
+    for name in ("VDD", "A1"):
+        case = got[f"{name} unknown"]
+        assert case["device"] is None, (name, case)
+        assert f"its {name} is on a node that" in case["reason"], (name, case)
+        assert "published" in case["reason"], (name, case)
+    assert got["VDD high"]["device"]["vdd"] == 3.3, got["VDD high"]
+    assert got["VDD low"]["device"]["vdd"] < 3.3, got["VDD low"]
+    assert got["A1 low"]["device"]["address_pins"]["A1"] == "low", got["A1 low"]
+    assert got["A1 high"]["device"] is None, got["A1 high"]
+
+
 def test_an_i2c_model_with_ratios_out_of_order_or_range_or_no_device_is_refused(tmp_path):
     """0 < low < high <= 1 and a named part: inverted ratios (0.7 and 0.3), ones
     that are percentages (7 and 3) and a missing `device` each leave the part
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index dfcd58ba..95e0fed4 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -360,19 +360,21 @@ function nets() {
  * tells them apart, for `analyse`'s inputs and for whether a part's current
  * ran through a driven pin (OH-161).
  *
- * Two joins over what conducts. `decided` joins through everything, so a node
- * joined to ground's is decided by a source -- every source here is referred
- * to ground, a rail by an ideal source and a driven pin by its Thevenin
- * resistor. `group` stops at ground and at every rail, the `fixed` nodes,
- * because a fixed voltage carries no change across it: a node's group is
- * everything that can move it, and a fixed node has none. A diode that is off
- * does not conduct here -- its `OFF_OHMS` is an artefact, as `analyse` says of
- * its nanoamps. A part with no model conducts as `solve` stood it in, and
- * `analyse` marks every group it touches, so no node it reaches is read.
+ * Two joins over what conducts, and `moves`, which goes further. `decided`
+ * joins through everything that conducts, so a node joined to ground's is
+ * decided by a source -- every source here is referred to ground, a rail by an
+ * ideal source and a driven pin by its Thevenin resistor. `group` stops at
+ * ground and at every rail, the `fixed` nodes, because a fixed voltage carries
+ * no change across it: a node's group is everything that can move it while the
+ * diodes stay as the solve left them, and a fixed node has none. A diode that
+ * is off does not conduct here -- its `OFF_OHMS` is an artefact, as `analyse`
+ * says of its nanoamps. A part with no model conducts as `solve` stood it in,
+ * and `analyse` reads no input and no device pin from a node it can move.
  *
  * `moves` stops where `group` does and joins through a diode that is off as
  * well: an unknown pad stamps nothing, so a diode beside one may be off only
- * because the solve gave that pad no drive (OH-474).
+ * because the solve gave that pad no drive (OH-474), or beside a part with no
+ * model because of the value stood in for it (OH-483).
  */
 function groups(elements, on, fixed) {
   const whole = nets();
@@ -594,7 +596,7 @@ export function analyse(bench) {
     // impedance and what it does is on the wire, which the board's
     // controller answers. This is before the `ASSUMED_OHMS` branch below,
     // which would stand it in as a resistor across its first two terminals
-    // and blind every group they reach. What the bench states of it is read
+    // and blind every node they can move. What the bench states of it is read
     // after the solve, by `readDevices`.
     if (model?.kind === "i2c_device") continue;
     const a = nodeOf(terminalKey(index, names[0]));
@@ -638,25 +640,26 @@ export function analyse(bench) {
   const fixed = new Set([0]);
   for (const element of elements) if (element.kind === "source") fixed.add(element.a);
   const grouped = groups(elements, solved.on, fixed);
-  // The groups a driven pin can move, and the groups a value nobody
-  // published can: a pad this board cannot answer for, or either end of a
-  // part with no model (OH-161).
+  // The groups a driven pin can move, and the nodes a value nobody published
+  // holds: a pad this board cannot answer for, and either end of a part with
+  // no model (OH-161).
   const drivenGroups = new Set();
-  const blindGroups = new Set();
+  const unpublished = [];
   for (const pad of bench.pads) {
     if (RAILS[pad.name] !== undefined) continue;
-    const group = grouped.group(nodeOf(`pad:${pad.name}`));
+    const at = nodeOf(`pad:${pad.name}`);
+    const group = grouped.group(at);
     if (group === null) continue;
     if (pad.state === "high" || pad.state === "low") drivenGroups.add(group);
-    if (pad.state === "unknown") blindGroups.add(group);
+    if (pad.state === "unknown") unpublished.push(at);
   }
   for (const element of elements) {
-    if (!element.assumed) continue;
-    for (const end of [element.a, element.b]) {
-      const group = grouped.group(end);
-      if (group !== null) blindGroups.add(group);
-    }
+    if (element.assumed) unpublished.push(element.a, element.b);
   }
+  //: Whether one of those can move a node. Asked of `moves` and not of
+  //: `group`: a diode in between may be off only because of the value the
+  //: solve stood in (OH-483).
+  const isBlind = (node) => unpublished.some((at) => grouped.moves(at, node));
   //: Whether a part's current ran through a pin whose drive is only
   //: typical: the file header says what is then said, and what is not.
   const typical = (index, names) => supply.typical === true
@@ -882,12 +885,12 @@ export function analyse(bench) {
     if (sentence) notes.push(sentence);
   }
   notes.push(...readInputs(supply, inputs, volts, nodeOf, solved, grouped,
-                           blindGroups));
+                           isBlind));
   // Only where the board has a bus to state a device to: its supply states
   // the input levels, as its description reads input and holds a bus.
   if (reads) {
     notes.push(...readDevices(bench, report, wiring, nodeOf, solved, grouped,
-                              blindGroups));
+                              isBlind));
   }
   if (assumed) {
     notes.push("One part on this bench publishes no electrical model, so no " +
@@ -906,8 +909,8 @@ export function analyse(bench) {
  * must say about it (OH-161). Called by `analyse` only once the circuit has
  * solved.
  *
- * A pad is "open" until something decides it: a group a value nobody
- * published can move keeps it open, and so does a node no source reaches --
+ * A pad is "open" until something decides it: a node a value nobody published
+ * can move (`isBlind`) keeps it open, and so does a node no source reaches --
  * it is at zero only through `GMIN`. A decided voltage is held against the
  * two levels the chip guarantees an input reads: at or past `inputHighVolts`
  * it is "high", at or under `inputLowVolts` "low", and between the two the
@@ -919,13 +922,12 @@ export function analyse(bench) {
  * past one (step 4): it is what an ADC converts, and a divider's midpoint is
  * exactly the voltage a digital input cannot read.
  */
-function readInputs(supply, inputs, volts, nodeOf, solved, grouped, blindGroups) {
+function readInputs(supply, inputs, volts, nodeOf, solved, grouped, isBlind) {
   const between = [];
   const blind = [];
   for (const name of Object.keys(inputs)) {
     const at = nodeOf(`pad:${name}`);
-    const group = grouped.group(at);
-    if (group !== null && blindGroups.has(group)) { blind.push(name); continue; }
+    if (isBlind(at)) { blind.push(name); continue; }
     if (!grouped.decided(at)) continue;
     const solvedVolts = solved.volts[at];
     volts[name] = Math.round(solvedVolts * MICROVOLTS) / MICROVOLTS;
@@ -963,10 +965,10 @@ function readInputs(supply, inputs, volts, nodeOf, solved, grouped, blindGroups)
  * GND; and each of A0 to A2 is "high" or "low" against the model's own VIH
  * and VIL ratios of that supply. An address pin nothing holds, or one
  * between the two levels, leaves the part with no address and no device; so
- * does a node a stood-in value decides, as for any input (`readInputs`).
+ * does a node a value nobody published can move, as for any input.
  * `celsius` is not here: the bench's part carries it, `board3d.js` adds it.
  */
-function readDevices(bench, report, wiring, nodeOf, solved, grouped, blindGroups) {
+function readDevices(bench, report, wiring, nodeOf, solved, grouped, isBlind) {
   const notes = [];
   for (const [index, part] of bench.parts.entries()) {
     const model = part.model;
@@ -977,11 +979,10 @@ function readDevices(bench, report, wiring, nodeOf, solved, grouped, blindGroups
     if (entry.destroyed || !touched) continue;
 
     // "held", "open" (nothing decides the node) or "blind" (a value nobody
-    // published does): the reader's next step differs, so the words do.
+    // published can move it): the reader's next step differs, so the words do.
     const holding = (name) => {
       const at = nodeOf(terminalKey(index, name));
-      const group = grouped.group(at);
-      if (group !== null && blindGroups.has(group)) return "blind";
+      if (isBlind(at)) return "blind";
       return grouped.decided(at) ? "held" : "open";
     };
     const blindWords = "on a node that a part with no published model, or " +
```

**Note 2026-12-25:** No blocker MOI can check, per MOI's blocked sweep: it may be stale, but MOI cannot confirm it: All four milestones are checked, including the bench test that fails on the old code, the MCP9808 supply case, the unchanged-reading case, and applying over OH-474 on origin/master. The ticket names no commit, so this is inferred from the checked milestones. The sweep rechecks it on 2027-01-01; a note naming what it waits on (a ticket, an owner decision or an outside dependency) is read before then, and if its rechecks find no change it goes to the owner to close.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-474 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-24. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
