---
id: OH-515
title: A lit part beside another is told at least a current that the other's real
  drop could lower
status: blocked
priority: P2
owner: worker/oh-515
created: '2026-12-25'
---

Found while fixing OH-500, which does the same for a second driven pin, and measured on that change. The parts on a bench are solved at the end of their class values that leaves the least current: an LED at 2.2 V and 30 ohms, the top of the bands `LED_ELECTRICAL` in `tools/import_3d_model.py` cites. That is the least for the part itself. For a part beside it, sharing a pin or a resistor, it is the most: the neighbour could take more.

Two LEDs from pin 13 to GND on the Uno, both high end: each is told "at least 25 mA through it", with a warning past the 20 mA rating. With one of them at the low end of the same cited bands, 1.8 V and 10 ohms, the other carries 6.3 mA. Pin 13 itself carries more, 65 mA against 51, so its sentence holds.

The current of a part is a minimum only where every other lit part that can take from it is at its lowest drop and resistance. `leastAmps` in `webui/static/circuit.js`, added by OH-500, already solves the bench again with other pins at their strongest and finds which way each moves a node; the same question asked of the other diodes may be enough. The low end of each band has to reach `circuit.js` first, and `LED_ELECTRICAL` has it only in prose.

The files are `webui/static/circuit.js`, `tests/webui/test_circuit.py` and
`tools/import_3d_model.py`. OH-161 claims the first two, so this ticket claims
none. Wait for OH-161 and the circuit.js queue that OH-500 names.

## Milestones

- [x] `analyse` given two bare LEDs from pin 13 to GND on the Uno supply tells neither "at least 25 mA" nor that it is past its 20 mA rating, gives each at most the 6.3 mA that is left with the other at 1.8 V and 10 ohms, and keeps pin 13's own sentence, in a test in tests/webui/test_circuit.py that fails on the code before
- [x] The low ends of the LED's two bands are cited in `LED_ELECTRICAL` and reach `circuit.js` through `parts.js`, held by the tests that already hold the other numbers, and a part whose model states no low end takes from its neighbours as if it had none
- [x] On random benches, checked by a separate solver over the diodes' bands and the pins' strengths, no current given for a part is above the least found, with the count from before the change beside it
- [x] The change applies over the patches it stands on (OH-474, OH-483, OH-482, OH-488, OH-486, OH-500, OH-514, OH-516), and fails nothing on the others waiting for the same files that they do not already fail
- [x] Every test suite and every row of `python tools/checkall.py` passes with the change, or fails only where its base does
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after the patches it stands on and its tests pass from it

## Where it stands, 2026-12-25

**The fix is written, reviewed and tested, and is not on master.** It is the patch below, and it goes on after OH-474, OH-483, OH-482, OH-488, OH-486, OH-500, OH-514 and OH-516. OH-161 claims three of its four files, so this ticket is `blocked` and claims nothing.

### What it does

- **The bench above:** each of the two LEDs is told "at least 6.3 mA through it", with no word about its 20 mA rating. Pin 13 keeps its sentence, "at least 50 mA".
- **How:** `leastAmps` already solves the bench again with the other pins at their strongest (OH-500). It now also takes every other diode that could leave the part, or the pin, with less, and puts that diode at the bottom of its bands.
- **Where no figure is given:** when another diode could leave the part either more or less, the part is told "conducting, but another pin or part could leave it less than was solved, so no current is claimed".
- **The low ends:** `LED_ELECTRICAL` cites 1.8 V and 10 ohm, and `parts.js` passes them on. Taking 1.8 V as the knee that the 10 ohm adds to is a judgement, and the citation says so.
- **A model that states no low ends** is taken to drop nothing, so it may take everything from the part beside it.
- **A pin whose drive is only typical** (the ESP32 boards) may also be weaker than it was solved. Where that leaves less, it is solved again at next to no drive. This is the rule OH-523 needs: its 30 ohm LED goes from "at least 26 mA" to 16, and its 15 ohm LED from "Destroyed: at least 44 mA" to 27, not destroyed. What is left of OH-523 is its own test.

**Import the models again after landing** (`python tools/import_3d_model.py --all`). The meshes are not in git, and one made before this change carries no low ends. Until then an LED from such a mesh counts as dropping nothing, and a part beside it is given no current.

### Figures it changes in tests already there

| Test | Was | Is |
|---|---|---|
| `test_three_parts_inside_their_ratings_can_still_overload_the_pin` | 18.7 mA for each LED | no current claimed; the pin's sentence stays |
| `test_a_part_with_no_model_leaves_no_minimum_it_could_lower` | "at least 25 mA" and a warning | "at least 6.3 mA" |
| `test_a_part_reached_only_by_a_part_wire_is_wired` | 11.57 mA in the resistor | 8.91 |

`test_a_part_over_its_rating_and_inside_its_absolute_maximum_is_warned` used the ticket's two LEDs to get a true "at least 25 mA". It now uses one LED from a high pin to a low one.

### What was run

- **The three test files it touches:** 302 pass, 26 skipped. Against the code before, five of them fail: the three in the table and the two new tests.
- **25 mutations** of the new lines: each fails a test.
- **8,000 random 5 V benches**, checked by a separate solver over the diodes' bands and the pins' strengths:

| False claims | Before | After |
|---|---|---|
| A part's current | 432 | 0 |
| A pin's current | 239 | 0 |
| A warning | 19 | 0 |
| "Destroyed" | 16 | 0 |

- **Other supplies:** 3.3 V, and models with no low ends, 3,000 benches each: none false. 7,500 with weaker typical pins: two false before, none after.
- **What it costs:** in those 8,000 benches, 591 parts lose a current they were given, against 540 before, and 645 pins against 483. These are claims that were true but that the solver can no longer prove.
- **An opus reviewer** who did not write the change approved it and the three branches below. Its own fuzz found nothing false. It found that an earlier version gave up true claims on typical pins, and that no test held a high one; both are fixed.
- **`python tools/checkall.py`:** exits 0 on `04f0ca24`, the whole test suite included. Three of its twelve rows are SKIPPED for want of a PICSimLab source checkout: layering, the board contract and part schemas.
- **Not run:** the page was not looked at in a browser.

### Over the waiting patches

The three test files pass over OH-471 (330), over OH-471 and OH-491 (329), and over OH-476, OH-481 and OH-493 (336). An earlier version of this change, before the rule for typical pins, also went on without conflict with OH-476, OH-492, OH-504 and OH-517. `test_circuit.py` passed with each but OH-492, where `test_a_device_an_unknown_pad_reaches_through_a_diode_that_is_off_is_not_stated` fails without this change too. OH-444, OH-459 and OH-460 were not tried.

- **Over OH-471, OH-491 and OH-493** the lit part's reason conflicts. Keep `const least = stated(); entry.amps = least; entry.reason = carrying(...)`, have `stated` pass `busiest.id` as the last argument of `leastAmps`, and put the new "another pin or part" sentence in `carrying`.
- **`oh-515-over-491` and `oh-515-over-493` do not have OH-514 under them.** Once it is there, no `at least ${milliamps(` may be left, the typical pin's figure is 29 and not 30, the idle pin's is 50 and not 51, and OH-491's "at least 60 mA" is 59.
- **Over OH-491** two of its own tests change: `shared` says 60 and not 72, and `test_a_destroyed_part_does_not_destroy_the_one_beside_it` needs a smaller first LED. The branch has both.

### Found on the way

- **OH-529** is filed: a resistor's or a trimmer's tolerance does to a neighbour what the LED's bands did here, by under 3% on the benches measured.

### To land it

1. Land OH-474, OH-483, OH-482, OH-488, OH-486, OH-500, OH-514 and OH-516, by the steps in their tickets.
2. Check that OH-161 no longer claims the files, then `python tools/tickets.py set OH-515 --touch webui/static/circuit.js tests/webui/test_circuit.py webui/static/parts.js tools/import_3d_model.py`.
3. Cherry-pick the last commit of the local branch for what is there: `oh-515-owner`, `oh-515-over-471`, `oh-515-over-491` or `oh-515-over-493`.
4. **If those branches are gone**, take the patch out of this file, `git apply --3way` it, and settle the lines named above.
5. Run the suites and `python tools/checkall.py`, then import the models again.

## The patch

This is for the tree with those eight patches in, the same as the local branch `oh-515-owner`.

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 27dd3c3c..e727b6fe 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -56,16 +56,18 @@ UNO = {
 
 #: A 5 mm LED as `tools/import_3d_model.py`'s `LED_ELECTRICAL` describes it.
 #:
-#: **`absoluteAmps` is the only one taken at the generous end of its band**, and
-#: the inversion is deliberate: the other two make the computed CURRENT a lower
-#: bound, this makes the LIMIT an upper bound, so "past it" holds under every
-#: reading of both. It is also the only number that can license the word
-#: `damaged`.
+#: **`absoluteAmps` is taken at the generous end of its band**, and the
+#: inversion is deliberate: `forwardVolts` and `seriesOhms` make the computed
+#: CURRENT a lower bound, this makes the LIMIT an upper bound, so "past it"
+#: holds under every reading of both. It is also the only number that can
+#: license the word `damaged`. The two `Low` ends are what the LED can take
+#: from a part beside it (OH-515).
 LED = {
     "label": "5 mm LED", "terminals": ["cathode", "anode"],
     "model": {"kind": "diode", "from": "anode", "to": "cathode",
-              "forwardVolts": 2.2, "seriesOhms": 30.0, "ratedAmps": 0.020,
-              "absoluteAmps": 0.030},
+              "forwardVolts": 2.2, "seriesOhms": 30.0,
+              "forwardVoltsLow": 1.8, "seriesOhmsLow": 10.0,
+              "ratedAmps": 0.020, "absoluteAmps": 0.030},
 }
 
 #: How `webui/static/parts.js` spells each of `LED_ELECTRICAL`'s numbers on the
@@ -76,6 +78,8 @@ LED = {
 JS_NAME = {
     "forward_volts": "forwardVolts",
     "series_ohms": "seriesOhms",
+    "forward_volts_low": "forwardVoltsLow",
+    "series_ohms_low": "seriesOhmsLow",
     "rated_amps": "ratedAmps",
     "absolute_amps": "absoluteAmps",
     "ohms": "ohms",
@@ -504,6 +508,10 @@ def test_two_leds_in_parallel_each_carry_less_than_one_alone(tmp_path):
     solution and would survive a change to every parameter in the file. It is
     also the property that a per-wire model cannot have at all: two independent
     lookups of one pad's level give both LEDs the same brightness for ever.
+
+    The pin's total is read off the pin's own sentence and not summed from the
+    parts: each part's figure is what is left to it with the OTHER at its most
+    (OH-515), and the two cannot both be that at once.
     """
     got = run(tmp_path, """
         const one = analyse({supply: UNO, pads: PADS, parts: [LED], wires: [
@@ -520,6 +528,7 @@ def test_two_leds_in_parallel_each_carry_less_than_one_alone(tmp_path):
           alone: one.parts[0].amps,
           each: two.parts.map((p) => p.amps),
           lit: two.parts.every((p) => p.drive === "lit"),
+          pin: two.parts[0].warning.match(/Pin 13 carries at least (\\d+) mA/)[1] / 1000,
         }));
     """)
     assert got["lit"] is True
@@ -527,7 +536,7 @@ def test_two_leds_in_parallel_each_carry_less_than_one_alone(tmp_path):
     assert abs(got["each"][0] - got["each"][1]) < 1e-12
     # And the pin's total is more than one LED drew but less than twice it,
     # which is what sharing a source resistance means.
-    assert got["alone"] < sum(got["each"]) < 2 * got["alone"]
+    assert got["alone"] < got["pin"] < 2 * got["alone"]
 
 
 def test_the_three_ground_pads_are_one_net(tmp_path):
@@ -760,21 +769,21 @@ def test_shorting_a_supply_to_ground_is_refused_rather_than_solved(tmp_path):
 def test_a_part_over_its_rating_and_inside_its_absolute_maximum_is_warned(tmp_path):
     """**Warned, and not condemned.** The two limits are different claims.
 
-    Two LEDs in parallel across one pin draw 25 mA each: past the 20 mA a 5 mm
-    indicator is sold against, and short of the 30 mA absolute maximum. So they
-    are lit with a sentence, not destroyed, which is what the datasheet
-    supports and is the distinction the whole of `damaged` rests on.
+    One LED from a high pin to a low one draws 24 mA through both: past the
+    20 mA a 5 mm indicator is sold against, and short of the 30 mA absolute
+    maximum. So it is lit with a sentence, not destroyed, which is what the
+    datasheet supports and is the distinction the whole of `damaged` rests on.
+    This used two LEDs on one pin, "at least 25 mA each", until OH-515: a
+    better LED beside it leaves either one 6.3.
 
     Only in that direction: every resistance behind the current is a
     datasheet's worst corner, so it is a lower bound. Over a rating is a fact,
     under one is not a clean bill of health.
     """
     got = run(tmp_path, """
-        const report = analyse({supply: UNO, pads: PADS, parts: [LED, LED], wires: [
+        const report = analyse({supply: UNO, pads: PADS, parts: [LED], wires: [
           {pad: "13", part: 0, terminal: "anode"},
-          {pad: "GND", part: 0, terminal: "cathode"},
-          {pad: "13", part: 1, terminal: "anode"},
-          {pad: "GND", part: 1, terminal: "cathode"},
+          {pad: "12", part: 0, terminal: "cathode"},
         ]});
         console.log(JSON.stringify(report.parts[0]));
     """)
@@ -787,8 +796,8 @@ def test_a_part_over_its_rating_and_inside_its_absolute_maximum_is_warned(tmp_pa
 def test_the_warning_measures_a_pin_by_the_pins_own_current(tmp_path):
     """**A pin carries what everything on it draws, not what one part draws.**
 
-    Two LEDs across pad 13 take 25 mA each and the pad delivers 51 mA. A
-    warning that compared one part's 25 mA against the pin's ratings would say
+    Two like LEDs across pad 13 take 25 mA each and the pad delivers 51 mA. A
+    warning that compared one part's share against the pin's ratings would say
     the pin was inside its absolute maximum when it is past it by a quarter.
     Found while writing the test above, by no assertion that existed.
 
@@ -1191,10 +1200,11 @@ def test_a_destroyed_part_is_not_revived_by_unwiring_it(tmp_path):
 def test_three_parts_inside_their_ratings_can_still_overload_the_pin(tmp_path):
     """**The case that separates the two objects completely.**
 
-    Three LEDs across one pad draw 18.7 mA each -- under the 20 mA a 5 mm
+    Three like LEDs across one pad draw 18.7 mA each -- under the 20 mA a 5 mm
     indicator is sold against, under its 30 mA absolute maximum, so not one of
     them is warned about and not one is destroyed. The pad delivers 56 mA,
-    past everything the ATmega328P publishes.
+    past everything the ATmega328P publishes. No current is given for any of
+    them: two better LEDs beside it leave the third nothing (OH-515).
 
     So the whole warning is about the pin, and it is the case that catches a
     version of `warn` measuring the pin's ratings against a part's current:
@@ -1216,7 +1226,8 @@ def test_three_parts_inside_their_ratings_can_still_overload_the_pin(tmp_path):
     for part in got:
         # Every one of them is inside its own rating, so nothing is said about
         # the parts at all -- the whole sentence is the pin's.
-        assert part["amps"] < LED["model"]["ratedAmps"]
+        assert part["amps"] is None
+        assert "no current is claimed" in part["reason"]
         assert "this part is rated for" not in part["warning"]
         assert "past the 20 mA this board rates a pin for" in part["warning"]
         assert "40 mA absolute maximum" in part["warning"]
@@ -1805,8 +1816,9 @@ def test_a_part_with_no_model_leaves_no_minimum_it_could_lower(tmp_path):
     assert "Pin 13" not in beside["note"], beside
     for case, said in got["idle"].items():
         for warning in said["warnings"][:2]:
-            assert "No current limiting: at least 25 mA" in warning, (case, said)
             assert "Pin 13 carries at least 50 mA" in warning, (case, said)
+        for reason in said["reasons"][:2]:
+            assert reason == "at least 6.3 mA through it", (case, said)
 
 
 def test_a_part_beside_one_with_no_model_is_not_told_why_it_is_off(tmp_path):
@@ -2009,6 +2021,181 @@ def test_a_part_with_no_model_hides_only_what_its_value_could_change(tmp_path):
         assert "any of them" not in said["note"], said
 
 
+def test_a_minimum_holds_when_the_led_beside_it_is_better_than_its_worst(tmp_path):
+    """**A better LED on the same pin leaves the first one less, so "at least"
+    is what it leaves** (OH-515). Two bare LEDs from 13 to GND were each told
+    "at least 25 mA", past the 20 mA they are rated for. That is with both at
+    the top of their bands, 2.2 V and 30 ohms; one at 1.8 V and 10 ohms, the
+    bottom of the same bands, leaves the other 6.3.
+
+    So every bench is solved again with each set of its LEDs at the bottom,
+    and nothing said of a part, or of a pin, may be more than it then carries.
+    `known` is the number each bench must still give, so that saying nothing
+    does not pass."""
+    got = run(tmp_path, """
+        const better = {...LED, model: {...LED.model,
+          forwardVolts: LED.model.forwardVoltsLow, seriesOhms: LED.model.seriesOhmsLow}};
+        const {forwardVoltsLow, seriesOhmsLow, ...bare} = LED.model;
+        const unstated = {...LED, model: bare};
+        const blue = {...LED, model: {...LED.model, forwardVolts: 3.6}};
+        const R = (ohms) => ({...RESISTOR, model: {kind: "resistor", ohms}});
+        const led = (part, from, to) => [{pad: from, part, terminal: "anode"},
+                                         {pad: to, part, terminal: "cathode"}];
+        const r = (part, from, to) => [{pad: from, part, terminal: "lead A"},
+                                       {pad: to, part, terminal: "lead B"}];
+        const say = (parts, wires) => {
+          const report = analyse({supply: UNO, pads: PADS, parts, wires});
+          const said = [report.note, ...report.parts.map((part) => part.warning)].join(" ");
+          return {amps: report.parts.map((part) => part.amps),
+                  reasons: report.parts.map((part) => part.reason),
+                  warnings: report.parts.map((part) => part.warning),
+                  pin: +(said.match(/Pin 13 carries at least ([\\d.]+) mA/)?.[1] ?? 0)};
+        };
+        const benches = {
+          pair: [[LED, LED], [led(0, "13", "GND"), led(1, "13", "GND")]],
+          // Off while both are at the top; at the bottom it takes nearly all.
+          dark: [[LED, blue], [led(0, "13", "GND"), led(1, "13", "GND")]],
+          // In series a better LED leaves the other more, so nothing changes.
+          series: [[LED, LED], [led(0, "5V", "j"), led(1, "j", "GND")]],
+          // Side by side behind one resistor, whose own current only rises.
+          shared: [[LED, LED, R(47)], [r(2, "5V", "j"), led(0, "j", "GND"),
+                                       led(1, "j", "GND")]],
+          // Into the pin's own load, so it is the pin that is left less.
+          into: [[LED, R(47)], [led(0, "5V", "13"), r(1, "13", "GND")]],
+          // The LED feeds both ends of the last resistor: the ohms round it
+          // decide which rises more, so what is left to it is not known.
+          bridge: [[LED, R(1000), R(47), R(10), R(100), R(200)],
+                   [led(0, "5V", "m"), r(1, "m", "j"), r(2, "m", "k"),
+                    r(3, "5V", "j"), r(4, "k", "GND"), r(5, "j", "k")]],
+          // The same the other way up: here it takes from both ends.
+          upturned: [[LED, R(1000), R(47), R(10), R(100), R(200)],
+                     [led(0, "m", "GND"), r(1, "j", "m"), r(2, "k", "m"),
+                      r(3, "j", "GND"), r(4, "5V", "k"), r(5, "k", "j")]],
+          // A rail moves nothing: ground is no way for the LED to reach j.
+          rail: [[LED, R(100), R(100), R(1000), R(100), R(100)],
+                 [led(0, "m", "GND"), r(1, "5V", "m"), r(2, "m", "j"),
+                  r(3, "j", "GND"), r(4, "k", "GND"), r(5, "j", "k")]],
+          // Nor does the LED reach k from its anode through itself.
+          across: [[LED, R(47), R(47), R(100), R(100), R(100)],
+                   [led(0, "m", "n"), r(1, "5V", "m"), r(2, "n", "GND"),
+                    r(3, "m", "j"), r(4, "k", "n"), r(5, "j", "k")]],
+          // Every resistor here shares an end with the LED, and that end is
+          // moved most, whatever way there is round to the other.
+          beside: [[LED, R(100), R(1000), R(100), R(1000)],
+                   [led(0, "m", "n"), r(1, "5V", "m"), r(2, "m", "n"),
+                    r(3, "n", "GND"), r(4, "m", "GND")]],
+          round: [[LED, R(100), R(1000), R(1000), R(1000), R(100)],
+                  [led(0, "m", "n"), r(1, "5V", "m"), r(2, "m", "n"),
+                   r(3, "m", "j"), r(4, "j", "n"), r(5, "n", "GND")]],
+          // Both legs on one row: it joins nothing, so it moves nothing.
+          bypassed: [[LED, R(47), R(1000), R(47), R(10), R(200)],
+                     [led(0, "m", "m"), r(1, "5V", "j"), r(2, "m", "j"),
+                      r(3, "m", "k"), r(4, "k", "GND"), r(5, "j", "k")]],
+        };
+        const cases = {};
+        for (const [name, [parts, wires]] of Object.entries(benches)) {
+          const leds = parts.flatMap((part, at) => (part.model.kind === "diode" ? [at] : []));
+          const said = say(parts, wires.flat());
+          cases[name] = {...said, real: []};
+          for (let set = 1; set < 1 << leds.length; set += 1) {
+            const real = parts.map((part, at) =>
+              (set >> leds.indexOf(at) & 1 && leds.includes(at) ? better : part));
+            // What each carries is solved with no neighbour left to improve.
+            const fixed = real.map((part) => (part.model.kind !== "diode" ? part
+              : {...part, model: {...part.model, forwardVoltsLow: part.model.forwardVolts,
+                                  seriesOhmsLow: part.model.seriesOhms}}));
+            cases[name].real.push(say(fixed, wires.flat()));
+          }
+        }
+        console.log(JSON.stringify({cases,
+          unstated: say([LED, unstated], benches.pair[1].flat()),
+          drained: say([R(100), unstated], [r(0, "13", "GND"), led(1, "13", "GND")].flat())}));
+    """)
+    checked = 0
+    for case, said in got["cases"].items():
+        for real in said["real"]:
+            for claim, carries in zip(said["amps"], real["amps"]):
+                if claim is not None:
+                    assert claim <= (carries or 0) * (1 + 1e-9), (case, said)
+                    checked += 1
+            assert said["pin"] <= (real["pin"] or 20), (case, said)
+    assert checked > 10, got["cases"]
+
+    case = got["cases"]
+    # Hand-worked: V (1/40 + 1/10 + 1/30) = 5/40 + 1.8/10 + 2.2/30, and
+    # (V - 2.2) / 30 is 6.3158 mA.
+    assert case["pair"]["amps"] == pytest.approx([0.0063158] * 2, rel=1e-4)
+    for warning in case["pair"]["warnings"]:
+        assert "this part is rated for" not in warning, case["pair"]
+    assert case["pair"]["pin"] == pytest.approx(50.9, abs=1), case["pair"]
+    assert case["dark"]["amps"][0] == pytest.approx(0.0063158, rel=1e-4)
+    # 0.6 V over the two LEDs' 60 ohms, as before.
+    assert case["series"]["amps"] == pytest.approx([0.010] * 2, rel=1e-4)
+    assert case["shared"]["amps"][2] == pytest.approx(2.8 / 62, rel=1e-4)
+    assert case["shared"]["amps"][0] < 0.010, case["shared"]
+    # (5 - V) / 40, where V (1/40 + 1/10 + 1/47) = 5/40 + 3.2/10.
+    assert case["into"]["pin"] == pytest.approx(48.9, abs=1), case["into"]
+    # The LED's own current is only ever more; the last resistor's is not known.
+    for name in ("bridge", "upturned"):
+        assert case[name]["amps"][0] is not None, case[name]
+        assert case[name]["amps"][5] is None, case[name]
+        assert "no current is claimed" in case[name]["reasons"][5], case[name]
+    for name in ("rail", "across", "beside", "round"):
+        assert None not in case[name]["amps"], case[name]
+    assert None not in case["bypassed"]["amps"][1:], case["bypassed"]
+
+    # A model with no low ends is taken to drop nothing, so it may take all of
+    # it; the one beside it states its own.
+    assert got["unstated"]["amps"][0] is None, got["unstated"]
+    assert "no current is claimed" in got["unstated"]["reasons"][0], got["unstated"]
+    assert got["unstated"]["amps"][1] == pytest.approx(0.0063158, rel=1e-4)
+    assert got["drained"]["amps"][0] is None, got["drained"]
+
+
+def test_a_typical_pin_is_taken_at_its_weakest_where_that_leaves_less(tmp_path):
+    """**A pin stated only as typical may be weaker than it was solved, and no
+    "at least" may rest on its drive** (OH-515). LED 0 runs from 5V to a row
+    that reaches pin 13 only through LED 4, which is off until LED 3 is better
+    than its worst. LED 0 was then told "Destroyed: at least 31 mA" on what
+    pin 13 sinks; with nothing sunk there it carries 29.9, inside its 30.
+
+    With pin 13 low on the far side of an LED that no better part turns on,
+    LED 0 carries at least 36 mA whatever the pin does, and that is said. The
+    same upside down, with pin 13 high, leaves it at least 14."""
+    got = run(tmp_path, """
+        const R = (ohms) => ({...RESISTOR, model: {kind: "resistor", ohms}});
+        const supply = {...UNO, volts: 3.3, sourceOhms: 33, sinkOhms: 35.4};
+        const wires = [
+          {pad: "5V", part: 0, terminal: "anode"}, {pad: "c", part: 0, terminal: "cathode"},
+          {pad: "c", part: 1, terminal: "lead A"}, {pad: "GND", part: 1, terminal: "lead B"},
+          {pad: "j", part: 2, terminal: "lead A"}, {pad: "c", part: 2, terminal: "lead B"},
+          {pad: "5V", part: 3, terminal: "anode"}, {pad: "j", part: 3, terminal: "cathode"},
+          {pad: "j", part: 4, terminal: "anode"}, {pad: "13", part: 4, terminal: "cathode"}];
+        const pads = PADS.map((pad) => (pad.name === "13" ? {...pad, state: "low"} : pad));
+        const say = (over) => analyse({supply: {...supply, ...over}, pads, wires,
+          parts: [LED, R(27), R(22), LED, LED]}).parts[0];
+        const off = analyse({supply: {...supply, typical: true}, pads, parts: [LED, R(47), LED],
+          wires: [...wires.slice(0, 4), {pad: "13", part: 2, terminal: "anode"},
+                  {pad: "c", part: 2, terminal: "cathode"}]}).parts[0];
+        const high = analyse({supply: {...supply, typical: true}, pads: PADS,
+          parts: [LED, R(47), LED], wires: [
+            {pad: "c", part: 0, terminal: "anode"}, {pad: "GND", part: 0, terminal: "cathode"},
+            {pad: "3V3", part: 1, terminal: "lead A"}, {pad: "c", part: 1, terminal: "lead B"},
+            {pad: "13", part: 2, terminal: "anode"},
+            {pad: "c", part: 2, terminal: "cathode"}]}).parts[0];
+        console.log(JSON.stringify({worst: say({}), typical: say({typical: true}), off, high}));
+    """)
+    # At a worst case the pin only sinks more than was solved.
+    assert got["worst"]["amps"] == pytest.approx(0.03075, rel=1e-3), got
+    assert got["worst"]["destroyed"] is True, got
+    assert got["typical"]["amps"] == pytest.approx(0.02989, rel=1e-3), got
+    assert got["typical"]["destroyed"] is not True, got
+    assert "at least 29 mA" in got["typical"]["reason"], got
+    assert got["off"]["amps"] == pytest.approx(0.03636, rel=1e-3), got
+    assert got["off"]["destroyed"] is True, got
+    assert got["high"]["amps"] == pytest.approx(0.01429, rel=1e-3), got
+
+
 def test_a_minimum_holds_when_another_pin_is_stronger_than_its_worst(tmp_path):
     """**A stronger second pin leaves the first one less, so "at least" is
     what it leaves** (OH-500). Two bare LEDs on 13 and 10 ohms from 13 to 12,
@@ -2269,11 +2456,11 @@ def test_a_part_reached_only_by_a_part_wire_is_wired(tmp_path):
     assert "not wired" not in resistor["reason"]
     assert resistor["drive"] == "lit"
     # Hand-worked: the LED runs D13 to D12 with the 231 bridged across it by
-    # the two from-wires; s = 0.114978 / 4.20130 A through the pins and the
-    # resistor's share is (5 - 85 s) / 231 = 11.575 mA. The resistor is ONLY
-    # ever a from-end here, which is what makes `wired`'s from-side add
-    # load-bearing.
-    assert resistor["amps"] == pytest.approx(0.0115748, rel=1e-4)
+    # the two from-wires. The least left to the resistor is with the LED at
+    # 1.8 V and 10 ohms (OH-515): v (1/85 + 1/10 + 1/231) = 5/85 + 1.8/10, so
+    # v = 2.0572 V and v / 231 = 8.9055 mA. The resistor is ONLY ever a
+    # from-end here, which is what makes `wired`'s from-side add load-bearing.
+    assert resistor["amps"] == pytest.approx(0.0089055, rel=1e-4)
 
 
 def test_the_junction_note_retires_on_a_bench_that_joined_parts(tmp_path):
diff --git a/tools/import_3d_model.py b/tools/import_3d_model.py
index e35218bc..13eeb2f6 100644
--- a/tools/import_3d_model.py
+++ b/tools/import_3d_model.py
@@ -2173,12 +2173,13 @@ class Electrical:
 #: manufacturer and no order code, so there is no datasheet to read and no
 #: honest way to pretend otherwise.
 #:
-#: So these are **class values for a red indicator LED**, and each is taken at
-#: the end of its range that makes the computed current a LOWER bound rather
-#: than an upper one. That choice is what lets `circuit.js` say "at least
-#: 40 mA, past the 20 mA this board rates a pin for" and be right about it: the
-#: real current is larger still. It is also why nothing may ever say a circuit
-#: is safe -- a lower bound under a rating establishes nothing.
+#: So these are **class values for a red indicator LED**, and each but the two
+#: `_low` ones, which are for the parts beside it, is taken at the end of its
+#: range that makes the computed current a LOWER bound rather than an upper
+#: one. That choice is what lets `circuit.js` say "at least 40 mA, past the 20
+#: mA this board rates a pin for" and be right about it: the real current is
+#: larger still. It is also why nothing may ever say a circuit is safe -- a
+#: lower bound under a rating establishes nothing.
 #:
 #: A specific part number would be strictly better than every line of this and
 #: should replace it. The obvious candidates -- Kingbright's WP7113 series,
@@ -2198,12 +2199,28 @@ LED_ELECTRICAL = Electrical(
             "deliberately, because a larger drop leaves less across the "
             "resistance and so computes less current"
         )),
+        #: The other ends of these two bands. Least current for the part itself
+        #: is most for a part beside it, which is told what is left to it with
+        #: this one at the bottom of both (OH-515).
+        "forward_volts_low": (1.8, (
+            "the bottom of the same 1.8-2.2 V band. What `circuit.js` puts in "
+            "`forward_volts`'s place to find the least that is left to a part "
+            "sharing this one's pin or resistor. Taken as the knee that "
+            "`series_ohms_low` adds to, as the top is, which is a judgement: "
+            "an LED that drops 1.8 V with its rated current already through it "
+            "has a lower knee, and leaves its neighbours less than this does"
+        )),
         "series_ohms": (30.0, (
             "the top of the 10-30 ohm a 5 mm LED's bulk and lead resistance "
             "adds above its knee. Also a class value, also taken at the end "
             "that reduces the computed current. Between them these two make "
             "every number this part contributes a lower bound"
         )),
+        "series_ohms_low": (10.0, (
+            "the bottom of the same 10-30 ohm band, and used with "
+            "`forward_volts_low` for the same reason: together they are the "
+            "most this part is taken to draw from the parts beside it"
+        )),
         "rated_amps": (0.020, (
             "the continuous forward current a 5 mm indicator LED is sold "
             "against. A WARNING and not a death sentence -- see "
@@ -2211,16 +2228,16 @@ LED_ELECTRICAL = Electrical(
             "part is destroyed"
         )),
         #: **This one is taken at the GENEROUS end of its band, and the
-        #: inversion is the point.** The two numbers above are each chosen to
-        #: make the computed CURRENT a lower bound; this is chosen to make the
+        #: inversion is the point.** `forward_volts` and `series_ohms` make
+        #: the computed CURRENT a lower bound; this is chosen to make the
         #: LIMIT an upper bound. So "a lower-bound current exceeds an
         #: upper-bound limit" holds under every reading of both, which is what
         #: makes a destruction claim safe to print. Choosing 20 mA here instead
         #: would condemn parts that a more generous datasheet allows.
         "absolute_amps": (0.030, (
             "the top of the 20-30 mA DC absolute maximum a 5 mm through-hole "
-            "indicator LED is built to. A class value like the two above, and "
-            "the ONLY one taken at the generous end of its range -- because it "
+            "indicator LED is built to. A class value like those above, taken "
+            "at the generous end of its range because it "
             "is a limit rather than a term in the current, so an upper bound "
             "here is what makes 'past this' true under any reading. An "
             "absolute maximum is a stress rating: DS40002061B's own wording "
@@ -2231,7 +2248,8 @@ LED_ELECTRICAL = Electrical(
     note=(
         "Class values for a red indicator LED, not one part's datasheet: "
         "KiCad's mesh is generic and names no manufacturer. Each is chosen at "
-        "the end of its range that makes the current a lower bound."
+        "the end of its range that makes the current a lower bound; the two "
+        "`_low` ones make a neighbour's current one."
     ),
 )
 
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index bacf09e5..4060f4c1 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -56,6 +56,12 @@
 // promises leaves the first with less than was solved. What is said of either,
 // and of a part near them, is what is left with the other at no resistance.
 //
+// **Nor is one part's** (OH-515). An LED is solved at the top of its bands,
+// which is the least for itself and the most for an LED beside it: two on one
+// pin came to 25 mA each, and with one at 1.8 V and 10 ohms the other is left
+// 6.3. So what is said of a part, and of a pin, is what is left with every
+// other diode that could take from it at the bottom of its bands.
+//
 // ## Except through a pin whose drive is only typical (OH-161)
 //
 // An ESP32's datasheet guarantees no output corner -- its VOH and VOL are
@@ -223,7 +229,8 @@ function gauss(A, z) {
  *   `{kind: "resistor", id, a, b, ohms}`
  *   `{kind: "current",  id, a, b, amps}`   -- forced, from a to b
  *   `{kind: "source",   id, a, b, volts}`  -- ideal: V(a) - V(b) = volts
- *   `{kind: "diode",    id, a, b, volts, ohms}`  -- a is the anode
+ *   `{kind: "diode",    id, a, b, volts, ohms}`  -- a is the anode; `analyse`
+ *      adds `leastVolts` and `leastOhms`, which nothing here reads
  *
  * Returns `{ok, volts, amps, passes, on}`; `volts` is indexed by node, `amps`
  * is a plain object keyed by element id, and `on` says which diodes conduct,
@@ -403,10 +410,12 @@ function groups(elements, on, fixed) {
       && either.find(String(one)) === either.find(String(other)),
     //: Whether `one` can move `other` by a way that does not run through
     //: `past`: two ends of one part move together where it does (OH-500).
-    around: (one, other, past) => {
+    //: Nor through the element `but`, where that is what does the moving
+    //: (OH-515).
+    around: (one, other, past, but) => {
       const ways = nets();
-      for (const { a, b } of links) {
-        if (a !== past && b !== past) ways.join(String(a), String(b));
+      for (const { id, a, b } of links) {
+        if (id !== but && a !== past && b !== past) ways.join(String(a), String(b));
       }
       return ways.find(String(one)) === ways.find(String(other));
     },
@@ -659,7 +668,8 @@ export function analyse(bench) {
       elements.push({ kind: "diode", id: `part:${index}`,
                       a: nodeOf(terminalKey(index, model.from)),
                       b: nodeOf(terminalKey(index, model.to)),
-                      volts: model.forwardVolts, ohms: model.seriesOhms });
+                      volts: model.forwardVolts, ohms: model.seriesOhms,
+                      leastVolts: model.forwardVoltsLow, leastOhms: model.seriesOhmsLow });
     } else if (model.ohms) {
       // **A stated resistance is a published model like any other**, so this
       // is NOT `assumed`. It used to be: the branch was written when no such
@@ -719,23 +729,32 @@ export function analyse(bench) {
     || standIns.some(({ id, a, b }) => Math.abs(amps[id]) > 1e-7
       && (grouped.moves(a, node) || grouped.moves(b, node)));
   //: **What is left from node `a` to node `b` when other pins are stronger**
-  //: (OH-500). `amps` was solved with every pin at its datasheet's worst, and
-  //: a stronger pin leaves less of it where it raises `b` or lowers `a` by a
-  //: way that does not run through the other end. So those pins are solved
-  //: again at next to no resistance, and `read` takes the current from that.
+  //: (OH-500) **and other diodes drop less** (OH-515). `amps` was solved with
+  //: every pin at its datasheet's worst and every diode at the top of its
+  //: bands, and either one, better than that, leaves less of it where it
+  //: raises `b` or lowers `a` by a way that does not run through the other
+  //: end. So those pins are solved again at next to no resistance and those
+  //: diodes at the bottom of their bands, or at nothing where a model states
+  //: no bottom, and `read` takes the current from that. A pin stated only as
+  //: typical may be the weaker one too, so where that leaves less it is solved
+  //: at next to no drive. `own` is the pin or the element whose current it is.
   //:
-  //: Null where no minimum is known: a pin moves both ends by ways of their
-  //: own, a part with no model carries current once the pins are stronger, or
+  //: Null where no minimum is known: one of them moves both ends by ways of
+  //: their own, a part with no model carries current once they are moved, or
   //: too little is left to light anything. A low pin only ever lowers, and a
   //: high one raises unless a part joins it to a rail above the supply: it may
-  //: then lower instead, so there it is enough that it reaches either end.
+  //: then lower instead, so there it is enough that it reaches either end. A
+  //: diode lowers its anode and raises its cathode, one that is off too: it
+  //: may conduct at the bottom of its bands. No node moves further than the
+  //: two it joins, so one that shares an end with the part moves that end most.
   const over = new Set(elements.filter(({ kind, volts }) =>
     kind === "source" && volts > supply.volts).map(({ a }) => a));
   const beside = elements.flatMap(({ a, b }) =>
     (over.has(a) ? [b] : over.has(b) ? [a] : []));
   const above = (node) => beside.some((at) => grouped.moves(at, node));
   const leastAmps = (amps, a, b, read, own) => {
-    const strong = new Set();
+    //: How many times stronger each pin is taken, and the diodes taken better.
+    const taken = new Map();
     for (const { name, state } of bench.pads) {
       if ((state !== "high" && state !== "low") || name === own) continue;
       const at = nodeOf(`pad:${name}`);
@@ -744,13 +763,29 @@ export function analyse(bench) {
       const more = grouped.around(at, far, near);
       const either = state === "high" && above(at);
       if (either ? less || more : less && more) return null;
-      if (less) strong.add(`pin:${name}`).add(`drive:${name}`);
+      if (!less && !(more && supply.typical === true)) continue;
+      const times = less ? 1e6 : 1e-6;
+      taken.set(`pin:${name}`, times).set(`drive:${name}`, times);
+    }
+    for (const { kind, id, a: anode, b: cathode } of elements) {
+      if (kind !== "diode" || id === own || anode === cathode) continue;
+      const less = anode !== b && cathode !== a
+        && (grouped.around(anode, a, b, id) || grouped.around(cathode, b, a, id));
+      const more = anode !== a && cathode !== b
+        && (grouped.around(anode, b, a, id) || grouped.around(cathode, a, b, id));
+      if (less && more) return null;
+      if (less) taken.set(id, 1e6);
     }
-    if (!strong.size) return amps;
+    if (!taken.size) return amps;
     const again = solve({ nodes: count, elements: elements.map((element) => {
-      if (!strong.has(element.id)) return element;
-      return element.kind === "current" ? { ...element, amps: element.amps * 1e6 }
-                                        : { ...element, ohms: element.ohms / 1e6 };
+      const times = taken.get(element.id);
+      if (times === undefined) return element;
+      if (element.kind === "diode") {
+        return { ...element, volts: element.leastVolts ?? 0,
+                 ohms: element.leastOhms ?? element.ohms / times };
+      }
+      return element.kind === "current" ? { ...element, amps: element.amps * times }
+                                        : { ...element, ohms: element.ohms / times };
     }) });
     if (!again.ok || noMinimum(a, again) || noMinimum(b, again)) return null;
     const least = read(again);
@@ -774,7 +809,7 @@ export function analyse(bench) {
       grouped.group(nodeOf(terminalKey(index, name)))));
 
   // **What each DRIVEN PIN carries, which is not what any one part carries.**
-  // Two LEDs across one pad each draw 25 mA and the pad delivers 51 mA, so a
+  // Two like LEDs across one pad each draw 25 mA and it delivers 51 mA, so a
   // warning that measured the part's current against the pin's rating would
   // understate the pin by half -- found while writing the test for it. The
   // pin's own current comes straight out of the solve: for a pad driven high
@@ -934,14 +969,14 @@ export function analyse(bench) {
     const rough = typical(index, names);
     const least = rough ? amps : leastAmps(amps,
       ...(signed > 0 ? [busiest.a, busiest.b] : [busiest.b, busiest.a]),
-      (again) => Math.sign(signed) * again.amps[busiest.id]);
+      (again) => Math.sign(signed) * again.amps[busiest.id], busiest.id);
     entry.amps = least;
     entry.reason = rough
       ? `about ${milliamps(amps)} through it, at the ${supply.chip}'s ` +
         `typical drive -- not a bound`
       : least === null
-        ? "conducting, but a pin stronger than its datasheet's worst case " +
-          "could leave it less, so no current is claimed"
+        ? "conducting, but another pin or part could leave it less than was " +
+          "solved, so no current is claimed"
         : `${atLeast(least, model)} through it`;
     // The busiest driven pin this part reaches. One part can touch two of
     // them -- an LED from a high pad to a low one -- and the one that is
@@ -1254,9 +1289,9 @@ function typicallyPast(amps, model, supply) {
  * What to say about a current that is too large, or null.
  *
  * **Only ever too large.** Every resistance the caller supplies is the upper
- * bound a datasheet guarantees, and other pins are taken at no resistance where
- * that leaves less (`leastAmps`), so `amps` is a lower bound on the real
- * current: over a rating it is a fact, under one it says nothing.
+ * bound a datasheet guarantees, and other pins and diodes are taken at their
+ * strongest where that leaves less (`leastAmps`), so `amps` is a lower bound
+ * on the real current: over a rating it is a fact, under one it says nothing.
  *
  * **A rated current and an absolute maximum are different claims**, and this is
  * the distinction the whole of `damaged` rests on. A rated continuous current
@@ -1313,10 +1348,11 @@ function pinSentence(name, amps, supply) {
  * the only number that supports it is the one whose datasheet says so.
  *
  * The arithmetic is safe in both directions at once. `amps` is a LOWER bound,
- * because every resistance behind it is a datasheet's worst corner; the limit
- * is an UPPER bound, because `tools/import_3d_model.py` picks the generous end
- * of the band for exactly this. A lower bound over an upper bound holds under
- * every reading of both.
+ * because every resistance behind it is a datasheet's worst corner and what is
+ * beside it is taken at its strongest (`leastAmps`); the limit is an UPPER
+ * bound, because `tools/import_3d_model.py` picks the generous end of the band
+ * for exactly this. A lower bound over an upper bound holds under every reading
+ * of both.
  */
 function destroys(amps, model) {
   if (!model?.absoluteAmps || amps <= model.absoluteAmps) return null;
diff --git a/webui/static/parts.js b/webui/static/parts.js
index decc5683..26069c41 100644
--- a/webui/static/parts.js
+++ b/webui/static/parts.js
@@ -242,6 +242,10 @@ function electricalOf(extras) {
     to: spec.to,
     forwardVolts: spec.forward_volts,
     seriesOhms: spec.series_ohms,
+    //: The other ends of the same two bands, for what this part can take from
+    //: the ones beside it (OH-515).
+    forwardVoltsLow: spec.forward_volts_low,
+    seriesOhmsLow: spec.series_ohms_low,
     //: The resistance of a part that is a resistance. **Named here or it is
     //: dropped in transit** -- `analyse` reads `model.ohms`, and a value the
     //: glTF carries but this function does not copy makes the part one of
```

**Note 2026-12-25:** Waits for OH-161 to give back its files, and goes on after OH-474, OH-483, OH-482, OH-488, OH-486, OH-500, OH-514 and OH-516. The local branches are `oh-515-owner` at 04f0ca24 (on `oh-516-over-514`), `oh-515-over-471` at 7210addb (on `oh-516-over-514-over-471`), `oh-515-over-491` at 6cc30872 (on `oh-516-over-491`) and `oh-515-over-493` at 30b8a769 (on `oh-516-over-493`). Files: webui/static/circuit.js, tests/webui/test_circuit.py, webui/static/parts.js and tools/import_3d_model.py. OH-517, OH-523 and OH-529 come after it.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-474 to be done, OH-483 to be done, OH-482 to be done, OH-488 to be done, OH-486 to be done, OH-500 to be done, OH-514 to be done, OH-516 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
