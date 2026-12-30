---
id: OH-474
title: A part that reaches an unknown pin through a resistor is told no current flows
status: blocked
priority: P2
owner: worker/oh-474
created: '2026-12-24'
---

Found in OH-460. webui/static/circuit.js marks a part as one it cannot answer for only when the part is wired straight to a pad whose state is unknown. One resistor further on it is given an answer instead. Measured with `analyse` under node: A0 unknown, R1 from A0 to R2, R2 to GND. R2 is told "no current: both its leads are at the same voltage", which nobody knows. Needs: a part whose voltage depends on an unknown pad says so, however many parts lie between, while a part whose own two nodes are held by rails keeps its answer. Done when a test in tests/webui/test_circuit.py gives that circuit and R2 gives the unknown pad as its reason, and it fails on the code before. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py. OH-161 claims them now, so touches is empty and this waits for it.

**Note 2026-12-24:** Skipped by batch-oh-472 and set open at P2. It needs webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 (in progress) still claims on origin/master. Nothing was changed. Take it once OH-161 gives those files up.

## Milestones

- [x] `analyse` given A0 unknown, R1 from A0 to R2 and R2 to GND gives R2 the unknown pad as its reason and no current, in a test in tests/webui/test_circuit.py that fails on the code before
- [x] A part whose own nodes are all held by rails keeps its answer and its current beside an unknown pad, in a test
- [x] A part with one leg in mid-air still says so, and every test already in tests/webui/test_circuit.py passes
- [x] The change applies and its tests pass on origin/master and over the patches waiting for the same file (OH-444, OH-459, OH-460, OH-471)
- [x] Every suite and every row of `python tools/checkall.py` passes with the change, or fails only where its base does
- [x] A reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master and its tests pass from it

**Note 2026-12-24:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository.

## Where it stands, 2026-12-24

**The fix is written, reviewed and tested, and is not on master.** It is the patch below. OH-161 claims both files, so this ticket is `blocked` and claims nothing.

### What it does

- **The ticket's circuit:** R2 now says "in a circuit with A0, which this board description cannot answer for", with no current.
- **How far it reaches:** every part whose nodes an unknown pad can move names that pad, however many parts lie between. It looks through a diode that the solve left off too, because the diode may be off only because the solve gave the pad no drive.
- **What keeps its answer:** a part held by rails at both ends, and a part with a leg in mid-air. Pin readings are unchanged. A pin's over-current sentence moves from the part to the bench note when the part can no longer be answered for.

### Answers it no longer gives

The review found three kinds of part that had a correct answer and now say "cannot answer". Neither is told anything false.

- **A dead end further on.** A0, R1, R2, R3, with R3's far lead in mid-air. No current flows in R2 whatever A0 does, but only R3 still says so.
- **A part that shares a driven pin with an unknown pad.** An LED and resistor on pin 13, with another resistor from 13 to A0. The LED is lit either way, at 7.3 to 9.5 mA, but the page's "at least 9.3 mA" was false. An LED that A0 can never turn on counts as a path as well.
- **A part that is destroyed whatever the pad does.** A bare LED on pin 13, with 231 ohm from 13 to A0, takes 33 to 43 mA against a 30 mA maximum. It was reported damaged and now is not. The bench note still says that pin 13 is past its absolute maximum.

Keeping these needs a solve at each level the pad could have.

### What was run

- **On master at 6879fa92, cores rebuilt:** every suite passes. In `tools/checkall.py` three rows skip for want of a PICSimLab source checkout, and the others pass. The rows were run one by one, not through `checkall.py`.
- **The tests hold each part of it.** With master's circuit.js, the unknown-pad test fails. So does one matching test for each of these: stopping at diodes that are off, joining through rails, putting the check before the mid-air one, and naming a pad once per hole.
- **Over OH-444, OH-459, OH-460 and OH-471, at 63660ee4:** 18 tests fail, the same 18 as without this patch. OH-471 lists them.
- **An opus review approved it.** It compared 60,000 random benches with the solve at A0 high, low and `input`, and found no answer left that depends on A0. Not covered: a level between, parts with no model, I2C devices, the bench note, and benches where a solve failed. It then approved the two edits made after it: the test for pads listed twice, and the port in step 3 below.
- **From this file:** the patch taken out of it applies to master with `git apply`, and tests/webui/test_circuit.py passes.
- Not run: a browser.

### Found on the way

Both are older than this patch and stay after it. OH-482: the bench note gives a pin a minimum current that an unknown pad could lower. OH-483: an input behind an LED from an unknown pad is told "low".

### To land it

1. Check that OH-161 is done or no longer claims the two files, then `tickets.py set OH-474 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
2. Take the patch out of this file and `git apply --3way` it. The same commit is on the local branch `oh-474-owner`. It does not need OH-444, OH-459, OH-460 or OH-471, and fits before or after them.
3. **If OH-459 landed first**, change `.map((pad) => pad.name)` in the patch to `.map(printed)`, so that a pad with two labels is named `A4/SDA`. If this lands first, OH-459 needs that change. The local branch `oh-474-over-471` has it, with its test.
4. OH-476's patch is for the same two files. This one applies over it on master at 1ac68c8a, and tests/webui/test_circuit.py passes with both, 100 tests.
5. Run the suites and `python tools/checkall.py`.

**Note 2026-12-24:** Waits for OH-161 to give back its files. The branch is `oh-474-owner` at 6c8abf49. Files: webui/static/circuit.js and tests/webui/test_circuit.py.

**Note 2026-12-24:** Landing came back once, after this ticket had landed. `tickets.py check` refused the commit that files OH-482, because without `OH_TICKET` it reads the ticket held from `.omc/current-ticket`, which said OH-474. With `OH_TICKET=OH-482` it passes. Nothing in the patch changed.

## The patch

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 2788eeef..78d9869e 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -571,6 +571,81 @@ def test_a_pad_this_repository_cannot_answer_for_stays_unanswerable(tmp_path):
     assert "cannot answer for" in got["reason"]
 
 
+def test_an_unknown_pad_is_as_unknown_through_another_part(tmp_path):
+    """A0 through one resistor to a second, and that one to ground (OH-474).
+
+    The second touches no unknown pad, and it was "off", "both its leads are
+    at the same voltage": A0 stamps nothing, so the solve put its node at
+    zero. A sketch holding A0 high would put 10 mA through it. The same with
+    an LED between, which is off only because the solve gave A0 no drive.
+    The pads are listed twice, as the page lists a pin with two holes, and the
+    reason names A0 once.
+    """
+    for first, terminal, far in (("RESISTOR", "lead A", "lead B"),
+                                 ("LED", "anode", "cathode")):
+        got = run(tmp_path, f"""
+            console.log(JSON.stringify(analyse({{
+              supply: UNO, pads: [...PADS, ...PADS], parts: [{first}, RESISTOR],
+              wires: [
+                {{pad: "A0", part: 0, terminal: "{terminal}"}},
+                {{from: {{part: 0, terminal: "{far}"}}, part: 1, terminal: "lead A"}},
+                {{pad: "GND", part: 1, terminal: "lead B"}},
+              ]}}).parts[1]));
+        """)
+        assert got["drive"] == "unanswerable", (first, got)
+        assert got["amps"] is None, (first, got)
+        assert got["reason"] == ("in a circuit with A0, which this board "
+                                 "description cannot answer for"), (first, got)
+
+
+def test_a_part_held_by_rails_keeps_its_answer_beside_an_unknown_pad(tmp_path):
+    """No pad moves a rail, so what `5V` feeds to ground carries the same
+    whatever A0 does behind another part on that rail, or on the rail itself.
+    One resistor, whose two nodes are both rails, and then two in series,
+    whose midpoint is not one but is reached from A0 only through one."""
+    got = run(tmp_path, """
+        const across = [
+          {pad: "5V", part: 0, terminal: "lead A"},
+          {pad: "GND", part: 0, terminal: "lead B"},
+        ];
+        const series = [
+          {pad: "5V", part: 0, terminal: "lead A"},
+          {from: {part: 0, terminal: "lead B"}, part: 2, terminal: "lead A"},
+          {pad: "GND", part: 2, terminal: "lead B"},
+        ];
+        const behind = [
+          {pad: "5V", part: 1, terminal: "lead A"},
+          {pad: "A0", part: 1, terminal: "lead B"},
+        ];
+        const upon = [
+          {pad: "5V", part: 1, terminal: "lead A"},
+          {pad: "A0", part: 1, terminal: "lead A"},
+        ];
+        const parts = [RESISTOR, RESISTOR, RESISTOR];
+        const seen = (...wires) => analyse(
+          {supply: UNO, pads: PADS, parts, wires: wires.flat()}).parts;
+        console.log(JSON.stringify([
+          [seen(across, behind), 231], [seen(across, upon), 231],
+          [seen(series, behind), 462], [seen(series, upon), 462]]));
+    """)
+    for parts, ohms in got:
+        assert parts[0]["drive"] == "lit", (ohms, parts)
+        assert parts[0]["amps"] == pytest.approx(5.0 / ohms), (ohms, parts)
+
+
+def test_a_leg_in_mid_air_behind_an_unknown_pad_is_still_in_mid_air(tmp_path):
+    """No current returns through it whatever A0 does, and the missing wire is
+    what the reader can fix."""
+    got = run(tmp_path, bench("""[
+        {pad: "A0", part: 0, terminal: "lead A"},
+        {from: {part: 0, terminal: "lead B"}, part: 1, terminal: "lead A"},
+    ]""", parts="[RESISTOR, RESISTOR]") + """
+        console.log(JSON.stringify(report.parts[1]));
+    """)
+    assert got["drive"] == "off"
+    assert "lead B is in mid-air" in got["reason"], got["reason"]
+
+
 def test_a_rail_the_board_does_not_name_drives_nothing(tmp_path):
     """`VIN` is whatever somebody plugged in, and this simulation has no jack.
 
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 6452f38a..dfcd58ba 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -369,22 +369,29 @@ function nets() {
  * does not conduct here -- its `OFF_OHMS` is an artefact, as `analyse` says of
  * its nanoamps. A part with no model conducts as `solve` stood it in, and
  * `analyse` marks every group it touches, so no node it reaches is read.
+ *
+ * `moves` stops where `group` does and joins through a diode that is off as
+ * well: an unknown pad stamps nothing, so a diode beside one may be off only
+ * because the solve gave that pad no drive (OH-474).
  */
 function groups(elements, on, fixed) {
   const whole = nets();
   const local = nets();
+  const either = nets();
   for (const element of elements) {
     if (element.kind === "current") continue;
+    const free = !fixed.has(element.a) && !fixed.has(element.b);
+    if (free) either.join(String(element.a), String(element.b));
     if (element.kind === "diode" && !on[element.id]) continue;
     whole.join(String(element.a), String(element.b));
-    if (!fixed.has(element.a) && !fixed.has(element.b)) {
-      local.join(String(element.a), String(element.b));
-    }
+    if (free) local.join(String(element.a), String(element.b));
   }
   const ground = whole.find("0");
   return {
     decided: (node) => whole.find(String(node)) === ground,
     group: (node) => (fixed.has(node) ? null : local.find(String(node))),
+    moves: (one, other) => !fixed.has(one)
+      && either.find(String(one)) === either.find(String(other)),
   };
 }
 
@@ -735,6 +742,19 @@ export function analyse(bench) {
     // `Electrical.forward` in `tools/import_3d_model.py`, which is absent for
     // exactly this reason -- so its magnitude is the whole of what it does.
     const amps = model?.kind === "diode" ? signed : Math.abs(signed);
+    // **An unknown pad is as unknown through a resistor** (OH-474). It stamps
+    // nothing, so what the solve gave this part is what it would carry with
+    // the pad not there. No pad moves a rail, so a part held by rails at both
+    // ends keeps its answer, and a rail's own pad, `unknown` too, is not one.
+    const unknown = new Set(bench.pads.filter((pad) =>
+      pad.state === "unknown" && names.some((name) => grouped.moves(
+        nodeOf(`pad:${pad.name}`), nodeOf(terminalKey(index, name)))))
+      .map((pad) => pad.name));
+    if (unknown.size) {
+      entry.reason = `in a circuit with ${[...unknown].join(" and ")}, which ` +
+                     `this board description cannot answer for`;
+      continue;
+    }
     // A part with no model at all, and a model that states neither a forward
     // drop nor a resistance, are the same thing to a reader: nothing here can
     // say what it does.
```

**Note 2026-12-31:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-24. The sweep rechecks it on 2027-01-07; if that is not what blocks it, add a note saying what does.
