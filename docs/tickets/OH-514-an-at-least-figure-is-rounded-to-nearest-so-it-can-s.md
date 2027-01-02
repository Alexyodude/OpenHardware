---
id: OH-514
title: An at-least figure is rounded to nearest, so it can say more than the minimum
status: blocked
priority: P2
owner: worker/oh-514
created: '2026-12-25'
---

Found while fixing OH-500, and measured on that change. `milliamps` in `webui/static/circuit.js` rounds to the nearest figure, and the sentences that say "at least" print what it returns. So the figure can be more than the minimum it stands for.

One LED on pin 13 with 89 ohms to GND, on the Uno: the solve gives 17.610 mA and the LED is told "at least 18 mA through it". OH-482 had the same: "at least 38 mA" of 37.6.

A figure said as a minimum should be rounded down, in the part reason, the warnings, the destroyed sentence and the pin sentence. A typical figure ("about") is right as it is. Rounding down can also make a figure read as its limit: 20.4 mA is past 20 and would be told "at least 20 mA, past the 20 mA", so one more digit may be needed there.

The files are `webui/static/circuit.js` and `tests/webui/test_circuit.py`. OH-161
claims both, so this ticket does not. Wait for OH-161 and the circuit.js queue that OH-500 names.

## Milestones

- [x] No sentence that says "at least" prints a figure above the current it stands for: the 17.610 mA LED is told 17 and not 18, in a test in tests/webui/test_circuit.py that fails on the code before
- [x] A minimum past a limit never prints as the limit itself: 20.4 mA against 20 mA keeps the digit that shows it is past, in a test that fails with plain rounding down
- [x] A typical figure ("about") and a limit's own figure print as they did, in a test
- [x] Every test already in tests/webui/test_circuit.py passes, but for figures this change corrects, each named here
- [x] The change applies over the circuit.js patches waiting before it, failing nothing there but figures of the same kind
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master and its tests pass from it

## Where it stands, 2026-12-25

**The fix is written, reviewed and tested, and is not on master.** It is the patch below. OH-161 claims `webui/static/circuit.js` and `tests/webui/test_circuit.py`, so this ticket is `blocked` and claims nothing. It goes on after OH-500.

### What it does

- **A minimum is rounded down.** `atLeast` now writes every "at least" figure: the part's reason, its warning, the "destroyed" sentence and the pin's. The LED behind 89 ohm, at 17.610 mA, is told 17.
- **A current past a limit does not read as that limit.** It gets the fewest digits that show it is past, up to three decimals: 20.4 mA is told "at least 20.4 mA, past the 20 mA". One less than 0.001 mA past still reads as the limit.
- **A diode that is off leaks a few nanoamps**, which puts an exact 40 mA a hair to either side. `atLeast` adds 0.0001 mA before it rounds, so that still reads 40. A figure can therefore be over its current by up to 0.0001 mA.
- **What does not change:** "about" figures, the limits' own figures, and which sentences are given.

### Figures it corrects in tests already there

| Test | Was | Is | Solved |
|---|---|---|---|
| `test_the_warning_measures_a_pin_by_the_pins_own_current` | 51 | 50 | 50.909 |
| `test_resistors_inside_their_own_ratings_still_overload_the_pin` | 43 | 42 | 42.735 |
| `test_a_potentiometer_across_the_supply_conducts_through_both_halves` | 0.91 | 0.90 | 0.90909 |
| `test_a_driven_wiper_splits_between_the_two_halves` | 1.8 | 1.7 | 1.7668 |

Two comments that said "at least 9.7 mA" of 9.655 now say 9.6. One of them is in `tools/import_3d_model.py`, which no ticket claims.

### What was run

- **tests/webui/test_circuit.py:** 99 pass. Against the code before, six fail: the two new tests on rounding and the four figures above. Each of 17 mutations of the new lines fails a test, plain rounding down among them.
- **2,000,000 random currents** against the Uno's limits: none was told a figure over it by more than the 0.0001 mA, and none more than 0.001 mA past a limit read as that limit.
- **An opus reviewer** who did not write the change sent the first version back, because one reversed LED made an exact 40 mA read "39" and "40.000001". It approved the version here, and the six branches over OH-500's named below.
- **Every suite** passes with the change, with skips for corpora and toolchains this machine lacks. The avr, i8086, cortexm0, riscv32 and rv32 suites ran on the first version, which differs only in `atLeast`, tests and comments.
- **Checkers:** licences, deltas, banned symbols, board claims and facts pass. Layering, board contract and part schemas were skipped, because there is no PICSimLab source here.

### Over the waiting patches

`test_circuit.py` passes over all of OH-500's branches: 107 over OH-500, 108 with OH-486, 132 with OH-471, 134 with both, 110 with OH-491, and 135 with OH-491 and OH-471. It also passes over the branches of OH-444, OH-460, OH-474, OH-476, OH-481, OH-488, OH-491, OH-492 and OH-493.

- **One conflict**, the lit part's reason. Over OH-500 its last line becomes `` : `${atLeast(least, model)} through it`; ``. Over OH-471 keep `entry.reason = carrying(amps, index, names);`, and the last line of `carrying` becomes `` : `${atLeast(amps, bench.parts[index].model)} through it`; ``. **Keeping only the older text there rounds to nearest again.** No `at least ${milliamps(` may be left in the file.
- **Figures of the same kind in those patches' tests:** "Pin 12 carries at least 75 mA" to 74 (OH-482), "Pin 13 carries at least 51 mA" to 50 (OH-488), "Pin 13 carries at least 22 mA" to 21 (OH-500), and "at least 0.06 mA" to 0.05 (OH-471). Without OH-500, OH-482's "Pin 13 carries at least 38 mA" is 37.

### Found on the way

- **OH-521** is filed: a pin at exactly its absolute maximum can be told it is past it, by that same leakage. It happens without this change.

### To land it

1. Land OH-474, OH-483, OH-482, OH-488 and OH-500, by the steps in their tickets. This does not need them, but going first would make each of them conflict.
2. Check that OH-161 no longer claims the two files, then `python tools/tickets.py set OH-514 --touch webui/static/circuit.js tests/webui/test_circuit.py tools/import_3d_model.py`.
3. Cherry-pick the last commit of the local branch for what is there: `oh-514-over-500`, `oh-514-over-500-over-486`, `oh-514-over-500-over-471`, `oh-514-over-500-over-486-over-471`, `oh-514-over-500-over-491` or `oh-514-over-500-over-491-over-471`. The conflict and the figures are settled in each.
4. **If those branches are gone**, take the patch out of this file, `git apply --3way` it, and settle the conflict and the figures as above.
5. Run the suites and `python tools/checkall.py`.

## The patch

This is for origin/master at 76130682 without the queue, the same as the local branch `oh-514-owner`.

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 2788eeef..e75a263d 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -35,6 +35,7 @@
 
 import json
 import pathlib
+import re
 import shutil
 import subprocess
 import textwrap
@@ -90,7 +91,7 @@ JS_NAME = {
 #: file rests on. Every resistance the solver is handed is a worst corner, so
 #: every current it computes is a lower bound and the page may warn but never
 #: reassure. A real 220 Ω ±5% part may be 209 Ω, and 209 passes MORE current
-#: than 220 — so a bench modelled at 220 would print "at least 9.7 mA" about a
+#: than 220 — so a bench modelled at 220 would print "at least 9.6 mA" about a
 #: circuit that can carry 10.0. 231 is the top of the band.
 #:
 #: **No `ratedAmps` and no `absoluteAmps`, deliberately.** A resistor's limit is
@@ -729,7 +730,7 @@ def test_the_warning_measures_a_pin_by_the_pins_own_current(tmp_path):
                                     warning: report.parts[0].warning}));
     """)
     assert got["one"] < UNO["absoluteAmps"]
-    assert "Pin 13 carries at least 51 mA" in got["warning"]
+    assert "Pin 13 carries at least 50 mA" in got["warning"]
     assert "40 mA absolute maximum" in got["warning"]
 
 
@@ -1323,7 +1324,7 @@ def test_resistors_inside_their_own_ratings_still_overload_the_pin(tmp_path):
     for part in got:
         assert part["amps"] == pytest.approx(5.0 / (40 + 231 / 3) / 3, rel=1e-9)
         assert "this part is rated for" not in part["warning"]
-        assert "Pin 13 carries at least 43 mA" in part["warning"]
+        assert "Pin 13 carries at least 42 mA" in part["warning"]
         assert "40 mA absolute maximum" in part["warning"]
 
 
@@ -1631,7 +1632,7 @@ def test_a_potentiometer_across_the_supply_conducts_through_both_halves(tmp_path
     # a floating node the solver keeps invertible with GMIN, and that
     # leakage lands in the tenth digit.
     assert got["part"]["amps"] == pytest.approx(5 / 5500, rel=1e-6)
-    assert "at least 0.91 mA" in got["part"]["reason"]
+    assert "at least 0.90 mA" in got["part"]["reason"]
 
 
 def test_a_driven_wiper_splits_between_the_two_halves(tmp_path):
@@ -1650,7 +1651,7 @@ def test_a_driven_wiper_splits_between_the_two_halves(tmp_path):
     assert got["part"]["drive"] == "lit"
     assert got["part"]["amps"] == pytest.approx((5 * 1375 / 1415) / 2750,
                                                 rel=1e-6)
-    assert "at least 1.8 mA" in got["part"]["reason"]
+    assert "at least 1.7 mA" in got["part"]["reason"]
     assert got["part"]["warning"] is None
     assert got["note"] is None
 
@@ -2104,6 +2105,112 @@ def test_a_current_through_a_typical_pin_is_said_as_typical_and_nothing_is_decla
     assert got["rated"] is None, got["rated"]
 
 
+#: `behind(ohms)`: what is said of an LED behind that resistor from pin 13 to
+#: GND, and the current it was said of (OH-514).
+LED_BEHIND = """
+    const behind = (ohms) => {
+      const report = analyse({supply: UNO, pads: PADS, wires: [
+          {pad: "13", part: 0, terminal: "lead A"},
+          {pad: "j", part: 0, terminal: "lead B"},
+          {pad: "j", part: 1, terminal: "anode"},
+          {pad: "GND", part: 1, terminal: "cathode"},
+        ], parts: [{...RESISTOR, model: {kind: "resistor", ohms}}, LED]});
+      const led = report.parts[1];
+      return {mA: led.amps * 1000, reason: led.reason,
+              said: [led.reason, led.warning, report.parts[0].warning,
+                     report.note].filter(Boolean).join(" ")};
+    };
+"""
+
+
+def test_a_minimum_is_never_said_as_more_than_was_solved(tmp_path):
+    """**"At least" is rounded down** (OH-514). An LED behind 89 ohm is
+    2.8 / 159 = 17.61 mA, and it was told "at least 18 mA through it", which
+    the solve does not support. Then every resistance from 1 to 2,000 ohm,
+    which reaches the part's reason, its warning, the destroyed sentence and
+    the pin's: no figure is over the current by more than the leakage
+    `atLeast` allows for, and none is a tenth under it."""
+    got = run(tmp_path, LED_BEHIND + """
+        const all = [];
+        for (let ohms = 1; ohms <= 2000; ohms += 1) all.push(behind(ohms));
+        console.log(JSON.stringify(all));
+    """)
+    assert got[88]["mA"] == pytest.approx(17.610, abs=1e-3)
+    assert got[88]["reason"] == "at least 17 mA through it"
+    kinds = ("Destroyed: at least", "No current limiting: at least",
+             "carries at least")
+    for kind in kinds:
+        assert any(kind in one["said"] for one in got), kind
+    for one in got:
+        figures = re.findall(r"at least ([0-9.]+) mA", one["said"])
+        assert figures, one
+        for figure in map(float, figures):
+            assert 0.9 * one["mA"] < figure <= one["mA"] + 1e-4, one
+
+
+def test_a_minimum_past_a_limit_does_not_read_as_the_limit(tmp_path):
+    """Rounded down, 20.4 mA is "at least 20 mA, past the 20 mA" (OH-514), so
+    a current past a limit gets the digits that show it, in the LED's two
+    sentences and in its pin's. A current short of the limit needs none."""
+    got = run(tmp_path, LED_BEHIND + """
+        console.log(JSON.stringify({
+          rated: behind(67.2), hair: behind(69.99), destroyed: behind(23),
+          under: behind(70.5),
+          all: Array.from({length: 690}, (_, i) => behind(1.05 + i / 10)),
+        }));
+    """)
+    assert got["rated"]["reason"] == "at least 20.4 mA through it"
+    assert "at least 20.4 mA through it, past the 20 mA" in got["rated"]["said"]
+    assert "Pin 13 carries at least 20.4 mA, past the 20 mA" in got["rated"]["said"]
+    assert "at least 20.001 mA through it, past" in got["hair"]["said"]
+    assert "Destroyed: at least 30.1 mA through" in got["destroyed"]["said"]
+    assert got["under"]["said"] == "at least 19 mA through it"
+    past = 0
+    for one in got["all"]:
+        for claim in one["said"].split("at least ")[1:]:
+            figure, *limits = map(float, re.findall(r"([0-9.]+) mA", claim))
+            assert all(figure > limit for limit in limits), one
+            past += len(limits)
+    assert past > 1000, past
+
+
+def test_what_a_reversed_led_leaks_does_not_show_in_a_minimum(tmp_path):
+    """An LED straight across pin 13 and GND is exactly 2.8 / 70 = 40 mA. Each
+    LED beside it the wrong way round leaks a few nanoamps, so the solve lands
+    just under 40 for the LED and just over for the pin (OH-514). Neither is
+    39, and neither is 40.000001."""
+    got = run(tmp_path, """
+        const said = [0, 1, 2, 10].map((reversed) => {
+          const report = analyse({supply: UNO, pads: PADS,
+            parts: Array(reversed + 1).fill(LED),
+            wires: Array.from({length: reversed + 1}, (_, part) => [
+              {pad: part ? "GND" : "13", part, terminal: "anode"},
+              {pad: part ? "13" : "GND", part, terminal: "cathode"},
+            ]).flat()});
+          return [report.parts[0].reason, report.note].join(" ");
+        });
+        console.log(JSON.stringify(said));
+    """)
+    for one in got:
+        assert re.findall(r"at least ([0-9.]+) mA", one) == ["40", "40"], one
+
+
+def test_a_typical_figure_and_a_limit_are_still_rounded_to_nearest(tmp_path):
+    """Only a minimum is rounded down (OH-514): "about" claims no side, and a
+    limit is the datasheet's own number. 1.1 / 62.5 is 17.6 mA."""
+    got = run(tmp_path, """
+        const led = {...LED, model: {...LED.model, ratedAmps: 0.0126}};
+        const report = analyse({supply: {...C3, sourceOhms: 32.5}, pads: XIAO,
+                                parts: [led], wires: [
+          {pad: "D10", part: 0, terminal: "anode"},
+          {pad: "GND", part: 0, terminal: "cathode"},
+        ]});
+        console.log(JSON.stringify(report.parts[0]));
+    """)
+    assert got["reason"].startswith("about 18 mA through it"), got
+    assert "past the 13 mA this part is rated for: about 18 mA" in got["warning"], got
+
+
 def test_a_supply_states_input_levels_exactly_where_its_board_reads_input():
     """**The two halves of one join.** A board whose description reads input
     (`drive_pins`) and whose supply states no input levels -- or which has
diff --git a/tools/import_3d_model.py b/tools/import_3d_model.py
index aa816a87..abba1a88 100644
--- a/tools/import_3d_model.py
+++ b/tools/import_3d_model.py
@@ -2254,7 +2254,7 @@ LED_ELECTRICAL = Electrical(
 #: right about it under any reading. A resistor entered at its nominal value
 #: would break that with the very part added to make the page usable: a real
 #: 220 ohm +-5% part may be 209 ohm, 209 passes MORE current than 220, and
-#: "at least 9.7 mA" would then have been false. 231 is the top of the band, so
+#: "at least 9.6 mA" would then have been false. 231 is the top of the band, so
 #: the current through it is the least this part can pass.
 #:
 #: **The label says 220 ohm and the mesh says nothing at all**, which is the
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 6452f38a..2e416d8e 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -396,6 +396,30 @@ export function milliamps(amps) {
   return `${mA.toFixed(2)} mA`;
 }
 
+/**
+ * How a minimum current reads in a sentence: rounded DOWN, because "at least
+ * 18 mA" of 17.6 claims more than was solved (OH-514).
+ *
+ * `limits` is the part's model or the board's supply. A current past one of
+ * its limits gets the digits that show it, so 20.4 mA is not "at least 20 mA,
+ * past the 20 mA".
+ *
+ * A diode that is off still leaks a few nanoamps (`OFF_OHMS`), which lands an
+ * exact 40 mA a little to either side. The ten-thousandth of a milliamp added
+ * here is over that, so it reads 40 and not 39, and three decimals is where
+ * the digits stop, so it does not read 40.000001 either.
+ */
+function atLeast(amps, limits) {
+  const mA = amps * 1000;
+  const past = Math.max(0, ...[limits.ratedAmps, limits.absoluteAmps]
+    .filter((limit) => amps > limit)) * 1000;
+  const down = (digits) => Math.floor((mA + 1e-4) * 10 ** digits) / 10 ** digits;
+  const usual = mA >= 10 ? 0 : mA >= 1 ? 1 : 2;
+  const digits = [0, 1, 2, 3].slice(usual)
+    .find((count) => down(count) > past) ?? usual;
+  return `at least ${down(digits).toFixed(digits)} mA`;
+}
+
 /**
  * What every part on the bench is doing, and why.
  *
@@ -787,7 +811,7 @@ export function analyse(bench) {
       : rough
         ? `about ${milliamps(amps)} through it, at the ${supply.chip}'s ` +
           `typical drive -- not a bound`
-        : `at least ${milliamps(amps)} through it`;
+        : `${atLeast(amps, model)} through it`;
     // The busiest driven pin this part reaches. One part can touch two of
     // them -- an LED from a high pad to a low one -- and the one that is
     // closest to its limit is the one worth naming.
@@ -1115,7 +1139,7 @@ function typicallyPast(amps, model, supply) {
 function warn(amps, supply, model, pin) {
   const said = [];
   if (model?.ratedAmps && amps > model.ratedAmps) {
-    said.push(`No current limiting: at least ${milliamps(amps)} through it, ` +
+    said.push(`No current limiting: ${atLeast(amps, model)} through it, ` +
               `past the ${milliamps(model.ratedAmps)} this part is rated for.`);
   }
   // **The PIN is measured by the pin's own current**, which is the sum of
@@ -1145,7 +1169,7 @@ function pinSentence(name, amps, supply) {
               `${supply.chip}'s datasheet, which is permanent`);
   }
   if (!over.length) return null;
-  return `Pin ${name} carries at least ${milliamps(amps)}, past ` +
+  return `Pin ${name} carries ${atLeast(amps, supply)}, past ` +
          `${over.join(" and past ")}.`;
 }
 
@@ -1165,7 +1189,7 @@ function pinSentence(name, amps, supply) {
  */
 function destroys(amps, model) {
   if (!model?.absoluteAmps || amps <= model.absoluteAmps) return null;
-  return `Destroyed: at least ${milliamps(amps)} through a part whose absolute ` +
+  return `Destroyed: ${atLeast(amps, model)} through a part whose absolute ` +
          `maximum is ${milliamps(model.absoluteAmps)}. Past an absolute ` +
          `maximum is permanent, so it stays destroyed until it is taken off ` +
          `the bench.`;
```

**Note 2026-12-25:** Waits for OH-161 to give back webui/static/circuit.js and tests/webui/test_circuit.py, and goes on after OH-474, OH-483, OH-482, OH-488 and OH-500. The local branches are oh-514-owner at a07c222f (origin/master without the queue) and, over OH-500, oh-514-over-500 at 50896b59, oh-514-over-500-over-486 at 4adaee40, oh-514-over-500-over-471 at 24cd2b3c, oh-514-over-500-over-486-over-471 at 484b914b, oh-514-over-500-over-491 at e7eda42f and oh-514-over-500-over-491-over-471 at 8cfee0a7. It also changes one comment in tools/import_3d_model.py.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-474 to be done, OH-483 to be done, OH-482 to be done, OH-488 to be done, OH-500 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
