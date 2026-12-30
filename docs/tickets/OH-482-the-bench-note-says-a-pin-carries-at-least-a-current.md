---
id: OH-482
title: The bench note says a pin carries at least a current that an unknown pad could
  lower
status: blocked
priority: P2
owner: worker/oh-482
created: '2026-12-24'
---

Found in OH-474. `analyse` in webui/static/circuit.js solves with an unknown pad left out, and the bench note then gives a driven pin's current as a minimum although the pad could be feeding the same parts. Measured under node on an ATmega328P supply (5 V, 40 ohm pins): 13 high, a bare 2.2 V LED from 13 to GND, 231 ohm from 13 to A0, A0 unknown. The note says "Pin 13 carries at least 40 mA, past the 20 mA this board rates a pin for and past the 40 mA absolute maximum in the ATmega328P's datasheet, which is permanent". With A0 high the pin carries 37.6 mA (43.2 mA in the LED less 5.6 mA from A0), so neither "at least" nor "permanent" holds. It is so before and after OH-474's patch. After that patch the note also carries the sentence on benches where the part's own warning did before, such as 150 ohm from 13 to GND with the same A0 branch. Needs: a pin whose circuit an unknown pad can move is given no minimum that the pad could break, and a pin that no unknown pad reaches keeps its sentence. Done when a test in tests/webui/test_circuit.py gives that bench, finds no such claim, and fails on the code before. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py. OH-161 claims them now, so touches is empty and this waits for it. Take it after OH-474, whose `moves` groups say which pins an unknown pad reaches.

**Note 2026-12-24:** Skipped by batch-oh-478, not started, and raised from P3 to P2. It needs webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 (in-progress) claims, so they could not be claimed here and nothing was changed. OH-474, whose moves groups the text above builds on, is blocked. Take it once OH-161 has given those two files back and OH-474 has landed.

**Note 2026-12-24:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches of OH-474 and OH-483.

## Milestones

- [x] `analyse` given the ticket's bench (13 high, a bare LED from 13 to GND, 231 ohm from 13 to A0, A0 unknown) gives no current for pin 13 in its note, and the same for 150 ohm in place of the LED, in a test in tests/webui/test_circuit.py that fails on the code before
- [x] A pin that no unknown pad reaches, or that a rail holds, keeps its sentence beside an unknown pad, in a test, and every test already in tests/webui/test_circuit.py passes
- [x] On random benches, no pin sentence is left that some level of an unknown pad makes false, counted before and after
- [x] The change applies over OH-474 and OH-483 on origin/master, and over the patches waiting for the same files (OH-444, OH-459, OH-460, OH-471, OH-476), failing nothing there that they do not already fail
- [x] Every suite and every row of `python tools/checkall.py` passes with the change, or fails only where its base does
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after OH-474's and OH-483's and its tests pass from it

## Where it stands, 2026-12-24

**The fix is written, reviewed and tested, and is not on master.** It is the patch below, and it goes on after OH-474's and then OH-483's. OH-161 claims both files, so this ticket is `blocked` and claims nothing.

### What it does

- **The ticket's bench:** with A0 unknown, nothing states a current for pin 13 any more, neither the note nor a part. The same for 150 ohm from 13 to GND in place of the LED, and for a pin that sinks.
- **A path through a diode that is off counts.** An LED from the unknown pad may be off only because the solve gave that pad no drive.
- **What keeps its sentence:** a pin no unknown pad reaches, and one with a rail between it and the pad. Another pin on the same bench keeps its own.
- **How:** one check in the `pinAmps` loop of `analyse`, which asks OH-474's `moves` whether any unknown pad can move the pin.

### Sentences it no longer gives

A true warning goes with the false ones. `moves` says that a pad could move a pin, not by how much, so 22 ohm from 13 to GND with a large resistor to an unknown pad is no longer warned about. On the reviewer's random benches 48,264 sentences were withheld, and 9,847 of them were true at every level tried. OH-474 and OH-483 accept the same cost. Keeping these needs a solve at each level the pad could have.

### What was run

- **Every suite passes** on be4ae751 with the two patches before it and this one, cores rebuilt; no file but tickets has changed on master since. The rows of `tools/checkall.py` were run one by one, not through it: three skip for want of a PICSimLab source checkout, and the others pass.
- **The new test fails on the code before**, and is the only one that does. The reviewer tried 13 changes to the new lines. Ten failed a test; of the other three, one now does, one changes nothing (the two arguments of `moves` swapped), and one is `isBlind`, below.
- **Random benches:** in two runs of 30,000, the pin sentences some level of an unknown pad makes false went from 1,015 of 3,338 and 1,008 of 3,340 to none of 2,082 and none of 2,096. In the reviewer's own 391,481 benches, from 38,417 of 142,966 to none of 94,702, with nothing changed but these sentences.
- **Over the waiting patches:** over OH-476 it applies and tests/webui/test_circuit.py passes. Over the branch that holds OH-444, OH-459, OH-460 and OH-471 it applies, and the tests that use circuit.js fail only `test_what_an_uno_cannot_hold_does_not_stop_a_button_beside_it`, as they do without this patch.
- **An opus reviewer who did not write it approved it**, then approved the two small changes its review led to (a test case and a comment) and the version over OH-471. Buttons, pull-ups and a pad's second name were checked there on four benches, not at random.
- **From this file:** the patches taken out of OH-474's, OH-483's and this ticket apply in that order to master at c36d4701 with `git apply`, and tests/webui/test_circuit.py passes.
- Not run: a browser.

### Found on the way

- OH-488: a pin beside a part with no published model is told a minimum that a real value could lower. Asking `isBlind` here in place of `moves` would answer it. That is left to OH-488, because it withholds more and needs its own test.
- OH-491: a destroyed part says the circuit shown is still the intact one, and it is solved without that part.

### To land it

1. Land OH-474 and then OH-483, by the steps in their tickets.
2. Check that OH-161 no longer claims the two files, then `python tools/tickets.py set OH-482 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
3. Take the patch out of this file and `git apply --3way` it, or cherry-pick the last commit of the local branch `oh-482-owner`.
4. **If OH-471 landed first**, cherry-pick the last commit of the local branch `oh-482-over-471` instead.
5. Run the suites and `python tools/checkall.py`.

**Note 2026-12-24:** Waits for OH-474 and OH-483 to land and for OH-161 to give back its files. The branches are `oh-482-owner` at 83034eee and `oh-482-over-471` at f873c305. Files: webui/static/circuit.js and tests/webui/test_circuit.py.

## The patch

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index e8ca9f1b..a08e44ed 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -1686,6 +1686,57 @@ def test_a_destroyed_parts_pin_is_still_named(tmp_path):
     assert "rates a pin for" in got["note"]
 
 
+def test_a_pin_an_unknown_pad_could_feed_is_given_no_minimum(tmp_path):
+    """**The solve leaves an unknown pad out, so what it gives a pin beside
+    one is not a minimum** (OH-482). A bare LED on 13, and 231 ohms from 13 to
+    A0: the note said "at least 40 mA" and "permanent", and with A0 high the
+    pin carries 37.6 mA. The same with 150 ohms in the LED's place, with 13
+    low and sinking the LED, and with A0 behind an LED that the solve left
+    off. A pin the pad cannot reach keeps its sentence, one after it on the
+    same bench too, and so does one that a rail holds."""
+    got = run(tmp_path, """
+        const at = (part, terminal, pad) => ({pad, part, terminal});
+        const ohms150 = {...RESISTOR, model: {kind: "resistor", ohms: 150}};
+        //: Everything said of a limit: the bench note and the parts' warnings.
+        const said = (parts, wires, states = {}) => {
+          const report = analyse({supply: UNO, parts, wires,
+            pads: PADS.map((pad) => ({...pad, state: states[pad.name] ?? pad.state}))});
+          return [report.note, ...report.parts.map((part) => part.warning)].join(" ");
+        };
+        const branch = [at(1, "lead A", "13"), at(1, "lead B", "A0")];
+        const led = [at(0, "anode", "13"), at(0, "cathode", "GND"), ...branch];
+        const load = [at(0, "lead A", "13"), at(0, "lead B", "GND"), ...branch];
+        const sink = [at(0, "anode", "5V"), at(0, "cathode", "13"), ...branch];
+        const behind = [at(0, "anode", "13"), at(0, "cathode", "GND"),
+                        at(1, "cathode", "13"), at(1, "anode", "A0")];
+        console.log(JSON.stringify({
+          unknown: {
+            led: said([LED, RESISTOR], led),
+            load: said([ohms150, RESISTOR], load),
+            sink: said([LED, RESISTOR], sink, {13: "low"}),
+            behind: said([LED, LED], behind),
+          },
+          beside: said([LED, RESISTOR, {...RESISTOR, model: {kind: "resistor", ohms: 22}}],
+                       [...led, at(2, "lead A", "12"), at(2, "lead B", "5V")]),
+          high: said([LED, RESISTOR], led, {A0: "high"}),
+          input: said([LED, RESISTOR], led, {A0: "input"}),
+          apart: said([LED, RESISTOR], [at(0, "anode", "13"), at(0, "cathode", "GND"),
+                                        at(1, "lead A", "12"), at(1, "lead B", "A0")]),
+          rail: said([LED, RESISTOR], [at(0, "anode", "13"), at(0, "anode", "GND"),
+                                       ...branch]),
+        }));
+    """)
+    for case, note in got["unknown"].items():
+        assert "Pin 13" not in note, (case, note)
+    assert "Pin 13" not in got["beside"], got["beside"]
+    assert "Pin 12 carries at least 75 mA" in got["beside"], got["beside"]
+    assert "Pin 13 carries at least 38 mA" in got["high"], got["high"]
+    assert "permanent" not in got["high"], got["high"]
+    for case in ("input", "apart"):
+        assert "Pin 13 carries at least 40 mA" in got[case], (case, got[case])
+    assert "Pin 13 carries at least 125 mA" in got["rail"], got["rail"]
+
+
 # --- the first three-terminal part (OH-126) ----------------------------------
 
 
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 95e0fed4..7ec96b5f 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -676,6 +676,11 @@ export function analyse(bench) {
   const pinAmps = new Map();
   for (const pad of bench.pads) {
     if (pad.state !== "high" && pad.state !== "low") continue;
+    // **No current for a pin an unknown pad can move** (OH-482). The solve
+    // left that pad out, and it may be feeding the same parts, so the pin may
+    // carry less than was solved and "at least" would not hold.
+    if (bench.pads.some((other) => other.state === "unknown" && grouped.moves(
+      nodeOf(`pad:${other.name}`), nodeOf(`pad:${pad.name}`)))) continue;
     const volts = solved.volts[nodeOf(`pad:${pad.name}`)];
     const ohms = driveOhms(bench.supply, pad.name, pad.state);
     pinAmps.set(pad.name, pad.state === "high"
@@ -874,7 +879,8 @@ export function analyse(bench) {
   // maximum -- and the whole report used to say only "off ... cathode is in
   // mid-air": `warn` was reachable only through a lit part, and nothing in
   // that circuit lights. The pin's current is already in `pinAmps` whatever
-  // the parts do, so the check belongs to the pin. A pin a surviving warning
+  // the parts do, unless an unknown pad can move the pin (OH-482), so the
+  // check belongs to the pin. A pin a surviving warning
   // already names is skipped -- one sentence per fact, not one per place that
   // noticed it.
   for (const [name, amps] of pinAmps) {
```

**Note 2026-12-31:** Still waiting, per MOI's blocked sweep: it waits on OH-474 to be done, OH-483 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-24. The sweep rechecks it on 2027-01-07; if that is not what blocks it, add a note saying what does.
