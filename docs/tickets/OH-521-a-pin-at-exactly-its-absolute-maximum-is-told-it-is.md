---
id: OH-521
title: A pin at exactly its absolute maximum is told it is past it, by the solver's
  leakage
status: blocked
priority: P2
owner: worker/oh-521
created: '2026-12-25'
---

Found in OH-514. `analyse` in webui/static/circuit.js tells a pin that carries exactly its limit that it is past it. Measured under node on the Uno supply the tests use (5 V, 40 ohm source, 40 mA absolute maximum): one bare 2.2 V LED (30 ohm) from pin 13 to GND is 2.8 / 70 = 40 mA exactly, and the bench note says "Pin 13 carries at least 40 mA, past the 20 mA this board rates a pin for and past the 40 mA absolute maximum in the ATmega328P's datasheet, which is permanent". With 30.001 ohm the second half goes away. The LED solves as 0.039999999998 A and the pin as about 2e-12 A over 0.040, which is what the parts and nodes that are off leak in the solve (`GMIN`, `OFF_OHMS`), so a damage claim rests on an artefact. Each LED the wrong way round on that pin adds about 1.5 nA more. It is so on master and after the patch of OH-514, which rounds the figure and leaves the comparison alone. The comparisons are `amps > limit` in `pinSentence`, `warn` and `destroys`, and `typicallyPast` has its own. Needs: a current past a limit by no more than the solve can leak is not called past it, in all of them, and one a microamp or more past still is. Done when a test in tests/webui/test_circuit.py gives this bench, with and without a reversed LED beside, and fails on the code before. Take it after OH-514, whose `atLeast` already allows 1e-4 mA for the same leakage: use one number for both. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-25:** Skipped on 2026-12-25 by the batch of OH-512: the fix needs webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161, in progress, claims, and it follows OH-514, which is blocked and whose atLeast is not on master. Left open at P2; no code was changed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [x] A test in tests/webui/test_circuit.py gives the bench above, alone and with a reversed LED beside: the pin is told it is past the 20 mA rating and not past the 40 mA absolute maximum. It fails on the code before
- [x] In the same way a part exactly at its rating, and at its absolute maximum, is neither warned of it, destroyed nor told "typically past" it, in a test that fails on the code before for each of the four comparisons
- [x] A current a microamp past each of those limits is still called past it, in a test that fails with a wider allowance
- [x] `atLeast` and the four comparisons share one number for the leakage, and random benches change no sentence but where a current is within that number of a limit
- [x] The change applies over OH-514's patch and over the others waiting for the same files, failing nothing there that they do not already fail
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after the patches it stands on and its tests pass from it

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files.

## Where it stands, 2026-12-25

The fix is written, and waits for OH-161 to give back its two files.

`circuit.js` gets one number, `LEAKED_AMPS` (1e-7 A), and one question, `isPast(amps, limit)`, which is true only for a current more than that past a limit. A reversed LED on 5 V leaks 5 nA through `OFF_OHMS`, so the number covers twenty of them on one node and is a tenth of the microamp this ticket asks to keep. There are six comparisons and not four: two in `typicallyPast`, two in `pinSentence`, one in `warn` and one in `destroys`. All six ask `isPast` now, and so does OH-514's `atLeast`, whose own 1e-4 mA became the same number.

On this ticket's bench the note now ends at "past the 20 mA this board rates a pin for". At 40.001 mA it still says it is past the 40 mA absolute maximum.

`noMinimum`, which OH-488 brings, has a 1e-7 of its own. It compares two solves and not a current with a limit, so it was left as it is.

### The tests fail without the rule

`tests/webui/test_circuit.py` gains two tests: a pin at 20, 20.001, 40 and 40.001 mA with 0, 1 and 10 reversed LEDs beside, and a part at each of its own two limits and a microamp past each, on the Uno and on the ESP32-C3's typical supply.

| `circuit.js` | `test_circuit.py` |
|---|---|
| the change | 114 passed |
| the code before | 2 failed, both of them new |
| `LEAKED_AMPS` 0 | 4 failed |
| `LEAKED_AMPS` 1e-9 | 3 failed |
| `LEAKED_AMPS` 1.1e-6 | 5 failed |
| the number taken off the limit, not added | 2 failed |
| any one of the six comparisons put back | 1 failed, for each of the six |
| `atLeast`'s comparison put back | 1 failed |
| `atLeast`'s rounding without the number | 2 failed |
| `isPast` without its test for a limit nobody states | 1 failed |

### Random benches

Old code against new, seven seeds of 30 s, about 2.05 million different benches and 9.3 million comparisons with a limit. About 28,100 of those had a current within 1e-7 A above the limit. About 22,970 benches changed their words, and each of them had such a current. The reviewer's own 400,000 benches found the same.

### Over the patches waiting for the same files

It was put on each of the 18 local branches that hold OH-514's patch. It goes on without a conflict on all of them, and each passes what it passed before and the two new tests. These are the ones kept:

| commit | on | `test_circuit.py` |
|---|---|---|
| `oh-521-owner` d3100977 | `oh-523-owner` c035824c | 114 passed |
| `oh-521-over-514` a926bab7 | `oh-514-owner` a07c222f | 101 passed |
| `oh-521-over-471` 80fe810a | `oh-523-over-471` 40d82d63 | 141 passed |
| `oh-521-over-522` d8289977 | `oh-522-over-514-over-500-over-491` bbb27d60 | 122 passed |

The branches for OH-481, OH-491, OH-492, OH-493, OH-504 and OH-510 do not hold OH-514 yet. They have the same six comparisons and no others.

All of `tests/webui` on `oh-521-owner`: 1,050 passed, 297 skipped, 4 expected failures, none failed. Its base gives the same without the two new tests. `ruff` finds two things in the test file, both there before.

The ten patches it stands on (OH-474, OH-483, OH-482, OH-488, OH-486, OH-500, OH-514, OH-516, OH-515 and OH-523) were put on origin/master at 39f8918e in that order, without a conflict. This ticket's patch, taken out of this file, applies on top, and `test_circuit.py` gives 114 passed.

An opus reviewer who did not write it approved d3100977. It had first asked for a test that fails when `atLeast`'s own comparison is put back, which is the 20.5 mA one. It left one thing as it was: from 0.1 to about 0.9 microamps past 40 mA the text still reads "at least 40 mA, past the 40 mA", since three decimals of a milliamp is where the digits stop.

## To land it

1. Put it on after OH-514, whose `atLeast` it changes. OH-516, OH-515 and OH-523 may be on before it or not.
2. Claim webui/static/circuit.js and tests/webui/test_circuit.py, and cherry-pick the branch above that fits, or apply the patch below.
3. Run `grep -nE 'amps (>|<=) .*Amps' webui/static/circuit.js`. It should find nothing. A comparison another patch has added since goes through `isPast` too.
4. Run `tests/webui`, and set this done.

A test that puts a current exactly at a limit needs a figure that is exact once multiplied by 1000 in floating point. 20.5 mA is; 20.3 mA is not, and passed with `atLeast`'s old comparison put back.

## The patch

On `oh-523-owner`, c035824c. Straight on OH-514's patch it needs `git apply --3way`, or the branch `oh-521-over-514`.

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 720c52ae..7939e78c 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -3014,6 +3014,87 @@ def test_what_a_reversed_led_leaks_does_not_show_in_a_minimum(tmp_path):
         assert re.findall(r"at least ([0-9.]+) mA", one) == ["40", "40"], one
 
 
+def test_a_pin_at_exactly_its_absolute_maximum_is_not_past_it(tmp_path):
+    """An LED straight across pin 13 and GND is exactly 2.8 / 70 = 40 mA, and
+    the note called that past the ATmega328P's 40 mA on the few picoamps the
+    solve leaks, or the nanoamps of each reversed LED beside it (OH-521). It is
+    past the 20 mA rating still, and a pin at exactly that is not. A microamp
+    more is past each."""
+    got = run(tmp_path, """
+        const said = (amps) => [0, 1, 10].map((reversed) => {
+          const seriesOhms = 2.8 / amps - 40;
+          const report = analyse({supply: UNO, pads: PADS,
+            parts: [{...LED, model: {...LED.model, seriesOhms}},
+                    ...Array(reversed).fill(LED)],
+            wires: Array.from({length: reversed + 1}, (_, part) => [
+              {pad: part ? "GND" : "13", part, terminal: "anode"},
+              {pad: part ? "13" : "GND", part, terminal: "cathode"},
+            ]).flat()});
+          return [report.parts[0].warning, report.note].filter(Boolean).join(" ");
+        });
+        console.log(JSON.stringify([0.020, 0.020001, 0.040, 0.040001].map(said)));
+    """)
+    rated, past_rated, most, past_most = got
+    for said in rated:
+        assert said == "", said
+    for said in past_rated:
+        assert "Pin 13 carries at least 20.001 mA, past the 20 mA" in said, said
+    for said in most:
+        assert "Pin 13 carries at least 40 mA, past the 20 mA" in said, said
+        assert "absolute maximum" not in said, said
+    for said in past_most:
+        assert "at least 40.001 mA, past the 20 mA" in said, said
+        assert "past the 40 mA absolute maximum" in said, said
+
+
+def test_a_part_at_exactly_a_limit_is_not_past_it(tmp_path):
+    """The same of a part's own two limits, on a worst-case supply and on a
+    typical one (OH-521). The reversed LED puts the current a nanoamp over 20
+    mA on the Uno and 10 mA on the C3, which is asserted, or this would pass
+    without the allowance. A microamp more is past each. At exactly 20.5 mA
+    of a 20.5 mA maximum it is past its 20 mA rating, and shows it."""
+    got = run(tmp_path, """
+        // Part 1 is the LED with the limits; part 2 leaks into it from `rail`.
+        const beside = (ohms, limits, supply, pads, pin, rail) => {
+          const model = {...LED.model, ratedAmps: undefined, absoluteAmps: undefined, ...limits};
+          return analyse({supply, pads, wires: [
+              {pad: pin, part: 0, terminal: "lead A"},
+              {pad: "j", part: 0, terminal: "lead B"},
+              {pad: "j", part: 1, terminal: "anode"},
+              {pad: "GND", part: 1, terminal: "cathode"},
+              {pad: "j", part: 2, terminal: "anode"},
+              {pad: rail, part: 2, terminal: "cathode"},
+            ], parts: [{...RESISTOR, model: {kind: "resistor", ohms}}, {...LED, model}, LED],
+          }).parts[1];
+        };
+        const uno = (amps, limits) =>
+          beside(2.8 / amps - 70, limits, UNO, PADS, "13", "5V");
+        const c3 = (amps, limits) =>
+          beside(1.1 / amps - 63, limits, C3, XIAO, "D10", "3V3_OUT");
+        const both = (solve, limit, ...names) => names.map((name) =>
+          [limit, limit + 1e-6].map((amps) => solve(amps, {[name]: limit})));
+        console.log(JSON.stringify({
+          uno: both(uno, 0.020, "ratedAmps", "absoluteAmps"),
+          c3: both(c3, 0.010, "ratedAmps", "absoluteAmps"),
+          between: uno(0.0205, {ratedAmps: 0.020, absoluteAmps: 0.0205}),
+        }));
+    """)
+    for limit, pairs in ((0.020, got["uno"]), (0.010, got["c3"])):
+        for exact, over in pairs:
+            assert 1e-10 < exact["amps"] - limit < 1e-8, exact
+            assert exact["drive"] == "lit" and exact["warning"] is None, exact
+            assert over["amps"] - limit == pytest.approx(1e-6, rel=0.01)
+    (_, rated), (_, absolute) = got["uno"]
+    assert "at least 20.001 mA through it, past the 20 mA" in rated["warning"]
+    assert absolute["destroyed"] is True
+    assert "Destroyed: at least 20.001 mA through" in absolute["reason"]
+    (_, rated), (_, absolute) = got["c3"]
+    assert "Typically past the 10 mA this part is rated for" in rated["warning"]
+    assert "Typically past its 10 mA absolute maximum" in absolute["warning"]
+    assert got["between"]["destroyed"] is False
+    assert "at least 20.5 mA through it, past the 20 mA" in got["between"]["warning"]
+
+
 def test_a_typical_figure_and_a_limit_are_still_rounded_to_nearest(tmp_path):
     """Only a minimum is rounded down (OH-514): "about" claims no side, and a
     limit is the datasheet's own number. 1.1 / 62.5 is 17.6 mA."""
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 4060f4c1..e3dc6237 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -169,6 +169,12 @@ export const MICROVOLTS = 1e6;
 //: keeps an off diode from disconnecting a node entirely.
 export const OFF_OHMS = 1e9;
 
+//: The most `OFF_OHMS` and `GMIN` are taken to add to a solved current, in
+//: amps (OH-521): a reversed LED on 5 V leaks 5 nA, so twenty on one node. A
+//: current is past a limit only by more than this, and "at least" allows for
+//: it when it rounds down (OH-514).
+const LEAKED_AMPS = 1e-7;
+
 //: How many times the diode states may flip before this gives up. A
 //: piecewise-linear network settles in about as many passes as it has diodes;
 //: forty is far past that and short of a hang.
@@ -449,21 +455,28 @@ export function milliamps(amps) {
  * past the 20 mA".
  *
  * A diode that is off still leaks a few nanoamps (`OFF_OHMS`), which lands an
- * exact 40 mA a little to either side. The ten-thousandth of a milliamp added
- * here is over that, so it reads 40 and not 39, and three decimals is where
- * the digits stop, so it does not read 40.000001 either.
+ * exact 40 mA a little to either side. `LEAKED_AMPS` is over that, so it reads
+ * 40 and not 39, and three decimals is where the digits stop, so it does not
+ * read 40.000001 either.
  */
 function atLeast(amps, limits) {
   const mA = amps * 1000;
   const past = Math.max(0, ...[limits.ratedAmps, limits.absoluteAmps]
-    .filter((limit) => amps > limit)) * 1000;
-  const down = (digits) => Math.floor((mA + 1e-4) * 10 ** digits) / 10 ** digits;
+    .filter((limit) => isPast(amps, limit))) * 1000;
+  const down = (digits) =>
+    Math.floor((mA + LEAKED_AMPS * 1000) * 10 ** digits) / 10 ** digits;
   const usual = mA >= 10 ? 0 : mA >= 1 ? 1 : 2;
   const digits = [0, 1, 2, 3].slice(usual)
     .find((count) => down(count) > past) ?? usual;
   return `at least ${down(digits).toFixed(digits)} mA`;
 }
 
+/** Whether a current is past a limit by more than the solve can leak (OH-521).
+ *  A limit nobody states is never passed. */
+function isPast(amps, limit) {
+  return limit > 0 && amps > limit + LEAKED_AMPS;
+}
+
 /**
  * What every part on the bench is doing, and why.
  *
@@ -1273,10 +1286,10 @@ function groundOf(wiring, pads) {
  */
 function typicallyPast(amps, model, supply) {
   const past = [];
-  if (model?.ratedAmps && amps > model.ratedAmps) {
+  if (isPast(amps, model?.ratedAmps)) {
     past.push(`the ${milliamps(model.ratedAmps)} this part is rated for`);
   }
-  if (model?.absoluteAmps && amps > model.absoluteAmps) {
+  if (isPast(amps, model?.absoluteAmps)) {
     past.push(`its ${milliamps(model.absoluteAmps)} absolute maximum`);
   }
   if (!past.length) return null;
@@ -1304,7 +1317,7 @@ function typicallyPast(amps, model, supply) {
  */
 function warn(amps, supply, model, pin) {
   const said = [];
-  if (model?.ratedAmps && amps > model.ratedAmps) {
+  if (isPast(amps, model?.ratedAmps)) {
     said.push(`No current limiting: ${atLeast(amps, model)} through it, ` +
               `past the ${milliamps(model.ratedAmps)} this part is rated for.`);
   }
@@ -1327,10 +1340,10 @@ function warn(amps, supply, model, pin) {
  */
 function pinSentence(name, amps, supply) {
   const over = [];
-  if (supply.ratedAmps && amps > supply.ratedAmps) {
+  if (isPast(amps, supply.ratedAmps)) {
     over.push(`the ${milliamps(supply.ratedAmps)} this board rates a pin for`);
   }
-  if (supply.absoluteAmps && amps > supply.absoluteAmps) {
+  if (isPast(amps, supply.absoluteAmps)) {
     over.push(`the ${milliamps(supply.absoluteAmps)} absolute maximum in the ` +
               `${supply.chip}'s datasheet, which is permanent`);
   }
@@ -1355,7 +1368,7 @@ function pinSentence(name, amps, supply) {
  * of both.
  */
 function destroys(amps, model) {
-  if (!model?.absoluteAmps || amps <= model.absoluteAmps) return null;
+  if (!isPast(amps, model?.absoluteAmps)) return null;
   return `Destroyed: ${atLeast(amps, model)} through a part whose absolute ` +
          `maximum is ${milliamps(model.absoluteAmps)}. Past an absolute ` +
          `maximum is permanent, so it stays destroyed until it is taken off ` +
```

**Note 2026-12-25:** Waits for OH-161 to give back its files, and goes on after OH-474, OH-483, OH-482, OH-488, OH-486, OH-500 and OH-514; it was tested after OH-516, OH-515 and OH-523 as well. The local branches are `oh-521-owner` at d3100977 (on `oh-523-owner`), `oh-521-over-514` at a926bab7 (on `oh-514-owner`), `oh-521-over-471` at 80fe810a (on `oh-523-over-471`) and `oh-521-over-522` at d8289977 (on `oh-522-over-514-over-500-over-491`). Files: webui/static/circuit.js and tests/webui/test_circuit.py.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-474 to be done, OH-482 to be done, OH-483 to be done, OH-486 to be done, OH-488 to be done, OH-500 to be done, OH-514 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
