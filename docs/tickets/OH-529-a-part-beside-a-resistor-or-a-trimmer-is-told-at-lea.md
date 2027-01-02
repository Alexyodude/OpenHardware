---
id: OH-529
title: A part beside a resistor or a trimmer is told at least a current that their
  tolerance could lower
status: blocked
priority: P2
owner: worker/oh-529
created: '2026-12-25'
---

Found in OH-515, which does the same for a diode, and measured on its change. `analyse` in webui/static/circuit.js solves a resistor and a trimmer at the top of their tolerance bands (`RESISTOR_ELECTRICAL` and `POT_ELECTRICAL` in tools/import_3d_model.py: 220 ohm +-5% as 231, 5 kohm +-10% as 5500). That is the least current for the part itself. For a part beside it, sharing a pin, it can be the most: at the bottom of its band the resistor takes more from the pin and leaves the other less.

Measured under node on the Uno supply the tests use, with an LED (2.2 V, 30 ohm) from pin 13 to GND: beside a 231 ohm resistor from 13 to GND it is told 32.17 mA, and with that resistor at 209 ohm it carries 31.41. Beside half a trimmer, 2750 ohm against 2250, it is 39.30 and 39.14. So the error is under 3% here, but near the 30 mA absolute maximum it can decide a "destroyed".

`leastAmps` already solves the bench again with the other pins and diodes at the end that leaves less, so the same can be asked of the other resistors. One that could leave less at either end gets no figure. A resistor has no direction of its own, so which end leaves less depends on the voltages and not only on the wiring. The bottom of each band has to reach circuit.js too, as `leastOhms` does for an LED (tools/import_3d_model.py, then `electricalOf` in webui/static/parts.js).

Done when a test in tests/webui/test_circuit.py gives an LED beside a resistor and one beside a trimmer, claims no more than the low end leaves, and fails on the code before; and a fuzz over the tolerance bands finds no false "at least", with the count before the change beside it. Take it after OH-515. Files it needs: webui/static/circuit.js, webui/static/parts.js and tests/webui/test_circuit.py, which OH-161 claims now, and tools/import_3d_model.py with tests/rules/test_import_3d_model.py. So touches is empty and this waits for OH-161.

## Milestones

- [x] `analyse` gives an LED beside a 220 ohm resistor, and one beside half a trimmer, no more than it carries with the other at the bottom of its band (31.41 and 39.14 mA on the ticket's bench, against 32.17 and 39.30), in a test in tests/webui/test_circuit.py that fails on the code before
- [x] The low ends of both bands are cited in `RESISTOR_ELECTRICAL` and `POT_ELECTRICAL` and reach `circuit.js` through `parts.js`, held by the tests that already hold the other numbers
- [x] On random benches, checked by a separate solver over the resistors' and trimmers' bands, no "at least" is above the least found, with the count from before the change beside it
- [x] The change applies over the patches it stands on and over the others waiting for the same files, failing nothing there that they do not already fail
- [x] Every test suite and every row of `python tools/checkall.py` passes with the change, or fails only where its base does
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after the patches it stands on and its tests pass from it

**Note 2026-12-25:** Skipped by the batch-oh-524 worker, no code changed. The reason above still holds: in-progress OH-161 claims webui/static/circuit.js, webui/static/parts.js and tests/webui/test_circuit.py, and OH-515, which this goes after, is still blocked.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/circuit.js, webui/static/parts.js and tests/webui/test_circuit.py are still OH-161's, and OH-515 waits for them too, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files.


## Where it stands, 2026-12-25

**The fix is written, tested and reviewed, and is not on master.** It is the patch below, and it goes on after OH-524's and OH-525's. OH-161 claims webui/static/circuit.js, webui/static/parts.js and tests/webui/test_bench_drive.py, and OH-536 claims tests/webui/test_circuit.py, so this ticket is `blocked` and claims nothing.

### What it does

- **The ticket's benches:** beside the 220 ohm resistor the LED is told at least 31.4 mA (32.17 before; it carries 31.41 with the resistor at 209 ohm), and beside half a trimmer 39.1 (39.30 before; 39.14).
- **How:** `leastAmps` now solves the resistors and trimmer halves beside a part again too. Which end of the band leaves less depends on which way the current runs, and that can turn as the others move. So each is solved as a diode of no drop that points the way that leaves less: the bottom of its band while it is on, the top while it is off (`offOhms`, which `solve` reads in place of `OFF_OHMS`). One that could leave less at either end gives no figure.
- **The low ends:** `ohms_low`, cited, in `RESISTOR_ELECTRICAL` (209) and `POT_ELECTRICAL` (4500) in tools/import_3d_model.py, and `ohmsLow` from `electricalOf` in webui/static/parts.js. A resistance that states no low end is taken as possibly next to nothing.
- **A trimmer's halves** are taken apart from each other, though both are off by the same part. That can only leave less than the real one.
- **With OH-525:** its `carries` solves again without the diodes that are off. This adds `|| !(element.id in solved.on)` there, because a resistance solved as a diode is a real path while "off". Without it a part with no model behind one is missed, and `test_what_a_resistance_carries_is_not_a_leak_that_hides_a_part_with_no_model` fails: 205 ohm told at least 10 mA where 8.96 can be all there is. The random benches with one such part do not notice it; the reviewer's, set near the threshold, do.
- **Two alike side by side:** what a part raises at one end it lowers at the other, so a path that runs through its far end is no second way round to the LED. `around` in `groups` now leaves that end out. Without this, an LED beside a resistor in series with two parallel ones lost its true "destroyed" (37.3 mA). It gives some figures back beside parallel LEDs too, which OH-515 had withheld.

### Answers it no longer gives

On the random benches about 3% of the true minimums go with the false ones, where a resistance could leave less at either end or too little is left. Three expected figures in tests/webui/test_circuit.py were worked out again for the low ends.

### What was run

- **tests/webui/test_circuit.py, test_bench_drive.py and tests/rules/test_import_3d_model.py:** 209 pass, 24 skipped, on OH-524 and OH-525. The two new tests fail without the lines they hold. 18 mutations of the new lines were tried and each fails a test, the four new arguments of `around` one at a time among them.
- **Random benches**, each solved by a separate solver at both ends of every band and at points between, on the Uno supply. A figure counts as false when it is over the least found by more than 10 nA:

  | Benches | False before | False now |
  |---|---|---|
  | 120,000 of LEDs, resistors and trimmers: parts | 35,513 of 142,149 | 4 of 138,025 |
  | the same: pins | 2,285 of 30,740 | 1 of 29,721 |
  | 60,000 with one part with no model: parts | 4,317 of 29,929 | 0 of 29,660 |
  | the same: pins | 345 of 7,335 | 0 of 7,264 |
  | 16,000 of equal resistors, nearly balanced: parts | 16,188 of 35,518 | 0 of 32,651 |
  | the same: pins | 2,285 of 8,803 | 0 of 7,754 |
  | 20,000 on a supply stated only as typical: parts | 461 of 6,023 | 0 of 5,988 |

  The four are over by at most 6 parts in a million, and are what `OFF_OHMS` leaks: with it at 1e12 none is false on the three seeds that had them. The one pin is over by 1.4 parts in a million and stays with `OFF_OHMS` at 1e12; that is inferred to be the 0.1 uA `atLeast` adds before it rounds down (OH-514). No "destroyed" was false.
- **Every suite**, on origin/master b19f6c07 with every patch in the queue from OH-474 to this one picked first: no failure. tests/webui gave 1,104 passed, 298 skipped and 4 expected failures, tests/rules 1,050 passed and 394 skipped, and the core suites 1,452 passed and 85 skipped. A test-only change to tests/webui/test_circuit.py came after it.
- **Checkers:** all pass, but for layering, board-contract and part-schema, which are skipped because there is no PICSimLab source here.
- **Review:** an opus reviewer who did not write the change approved the final commits, `oh-529-owner` and `oh-529-over-527`. With a solver and generators of its own it found no false minimum on about 496,000 benches aimed at the change to `around`, nor on the earlier forms, and a deliberately wrong rule was caught by the same benches. Its three findings on the first form (the lost "destroyed" beside parallel resistors, a trimmer with no low end that no test held, a stale fixture in tests/webui/test_bench_drive.py) are fixed here; the fourth is OH-551.
- **Not run:** the page was not looked at in a browser.

### Over the other waiting patches

Those three files' tests pass over every branch in the table under "To land it", and with OH-521 or OH-518 picked on top, which goes without a conflict.

**If this lands first, other tickets' tests need its field.** A resistance in a test that states no `ohmsLow` is taken as possibly next to nothing, so a neighbour loses its figure. The branches here already have these edits: `ohmsLow: value` in the `ohms` helpers of the tests of OH-471, OH-520 and OH-517 over OH-471, `ohmsLow: 6500` on OH-520's trimmer, and `{ kind: "resistor", ohms: 1, ohmsLow: 1 }` in the `FAILED` of OH-522 and OH-531.

**OH-527** may go before or after this one. It takes `solveWith(taken)` out of `leastAmps`. Together they read `solveWith(taken, better = new Map())`, whose map returns `better.get(element.id) ?? element` where no pin or drive is `taken`, and `leastAmps` calls `solveWith(taken, better)`. That is branch `oh-529-over-527-at-9c221b5d`, on OH-527 as it was on 2026-12-25 while it was reviewed again: the three test files pass there (214), and 30,000 random benches gave no false minimum for a part (8,828 before) and one for a pin (584 before). The reviewer read this change over the version before that, `oh-529-over-527`, whose `solveWith` is the same, and found that it changes none of OH-527's answers. **Take the head that OH-527's ticket names when it lands, and pick this commit onto it.** No branch joins the two over OH-471: there the pick conflicts in webui/static/circuit.js, tests/webui/test_circuit.py and tests/webui/test_bench_drive.py. Begin from `oh-529-over-471`.

### Filed from this

- OH-551: a misspelt key in `electricalOf` in webui/static/parts.js passes every test. Here `ohmsLow` could be misspelt there unnoticed.

### To land it

1. Land OH-525, OH-517 and OH-524, and what they wait for, by the steps in their tickets. The branches below stand on OH-525 as it was before its test got one more bench (`oh-525-owner` a06e929b): take OH-525's own commit from its branch, not from under these. On `oh-525-then-517-then-524` at ca1d6d8d this change merges cleanly and its three test files give the same 209 passed.
2. Check that no open ticket claims the files, then `python tools/tickets.py set OH-529 --touch webui/static/circuit.js webui/static/parts.js tests/webui/test_circuit.py tests/webui/test_bench_drive.py tools/import_3d_model.py tests/rules/test_import_3d_model.py`.
3. Cherry-pick the last commit of the local branch that fits what has landed:

   | What has landed | Branch | Commit |
   |---|---|---|
   | OH-524 and OH-525, as the order is | `oh-529-owner` | 54c18c62 |
   | the same and OH-471 | `oh-529-over-471` | b7bb0c4b |
   | the same, OH-471 and OH-520 | `oh-529-over-520-over-471` | c42affc6 |
   | OH-527 as well | `oh-529-over-527-at-9c221b5d` | 887bebaa |
   | OH-525, not OH-517 or OH-524 | `oh-529-over-525` | a5653aac |
   | that and OH-471 | `oh-529-over-525-over-471` | 8a35c593 |
   | that, OH-471 and OH-520 | `oh-529-over-525-over-520-over-471` | ca0af5b5 |
   | OH-525 and OH-491 | `oh-529-over-525-over-491` | aec0a047 |
   | OH-525 and OH-493 | `oh-529-over-525-over-493` | 9695c21e |
   | OH-524, not OH-525 | `oh-529-over-524` | e61a8512 |
   | up to OH-523 only | `oh-529-over-523` | 72be8572 |
   | OH-510 | `oh-529-over-510` | e4a2ece2 |
   | OH-522 | `oh-529-over-522` | 11acddb4 |
   | OH-531 | `oh-529-over-531` | 781c817e |

   Without OH-471, `git apply --3way` of the patch below does as well.
4. Run the suites and `python tools/checkall.py`.
5. Import the meshes again wherever a page is served from: `python tools/import_3d_model.py --all`. One made before this carries no `ohms_low`, so its resistor is taken as possibly next to nothing beside another part.

**Note 2026-12-25:** Waits for OH-525, OH-517 and OH-524, and what they wait for, to land, for OH-161 to give back webui/static/circuit.js, webui/static/parts.js and tests/webui/test_bench_drive.py, and for OH-536 to give back tests/webui/test_circuit.py. The local branch is `oh-529-owner` at 54c18c62, and the others are in the table above. tools/import_3d_model.py and tests/rules/test_import_3d_model.py are needed too, and no open ticket claimed them on 2026-12-25. There is no simplify step, screenshot tool or ticket sync in this repository, so none was run.

## The patch

```diff
diff --git a/tests/rules/test_import_3d_model.py b/tests/rules/test_import_3d_model.py
index 420ca23b..26e3970d 100644
--- a/tests/rules/test_import_3d_model.py
+++ b/tests/rules/test_import_3d_model.py
@@ -2104,6 +2104,8 @@ def test_the_trimmer_is_the_first_three_terminal_part():
     assert POT_ELECTRICAL.kind == "potentiometer"
     assert POT_ELECTRICAL.cited["ohms"][0] == 5500.0
     assert "top of" in POT_ELECTRICAL.cited["ohms"][1]
+    # The bottom of the same band is what a part beside it is judged by (OH-529).
+    assert POT_ELECTRICAL.cited["ohms_low"][0] == 4500.0
     assert "rated_amps" not in POT_ELECTRICAL.cited
     assert "absolute_amps" not in POT_ELECTRICAL.cited
     assert pot.lens is None, "a trimmer displays nothing"
diff --git a/tests/webui/test_bench_drive.py b/tests/webui/test_bench_drive.py
index 17d4b8c7..da473404 100644
--- a/tests/webui/test_bench_drive.py
+++ b/tests/webui/test_bench_drive.py
@@ -130,8 +130,10 @@ def resistor_glb(path: pathlib.Path) -> None:
         "chip": "probe_resistor", "label": "220 ohm resistor", "lens": None,
         "terminals": [{"name": "lead A", "at": [-3.8, -0.5, 0]},
                       {"name": "lead B", "at": [3.8, -0.5, 0]}],
-        "electrical": {"kind": "resistor", "ohms": 231.0, "note": "",
-                       "cited": {"ohms": "RESISTOR_ELECTRICAL's"}}})
+        "electrical": {"kind": "resistor", "ohms": 231.0, "ohms_low": 209.0,
+                       "note": "",
+                       "cited": {"ohms": "RESISTOR_ELECTRICAL's",
+                                 "ohms_low": "RESISTOR_ELECTRICAL's"}}})
 
 
 #: An MCP9808's pins in DS25095A Table 3-1's order (p.11).
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 10e3a140..c87f6c1b 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -83,6 +83,7 @@ JS_NAME = {
     "rated_amps": "ratedAmps",
     "absolute_amps": "absoluteAmps",
     "ohms": "ohms",
+    "ohms_low": "ohmsLow",
     "supply_amps": "supplyAmps",
     "input_high_ratio": "inputHighRatio",
     "input_low_ratio": "inputLowRatio",
@@ -104,7 +105,7 @@ JS_NAME = {
 #: `test_a_resistor_publishes_no_limit_because_none_is_reachable` is the guard.
 RESISTOR = {
     "label": "220 Ω resistor", "terminals": ["lead A", "lead B"],
-    "model": {"kind": "resistor", "ohms": 231.0},
+    "model": {"kind": "resistor", "ohms": 231.0, "ohmsLow": 209.0},
 }
 
 #: The 5 kΩ trimmer, as `tools/import_3d_model.py`'s `POT_ELECTRICAL`
@@ -113,7 +114,7 @@ RESISTOR = {
 #: middle, which is Bourns' own pinout for the 3266W (OH-126).
 POT = {
     "label": "5 kΩ trimmer", "terminals": ["lead A", "wiper", "lead B"],
-    "model": {"kind": "potentiometer", "ohms": 5500.0},
+    "model": {"kind": "potentiometer", "ohms": 5500.0, "ohmsLow": 4500.0},
 }
 
 #: An Uno's power and digital pads, as `webui/api.py` sends them. **Three GND
@@ -1395,7 +1396,9 @@ def test_resistors_inside_their_own_ratings_still_overload_the_pin(tmp_path):
     Three 220 Ω resistors across one pad are 77 Ω in parallel, so the pad
     delivers 5 / (40 + 77) = 42.7 mA — past the ATmega328P's 40 mA absolute
     maximum — while each part carries 14 mA and publishes no limit of its own
-    to exceed. So the whole warning is the pin's, on a part that can never be
+    to exceed. What each is told is what is left to it with the other two at the
+    bottom of their band, 209 Ω (OH-529): V (1/40 + 2/209 + 1/231) = 5/40 at the
+    pad, and V / 231 is 13.9 mA. So the whole warning is the pin's, on a part that can never be
     declared destroyed, which is the combination `warn` has to keep separate.
     """
     got = run(tmp_path, """
@@ -1409,7 +1412,8 @@ def test_resistors_inside_their_own_ratings_still_overload_the_pin(tmp_path):
     """)
     assert [part["destroyed"] for part in got] == [False, False, False]
     for part in got:
-        assert part["amps"] == pytest.approx(5.0 / (40 + 231 / 3) / 3, rel=1e-9)
+        assert part["amps"] == pytest.approx(
+            5 / 40 / (1 / 40 + 2 / 209 + 1 / 231) / 231, rel=1e-9)
         assert "this part is rated for" not in part["warning"]
         assert "Pin 13 carries at least 42 mA" in part["warning"]
         assert "40 mA absolute maximum" in part["warning"]
@@ -1429,7 +1433,7 @@ def test_a_resistor_publishes_no_limit_because_none_is_reachable(tmp_path):
     """
     from tools.import_3d_model import RESISTOR_ELECTRICAL
 
-    assert set(RESISTOR_ELECTRICAL.cited) == {"ohms"}
+    assert set(RESISTOR_ELECTRICAL.cited) == {"ohms", "ohms_low"}
     assert RESISTOR_ELECTRICAL.forward is None
 
     got = run(tmp_path, """
@@ -1744,7 +1748,8 @@ def test_a_pin_an_unknown_pad_could_feed_is_given_no_minimum(tmp_path):
         assert "Pin 13" not in note, (case, note)
     assert "Pin 13" not in got["beside"], got["beside"]
     assert "Pin 12 carries at least 74 mA" in got["beside"], got["beside"]
-    assert "Pin 13 carries at least 37 mA" in got["high"], got["high"]
+    # Fed by A0 through 209 ohms, the bottom of its band, and not 231 (OH-529).
+    assert "Pin 13 carries at least 36 mA" in got["high"], got["high"]
     assert "permanent" not in got["high"], got["high"]
     for case in ("input", "apart"):
         assert "Pin 13 carries at least 40 mA" in got[case], (case, got[case])
@@ -1779,7 +1784,7 @@ def test_a_part_with_no_model_leaves_no_minimum_it_could_lower(tmp_path):
                   warnings: report.parts.map((part) => part.warning)};
         };
         const ohms = (value) => ({label: "R", terminals: buzzer.terminals,
-                                  model: {kind: "resistor", ohms: value}});
+                                  model: {kind: "resistor", ohms: value, ohmsLow: value}});
         const beside = [at(3, "anode", "5V"), at(3, "cathode", "12"),
                         at(4, "anode", "5V"), at(4, "cathode", "GND")];
         console.log(JSON.stringify({
@@ -1868,6 +1873,44 @@ def test_a_part_with_no_model_that_carries_next_to_nothing_can_still_hide_a_curr
     assert got["leaks"]["reason"] == "at least 9.3 mA through it", got["leaks"]
 
 
+def test_what_a_resistance_carries_is_not_a_leak_that_hides_a_part_with_no_model(tmp_path):
+    """**A resistance at the other end of its band is a current, not a leak**
+    (OH-529). 205 ohm from pin 13 to a node, 220 from the node to GND, an LED
+    from pin 13 to a second node and a part with no model joining the two. With
+    the 220 at 231 the LED sees just under its 2.2 V and nothing passes the part
+    with no model; with it at 209 the LED conducts, and only that second
+    solution shows what the part could take. `leastAmps` solves it as a diode,
+    so its milliamps counted as leakage and hid the LED's: the 205 was told at
+    least 10 mA, and 0.001 ohm in place of the part leaves it under 9."""
+    got = run(tmp_path, """
+        const ohms = (value, low = value) => ({label: "R",
+          terminals: ["lead A", "lead B"],
+          model: {kind: "resistor", ohms: value, ohmsLow: low}});
+        const buzzer = {label: "12 mm buzzer", terminals: ["lead A", "lead B"],
+                        model: null};
+        const weakest = {...LED, model: {...LED.model,
+          forwardVolts: LED.model.forwardVoltsLow, seriesOhms: LED.model.seriesOhmsLow}};
+        const pads = [...PADS, {name: "10", state: "input"}];
+        const at = (part, terminal, pad) => ({pad, part, terminal});
+        const beside = (led, shunt, third) => {
+          const {amps, reason} = analyse({supply: UNO, pads,
+            parts: [ohms(205), shunt, led, third],
+            wires: [at(0, "lead A", "13"), at(0, "lead B", "11"),
+                    at(1, "lead A", "11"), at(1, "lead B", "GND"),
+                    at(2, "anode", "13"), at(2, "cathode", "10"),
+                    at(3, "lead A", "10"), at(3, "lead B", "11")]}).parts[0];
+          return {amps: amps ?? null, reason};
+        };
+        console.log(JSON.stringify({
+          told: beside(LED, ohms(231, 209), buzzer),
+          real: beside(weakest, ohms(209), ohms(0.001)),
+        }));
+    """)
+    assert 0.0089 < got["real"]["amps"] < 0.009, got
+    assert got["told"]["amps"] is None, got
+    assert "another pin or part could leave it less" in got["told"]["reason"], got
+
+
 def test_a_part_beside_one_with_no_model_is_not_told_why_it_is_off(tmp_path):
     """**A made-up value decides no part's answer** (OH-486). A buzzer with no
     model from 3V3 to a node, and an LED and 1 kohm from the node to GND: the
@@ -1889,7 +1932,7 @@ def test_a_part_beside_one_with_no_model_is_not_told_why_it_is_off(tmp_path):
                         terminals: ["negative", "positive"], model: null};
         const blank = {...buzzer, model: {kind: "buzzer"}};
         const ohms = (value) => ({label: "R", terminals: buzzer.terminals,
-                                  model: {kind: "resistor", ohms: value}});
+                                  model: {kind: "resistor", ohms: value, ohmsLow: value}});
         const say = (supply, pads, parts, wires) => analyse({supply, pads, parts,
           wires: wires.map(([part, terminal, pad]) => ({pad, part, terminal})),
         }).parts;
@@ -2085,7 +2128,7 @@ def test_a_minimum_holds_when_the_led_beside_it_is_better_than_its_worst(tmp_pat
         const {forwardVoltsLow, seriesOhmsLow, ...bare} = LED.model;
         const unstated = {...LED, model: bare};
         const blue = {...LED, model: {...LED.model, forwardVolts: 3.6}};
-        const R = (ohms) => ({...RESISTOR, model: {kind: "resistor", ohms}});
+        const R = (ohms) => ({...RESISTOR, model: {kind: "resistor", ohms, ohmsLow: ohms}});
         const led = (part, from, to) => [{pad: from, part, terminal: "anode"},
                                          {pad: to, part, terminal: "cathode"}];
         const r = (part, from, to) => [{pad: from, part, terminal: "lead A"},
@@ -2199,6 +2242,121 @@ def test_a_minimum_holds_when_the_led_beside_it_is_better_than_its_worst(tmp_pat
     assert got["drained"]["amps"][0] is None, got["drained"]
 
 
+def test_a_minimum_holds_when_the_resistance_beside_it_is_below_its_highest(tmp_path):
+    """**A resistor or a trimmer at the bottom of its band leaves less to a part
+    beside it, so "at least" is what it leaves there** (OH-529). An LED from 13
+    to GND was told 32.17 mA beside a 220 ohm resistor solved at 231, and
+    carries 31.41 with that one at 209, inside the same 5%.
+
+    So every bench is solved again with each set of its parts at the bottom of
+    their bands, both halves of a trimmer together, and nothing said of a part,
+    or of a pin, may be more than it then carries. Which end leaves less
+    depends on the way the current runs, so `into` and `out` differ only in
+    that. `known` is the number each bench must still give, so that saying
+    nothing does not pass."""
+    got = run(tmp_path, """
+        const R = (ohms, ohmsLow = ohms) =>
+          ({...RESISTOR, model: {kind: "resistor", ohms, ohmsLow}});
+        const unstated = ({model: {ohmsLow, ...model}, ...part}) => ({...part, model});
+        const two = (part, from, to, names = ["lead A", "lead B"]) =>
+          [from, to].map((pad, at) => ({pad, part, terminal: names[at]}));
+        const led = (part, from, to) => two(part, from, to, ["anode", "cathode"]);
+        const half = (part, from, to) => two(part, from, to, ["lead A", "wiper"]);
+        const say = (parts, wires) => {
+          const report = analyse({supply: UNO, pads: PADS, parts, wires});
+          const said = [report.note, ...report.parts.map((part) => part.warning)].join(" ");
+          return {amps: report.parts.map((part) => part.amps),
+                  reasons: report.parts.map((part) => part.reason),
+                  pin: +(said.match(/Pin 13 carries at least ([\\d.]+) mA/)?.[1] ?? 0)};
+        };
+        // The same part with nothing left to vary, at one end of its bands.
+        const exactly = ({model, ...part}, low) => ({...part, model: model.kind === "diode"
+          ? {...model, forwardVoltsLow: model.forwardVolts, seriesOhmsLow: model.seriesOhms}
+          : {...model, ohms: low ? model.ohmsLow : model.ohms,
+             ohmsLow: low ? model.ohmsLow : model.ohms}});
+        const benches = {
+          resistor: [[LED, RESISTOR], [led(0, "13", "GND"), two(1, "13", "GND")]],
+          // The two may be written either way round; the current runs one way.
+          reversed: [[LED, RESISTOR], [led(0, "13", "GND"), two(1, "GND", "13")]],
+          trimmer: [[LED, POT], [led(0, "13", "GND"), half(1, "13", "GND")]],
+          // In series a smaller one leaves the other more, so nothing changes.
+          series: [[LED, RESISTOR], [two(1, "5V", "j"), led(0, "j", "GND")]],
+          // 3V3 feeds the row, and a smaller resistor feeds it more ...
+          into: [[R(47), RESISTOR, R(47)],
+                 [two(0, "5V", "j"), two(1, "j", "3V3"), two(2, "j", "GND")]],
+          // ... and here the row feeds 3V3, so a smaller one draws more.
+          out: [[R(47), RESISTOR, R(1000)],
+                [two(0, "5V", "j"), two(1, "j", "3V3"), two(2, "j", "GND")]],
+          // Two alike side by side: each one's far end is no way round to the LED,
+          // whichever way either is written, below the LED or above it.
+          twins: [[LED, RESISTOR, RESISTOR, RESISTOR, LED],
+                  [led(0, "13", "GND"), two(1, "13", "j"), two(2, "j", "k"),
+                   two(3, "k", "j"), led(4, "k", "GND")]],
+          above: [[LED, RESISTOR, RESISTOR, RESISTOR, LED, R(47)],
+                  [led(0, "5V", "n"), two(1, "j", "n"), two(2, "j", "k"),
+                   two(3, "k", "j"), led(4, "5V", "k"), two(5, "n", "GND")]],
+          // Into the pin's own load, so it is the pin that is left less.
+          pin: [[RESISTOR, R(47)], [two(0, "5V", "13"), two(1, "13", "GND")]],
+          // It feeds both ends of the last one, which may gain or lose by it.
+          both: [[RESISTOR, R(1000), R(47), R(10), R(100), R(200)],
+                 [two(0, "5V", "m"), two(1, "m", "j"), two(2, "m", "k"),
+                  two(3, "5V", "j"), two(4, "k", "GND"), two(5, "j", "k")]],
+        };
+        const cases = {};
+        for (const [name, [parts, wires]] of Object.entries(benches)) {
+          cases[name] = {...say(parts, wires.flat()), real: []};
+          for (let set = 0; set < 1 << parts.length; set += 1) {
+            cases[name].real.push(say(
+              parts.map((part, at) => exactly(part, set >> at & 1)), wires.flat()));
+          }
+        }
+        console.log(JSON.stringify({cases,
+          unstated: ["resistor", "trimmer"].map((name) =>
+            say([LED, unstated(benches[name][0][1])], benches[name][1].flat()))}));
+    """)
+    checked = 0
+    for case, said in got["cases"].items():
+        for real in said["real"]:
+            for claim, carries in zip(said["amps"], real["amps"]):
+                if claim is not None:
+                    assert claim <= carries * (1 + 1e-6), (case, said)
+                    checked += 1
+            assert said["pin"] <= (real["pin"] or 20), (case, said)
+    assert checked > 50, got["cases"]
+
+    case = got["cases"]
+
+    def fed(*ways):
+        """A node's volts, from the volts and ohms of each way into it."""
+        return sum(volts / ohms for volts, ohms in ways) / sum(1 / ohms for _, ohms in ways)
+
+    # The ticket's 31.41 and 39.14 mA. Its trimmer is wired by one half.
+    beside = (fed((5, 40), (2.2, 30), (0, 209)) - 2.2) / 30
+    assert beside == pytest.approx(0.03141, abs=5e-6)
+    known = {
+        "resistor": beside, "reversed": beside,
+        "trimmer": (fed((5, 40), (2.2, 30), (0, 2250)) - 2.2) / 30,
+        "series": 2.8 / (231 + 30),
+        "twins": (fed((5, 40), (2.2, 30), (1.8, 209 * 1.5 + 10)) - 2.2) / 30,
+        "above": (2.8 - fed((2.8, 30), (3.2, 209 * 1.5 + 10), (0, 47))) / 30,
+        "into": (5 - fed((5, 47), (3.3, 209), (0, 47))) / 47,
+        "out": (5 - fed((5, 47), (3.3, 231), (0, 1000))) / 47,
+    }
+    assert known["trimmer"] == pytest.approx(0.03914, abs=5e-6)
+    for name, amps in known.items():
+        assert case[name]["amps"][0] == pytest.approx(amps, rel=1e-5), (name, case[name])
+    # Its own band is no neighbour's: the resistor is still told of its highest.
+    assert case["resistor"]["amps"][1] == pytest.approx(
+        fed((5, 40), (1.8, 10), (0, 231)) / 231, rel=1e-5)
+    # What the pin sources is what the 5 V beside it leaves: 48 mA and not 49.
+    assert case["pin"]["pin"] == int((5 - fed((5, 40), (5, 209), (0, 47))) / 40 * 1000)
+    assert case["both"]["amps"][5] is None, case["both"]
+    assert "no current is claimed" in case["both"]["reasons"][5], case["both"]
+    # A model with no low end may be next to nothing, and take all of it.
+    for said in got["unstated"]:
+        assert said["amps"][0] is None, said
+
+
 def test_a_typical_pin_is_taken_at_its_weakest_where_that_leaves_less(tmp_path):
     """**A pin stated only as typical may be weaker than it was solved, and no
     "at least" may rest on its drive** (OH-515). LED 0 runs from 5V to a row
@@ -2210,7 +2368,7 @@ def test_a_typical_pin_is_taken_at_its_weakest_where_that_leaves_less(tmp_path):
     LED 0 carries at least 36 mA whatever the pin does, and that is said. The
     same upside down, with pin 13 high, leaves it at least 14."""
     got = run(tmp_path, """
-        const R = (ohms) => ({...RESISTOR, model: {kind: "resistor", ohms}});
+        const R = (ohms) => ({...RESISTOR, model: {kind: "resistor", ohms, ohmsLow: ohms}});
         const supply = {...UNO, volts: 3.3, sourceOhms: 33, sinkOhms: 35.4};
         const wires = [
           {pad: "5V", part: 0, terminal: "anode"}, {pad: "c", part: 0, terminal: "cathode"},
@@ -2261,7 +2419,7 @@ def test_a_minimum_holds_when_another_pin_is_stronger_than_its_worst(tmp_path):
         const at = (part, terminal, pad) => ({pad, part, terminal});
         const link = (part, terminal, other, end) =>
           ({pad: null, part, terminal, from: {part: other, terminal: end}});
-        const ohms = (value) => ({...RESISTOR, model: {kind: "resistor", ohms: value}});
+        const ohms = (value) => ({...RESISTOR, model: {kind: "resistor", ohms: value, ohmsLow: value}});
         const high = {13: "high", 12: "high"}, low = {13: "low", 12: "low"};
         const pair = [at(0, "anode", "13"), at(0, "cathode", "GND"),
                       at(1, "anode", "13"), at(1, "cathode", "GND"),
@@ -2549,10 +2707,11 @@ def test_a_potentiometer_across_the_supply_conducts_through_both_halves(tmp_path
 
 def test_a_driven_wiper_splits_between_the_two_halves(tmp_path):
     """D13 into the wiper with both ends grounded is the halves in parallel
-    behind the pin's 40 Ω: 5 x 1375/1415 = 4.8587 V at the wiper, 1.767 mA
-    down each 2,750 Ω half -- hand-worked, and the part reports its BUSIEST
-    leg, which here is either. The pin carries the 3.53 mA sum, inside every
-    rating, so no warning rides the report."""
+    behind the pin's 40 Ω. What a half is told is what the other leaves it at
+    the bottom of the band (OH-529): V (1/40 + 1/2250 + 1/2750) = 5/40 is
+    4.8434 V at the wiper, 1.761 mA down 2,750 Ω -- hand-worked, and the part
+    reports its BUSIEST leg, which here is either. The pin carries 3.53 mA,
+    inside every rating, so no warning rides the report."""
     got = run(tmp_path, bench("""[
         {pad: "13", part: 0, terminal: "wiper"},
         {pad: "GND", part: 0, terminal: "lead A"},
@@ -2561,8 +2720,8 @@ def test_a_driven_wiper_splits_between_the_two_halves(tmp_path):
         console.log(JSON.stringify({part: report.parts[0], note: report.note}));
     """)
     assert got["part"]["drive"] == "lit"
-    assert got["part"]["amps"] == pytest.approx((5 * 1375 / 1415) / 2750,
-                                                rel=1e-6)
+    assert got["part"]["amps"] == pytest.approx(
+        5 / 40 / (1 / 40 + 1 / 2250 + 1 / 2750) / 2750, rel=1e-6)
     assert "at least 1.7 mA" in got["part"]["reason"]
     assert got["part"]["warning"] is None
     assert got["note"] is None
@@ -3027,7 +3186,7 @@ def test_a_typical_pin_beyond_a_diode_that_is_off_leaves_no_false_minimum(tmp_pa
     same bench is out of every pin's reach and keeps its minimum, and the first
     LED keeps its 26.96 mA on a board whose figures are the datasheet's worst."""
     got = run(tmp_path, """
-        const ohms = (value) => ({...RESISTOR, model: {kind: "resistor", ohms: value}});
+        const ohms = (value) => ({...RESISTOR, model: {kind: "resistor", ohms: value, ohmsLow: value}});
         const best = {...LED, model: {...LED.model, forwardVoltsLow: LED.model.forwardVolts,
                                       seriesOhmsLow: LED.model.seriesOhms}};
         const on = (more) => analyse({supply: {...C3, ...more}, pads: XIAO,
@@ -3118,7 +3277,7 @@ LED_BEHIND = """
           {pad: "j", part: 0, terminal: "lead B"},
           {pad: "j", part: 1, terminal: "anode"},
           {pad: "GND", part: 1, terminal: "cathode"},
-        ], parts: [{...RESISTOR, model: {kind: "resistor", ohms}}, LED]});
+        ], parts: [{...RESISTOR, model: {kind: "resistor", ohms, ohmsLow: ohms}}, LED]});
       const led = report.parts[1];
       return {mA: led.amps * 1000, reason: led.reason,
               said: [led.reason, led.warning, report.parts[0].warning,
diff --git a/tools/import_3d_model.py b/tools/import_3d_model.py
index a9335dce..f2eafc5c 100644
--- a/tools/import_3d_model.py
+++ b/tools/import_3d_model.py
@@ -2304,10 +2304,17 @@ RESISTOR_ELECTRICAL = Electrical(
             "bound on the real one. 220 nominal would not -- a part at the "
             "bottom of the same band passes more than the page would claim"
         )),
+        #: The other end of the band, for `forward_volts_low`'s reason
+        #: (OH-529).
+        "ohms_low": (209.0, (
+            "the bottom of the same 220 ohm +-5% band. What `circuit.js` takes "
+            "this part at to find the least that is left to a part beside it"
+        )),
     },
     note=(
         "220 ohm +-5%, modelled at 231 ohm -- the top of the band, so the "
-        "computed current stays a lower bound. No power rating: on a 5 V "
+        "computed current stays a lower bound, and at 209 ohm, the bottom, "
+        "where that leaves a part beside it less. No power rating: on a 5 V "
         "bench this part cannot dissipate more than 108 mW, and the smallest "
         "one sold in this body is 250 mW."
     ),
@@ -2471,6 +2478,10 @@ POT_ELECTRICAL = Electrical(
             "so the top of the band keeps every computed current a lower "
             "bound, the 220 Ohm resistor's own argument"
         )),
+        "ohms_low": (4500.0, (
+            "the bottom of the same 5 kOhm +/-10% element, which leaves the "
+            "least to a part beside it -- the 220 Ohm resistor's `ohms_low`"
+        )),
     },
 )
 
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 230cba91..4e1aadd4 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -62,6 +62,11 @@
 // 6.3. So what is said of a part, and of a pin, is what is left with every
 // other diode that could take from it at the bottom of its bands.
 //
+// **Nor is a resistance's** (OH-529). A resistor and a trimmer are solved at
+// the top of their bands, and one of 209 ohms leaves the LED beside it less
+// than one of 231. So each is taken at whichever end of its band leaves less,
+// and a part or a pin that either end might leave less has nothing said of it.
+//
 // ## Except through a pin whose drive is only typical (OH-161)
 //
 // An ESP32's datasheet guarantees no output corner -- its VOH and VOL are
@@ -230,7 +235,9 @@ function gauss(A, z) {
  *   `{kind: "current",  id, a, b, amps}`   -- forced, from a to b
  *   `{kind: "source",   id, a, b, volts}`  -- ideal: V(a) - V(b) = volts
  *   `{kind: "diode",    id, a, b, volts, ohms}`  -- a is the anode; `analyse`
- *      adds `leastVolts` and `leastOhms`, which nothing here reads
+ *      adds `leastVolts` and `leastOhms`, which nothing here reads, and
+ *      `leastOhms` to a part that is a resistance. `offOhms`, where stated, is
+ *      what it has while it is off, instead of `OFF_OHMS`
  *
  * Returns `{ok, volts, amps, passes, net, on}`; `volts` is indexed by node,
  * `amps` is a plain object keyed by element id, `net` is what was solved, and
@@ -285,7 +292,7 @@ export function solve(net) {
         // the size of the matrix.** A branch carrying `Vf` in series with `R`
         // passes `i = (Va - Vb - Vf)/R`, which is a conductance `1/R` between
         // the two nodes plus a fixed `Vf/R` pushed from b to a.
-        const g = 1 / (conducting.get(element.id) ? element.ohms : OFF_OHMS);
+        const g = 1 / (conducting.get(element.id) ? element.ohms : element.offOhms ?? OFF_OHMS);
         conductance(element.a, element.b, g);
         if (conducting.get(element.id)) inject(element.a, element.b, -element.volts * g);
       } else if (element.kind === "source") {
@@ -332,7 +339,7 @@ export function solve(net) {
     else if (element.kind === "diode") {
       const on = conducting.get(element.id);
       amps[element.id] = on ? (across - element.volts) / element.ohms
-                            : across / OFF_OHMS;
+                            : across / (element.offOhms ?? OFF_OHMS);
     }
   }
   return { ok: true, volts: nodeVoltage, amps, passes, net,
@@ -411,11 +418,14 @@ function groups(elements, on, fixed) {
     //: Whether `one` can move `other` by a way that does not run through
     //: `past`: two ends of one part move together where it does (OH-500).
     //: Nor through the element `but`, where that is what does the moving
-    //: (OH-515).
-    around: (one, other, past, but) => {
+    //: (OH-515), nor through its other end `end`: what it raises at one end it
+    //: lowers at the other, and all that lies beyond that one (OH-529).
+    around: (one, other, past, but, end) => {
       const ways = nets();
       for (const { id, a, b } of links) {
-        if (id !== but && a !== past && b !== past) ways.join(String(a), String(b));
+        if (id !== but && ![a, b].some((node) => node === past || node === end)) {
+          ways.join(String(a), String(b));
+        }
       }
       return ways.find(String(one)) === ways.find(String(other));
     },
@@ -645,12 +655,15 @@ export function analyse(bench) {
       // Bourns' own pinout. `POT_TRAVEL` places the wiper; either half at
       // zero would be a short the solver handles like any other resistor.
       const wiper = nodeOf(terminalKey(index, names[1]));
+      const least = model.ohmsLow ?? 0;
       elements.push({ kind: "resistor", id: `part:${index}:aw`,
                       a: nodeOf(terminalKey(index, names[0])), b: wiper,
-                      ohms: model.ohms * POT_TRAVEL });
+                      ohms: model.ohms * POT_TRAVEL,
+                      leastOhms: least * POT_TRAVEL });
       elements.push({ kind: "resistor", id: `part:${index}:wb`,
                       a: wiper, b: nodeOf(terminalKey(index, names[2])),
-                      ohms: model.ohms * (1 - POT_TRAVEL) });
+                      ohms: model.ohms * (1 - POT_TRAVEL),
+                      leastOhms: least * (1 - POT_TRAVEL) });
       continue;
     }
     // **An I2C device stamps nothing** (OH-161 step 5): its pins are high
@@ -675,7 +688,7 @@ export function analyse(bench) {
       // suppressed the current through every LED beside it -- the exact
       // opposite of what a current-limiting resistor is for.
       elements.push({ kind: "resistor", id: `part:${index}`, a, b,
-                      ohms: model.ohms });
+                      ohms: model.ohms, leastOhms: model.ohmsLow ?? 0 });
     } else {
       // No model, or one that is neither a diode nor a resistance, is a part
       // whose behaviour nobody has stated, whatever else it says about itself.
@@ -734,12 +747,15 @@ export function analyse(bench) {
   //: out, because what they leak is no current: all that is left then is what
   //: `GMIN` takes, at under 20 V a node. No floor on what was solved with them
   //: will do: across 1 ohm a part with no model carries less than they may leak,
-  //: of a current it could take all of (OH-525).
+  //: of a current it could take all of (OH-525). Only `solved`'s own diodes are
+  //: left out: `leastAmps` solves resistances as diodes too, and what one of
+  //: those carries while it is "off" is a current (OH-529).
   const unleaked = new Map();
   const carries = ({ id }, at = solved) => {
     if (!unleaked.has(at)) {
       unleaked.set(at, solve({ ...at.net, elements: at.net.elements.filter((element) =>
-        element.kind !== "diode" || at.on[element.id]) }));
+        element.kind !== "diode" || at.on[element.id]
+        || !(element.id in solved.on)) }));
     }
     const { ok, amps } = unleaked.get(at);
     return !ok || Math.abs(amps[id]) > 20 * GMIN * count;
@@ -749,15 +765,16 @@ export function analyse(bench) {
     || standIns.some((part) => carries(part, by)
       && (grouped.moves(part.a, node) || grouped.moves(part.b, node)));
   //: **What is left from node `a` to node `b` when other pins are stronger**
-  //: (OH-500) **and other diodes drop less** (OH-515). `amps` was solved with
-  //: every pin at its datasheet's worst and every diode at the top of its
-  //: bands, and either one, better than that, leaves less of it where it
-  //: raises `b` or lowers `a` by a way that does not run through the other
-  //: end. So those pins are solved again at next to no resistance and those
-  //: diodes at the bottom of their bands, or at nothing where a model states
-  //: no bottom, and `read` takes the current from that. A pin stated only as
-  //: typical may be the weaker one too, so where that leaves less it is solved
-  //: at next to no drive. `own` is the pin or the element whose current it is.
+  //: (OH-500), **other diodes drop less** (OH-515) **and other resistances are
+  //: smaller** (OH-529). `amps` was solved with every pin at its datasheet's
+  //: worst and every part at the top of its bands, and any of them, better than
+  //: that, leaves less of it where it raises `b` or lowers `a` by a way that
+  //: does not run through the other end. So those pins are solved again at next
+  //: to no resistance and those parts at the bottom of their bands, or at
+  //: nothing where a model states no bottom, and `read` takes the current from
+  //: that. A pin stated only as typical may be the weaker one too, so where that
+  //: leaves less it is solved at next to no drive. `own` is the pin or the
+  //: element whose current it is.
   //:
   //: Null where no minimum is known: one of them moves both ends by ways of
   //: their own, a part with no model carries current once they are moved, or
@@ -767,14 +784,24 @@ export function analyse(bench) {
   //: diode lowers its anode and raises its cathode, one that is off too: it
   //: may conduct at the bottom of its bands. No node moves further than the
   //: two it joins, so one that shares an end with the part moves that end most.
+  //:
+  //: A resistance does what a diode does, the way its current runs, and that
+  //: way may turn as the others move. So it is solved as a diode of no drop
+  //: that points the way which leaves less, at the bottom of its band while it
+  //: is on and at the top while it is off: no value in between leaves less,
+  //: whichever way the current runs. A trimmer's halves are taken apart from
+  //: each other, which can only leave less than the real one, whose two are off
+  //: by the same part.
   const over = new Set(elements.filter(({ kind, volts }) =>
     kind === "source" && volts > supply.volts).map(({ a }) => a));
   const beside = elements.flatMap(({ a, b }) =>
     (over.has(a) ? [b] : over.has(b) ? [a] : []));
   const above = (node) => beside.some((at) => grouped.moves(at, node));
   const leastAmps = (amps, a, b, read, own) => {
-    //: How many times stronger each pin is taken, and the diodes taken better.
+    //: How many times stronger each pin is taken, and what each part is
+    //: solved as instead.
     const taken = new Map();
+    const better = new Map();
     for (const { name, state } of bench.pads) {
       if ((state !== "high" && state !== "low") || name === own) continue;
       const at = nodeOf(`pad:${name}`);
@@ -787,23 +814,25 @@ export function analyse(bench) {
       const times = less ? 1e6 : 1e-6;
       taken.set(`pin:${name}`, times).set(`drive:${name}`, times);
     }
-    for (const { kind, id, a: anode, b: cathode } of elements) {
-      if (kind !== "diode" || id === own || anode === cathode) continue;
-      const less = anode !== b && cathode !== a
-        && (grouped.around(anode, a, b, id) || grouped.around(cathode, b, a, id));
-      const more = anode !== a && cathode !== b
-        && (grouped.around(anode, b, a, id) || grouped.around(cathode, a, b, id));
+    for (const element of elements) {
+      const { id, a: one, b: two, ohms, leastOhms } = element;
+      const diode = element.kind === "diode";
+      if ((!diode && !(leastOhms < ohms)) || id === own || one === two) continue;
+      const less = one !== b && two !== a
+        && (grouped.around(one, a, b, id, two) || grouped.around(two, b, a, id, one));
+      const more = one !== a && two !== b
+        && (grouped.around(one, b, a, id, two) || grouped.around(two, a, b, id, one));
       if (less && more) return null;
-      if (less) taken.set(id, 1e6);
+      const best = { ...element, kind: "diode", volts: element.leastVolts ?? 0,
+                     ohms: leastOhms || ohms / 1e6 };
+      if (diode) { if (less) better.set(id, best); continue; }
+      if (less) better.set(id, { ...best, offOhms: ohms });
+      if (more) better.set(id, { ...best, offOhms: ohms, a: two, b: one });
     }
-    if (!taken.size) return amps;
+    if (!taken.size && !better.size) return amps;
     const again = solve({ nodes: count, elements: elements.map((element) => {
       const times = taken.get(element.id);
-      if (times === undefined) return element;
-      if (element.kind === "diode") {
-        return { ...element, volts: element.leastVolts ?? 0,
-                 ohms: element.leastOhms ?? element.ohms / times };
-      }
+      if (times === undefined) return better.get(element.id) ?? element;
       return element.kind === "current" ? { ...element, amps: element.amps * times }
                                         : { ...element, ohms: element.ohms / times };
     }) });
diff --git a/webui/static/parts.js b/webui/static/parts.js
index 26069c41..d3607f9a 100644
--- a/webui/static/parts.js
+++ b/webui/static/parts.js
@@ -254,6 +254,9 @@ function electricalOf(extras) {
     //: `test_circuit.py`'s `JS_NAME` now checks every published number has a
     //: spelling here.
     ohms: spec.ohms,
+    //: The bottom of the same tolerance band, like the two `Low` ends above
+    //: (OH-529).
+    ohmsLow: spec.ohms_low,
     ratedAmps: spec.rated_amps,
     //: The only number that can license "destroyed". Absent for a part whose
     //: datasheet publishes no absolute maximum, and then nothing here will
```

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-515 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-161 to stop claiming webui/static/parts.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
