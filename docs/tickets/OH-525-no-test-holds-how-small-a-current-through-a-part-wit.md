---
id: OH-525
title: No test holds how small a current through a part with no model may be ignored
status: blocked
priority: P2
owner: worker/oh-525
created: '2026-12-25'
---

Found in OH-516 by its reviewer; the line is OH-488's. `noMinimum` in webui/static/circuit.js ignores a part with no model that carries 1e-7 A or less, which is what a diode that is off can leak. Raise that to 1e-4 and all of tests/webui/test_circuit.py still passes, while 20,000 random benches give 162 currents, each said as a minimum, that a real value for the part would undercut. Needs: a bench in the tests where the part with no model carries between 1e-7 and 1e-4 A and the part beside it must not be given a current. Done when a test in tests/webui/test_circuit.py fails with 1e-4 and passes with 1e-7. Take it after OH-516. Files it needs: tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-25:** Found by OH-516's reviewer on the patches that stand on OH-471's: the floor can also let a false "at least" through, so 1e-7 A may be wrong as well as untested. On the Uno supply, with a pull-up of 20 to 50 kohm: 13 an input with its pull-up on, 1 ohm from 3V3 to 13, and a buzzer with no model across the 1 ohm. The 1 ohm is told "at least 0.03 mA through it; too little to draw as lit". With 0.002 ohm where the buzzer is it carries next to nothing, as the 1 ohm leaves so few volts across the stand-in that it carries under 1e-7 A. It needs a resistance under about 10 ohm across the part with no model, and gives no `amps` and no verdict there. Judging the volts across the stand-in, or a floor just above what the solver leaves of 0, would close it. The same bench belongs in the test.

**Note 2026-12-25:** Skipped by batch-oh-524 and set P2, nothing changed. noMinimum is not on origin/master (no match in webui/static/circuit.js): it arrives with OH-488's patch, which waits for OH-161, so no test can be shown to fail at 1e-4 and pass at 1e-7 yet, in test_circuit.py (claimed by OH-161) or in a new file. It becomes one test once OH-488 is in.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [x] A new test in tests/webui/test_circuit.py gives a bench where the part with no model carries between 1e-7 and 1e-4 A and the part beside it must be given no current and no minimum; it passes with the patch and fails with the floor in `noMinimum` at 1e-4
- [x] The bench of the first note (a pull-up through 1 ohm with a buzzer with no model across it) tells no "at least" over OH-471, in a test that fails on the code before
- [x] A part with no model that carries nothing, a leg on nothing or a diode in series that is off, still hides nothing, and the tests of OH-488, OH-486 and OH-516 still pass
- [x] On random benches with a part with no model, no "at least" and no "destroyed" is left that some value tried for that part makes false, counted before and after
- [x] The change applies over the patches it stands on and over the others waiting for the same files, failing nothing there that they do not already fail
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies after the patches it stands on and its tests pass from it

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files.

## Where it stands, 2026-12-25

**The fixed 1e-7 A is gone, because no fixed figure is right there.** Across 1 ohm, a part with no model solved at 1000 ohms can carry under 1e-7 A of a current that the real part could take all of. So `noMinimum` in `webui/static/circuit.js` now asks a second solution of the same net, with the diodes that are off left out. Nothing leaks there, so whatever the part with no model carries beyond what `GMIN` lets go at the nodes is a real current, and it is counted. `solve` returns the `net` it was given for this, and the second solution is kept, so each is made once.

The first form of the fix compared the current with the sum of what the off diodes leak. Review found that too coarse: 30 LEDs the wrong way round elsewhere on the bench leak more than the current in question, and the false minimum came back. The new test holds that bench.

The ticket asked for a test that passes with 1e-7. The first note showed that 1e-7 is itself wrong, so the tests here fail with it as well as with 1e-4.

| bench on the Uno | told before | told now | with 0.002 ohm for the part |
|---|---|---|---|
| 5 V, 231 ohm, then 1 ohm with a buzzer with no model across it (20 uA in the buzzer) | nothing | nothing | the 1 ohm carries under 0.1 mA |
| 5 V, 8 kohm, then 0.1 ohm with the buzzer across it (62 nA) | "at least 0.62 mA through it" | nothing | the same |
| the same with 0.001 ohm (0.62 nA) | "at least 0.62 mA through it" | nothing | the same, with 2 microohms for the part |
| the same with 30 LEDs the wrong way round from 5V to GND | "at least 0.62 mA through it" | nothing | the same |
| 13 pulled up through 1 ohm from 3V3, the buzzer across the 1 ohm (34 nA), over OH-471 | "at least 0.03 mA through it; too little to draw as lit" | nothing | no minimum |
| three LEDs the wrong way round in front of the buzzer (7.5 nA leaked), a lit LED on the same pin | "at least 9.3 mA" | "at least 9.3 mA" | |

"Nothing" is the row saying the part is in a circuit with a part that has no published electrical model.

**What it costs.** A few true minimums go too, where the part with no model carries a tiny current and no value tried for it would have made the minimum false: see the "told" columns below. The ones looked at have a resistor of 10 ohms or less beside it. With the values a kit has, none went. The second solve costs little: the reviewer timed 20 parts over OH-471 at 4.5 ms, against 4.1 before.

### The tests fail without it

Each of these changes to `carries` fails at least one test in `test_circuit.py`, on both trees: a floor of 1e-4 or of 1e-7 on the first solution, the summed leak of the first form, a floor of 1e-7 on the second solution, the off diodes kept in the second solution, every diode left out of it, no allowance for `GMIN`, the sign of the current kept, always true, always false, and one second solution shared by all. Floors of 5e-8, 1e-8 and 1e-9 on the second solution, and ten times the allowance for `GMIN`, fail the bench with 0.001 ohm and nothing else: before the last review that bench was not there, and they passed.

### Random benches

50 s a run, each bench solved again with the part with no model at other values from 1 mohm to 10 Mohm. "Small" puts resistors of a few ohms and less beside it, which is where the fault is. "LEDs" adds up to 40 the wrong way round between the rails.

| tree | benches | false "at least", before | after | "at least" told, before | after |
|---|---|---|---|---|---|
| `oh-525-owner`, small, LEDs, seed 101 | 6,218 | 5 | 0 | 7,549 | 7,531 |
| the same, seed 102 | 5,871 | 6 | 0 | 7,384 | 7,352 |
| the same without the LEDs, seed 7 | 12,178 | 11 | 0 | 20,249 | 20,187 |
| the same, kit values | 11,595 | 0 | 0 | 19,750 | 19,750 |
| over OH-471, small, LEDs, seed 101 | 1,750 | 17 | 0 | 2,292 | 2,248 |
| the same, seed 102 | 1,745 | 9 | 0 | 2,143 | 2,124 |
| the same without the LEDs, seed 7 | 2,429 | 10 | 0 | 4,162 | 4,128 |
| the same, kit values | 2,270 | 0 | 0 | 4,038 | 4,038 |

No false "Destroyed" was seen, before or after.

### Over the patches waiting for the same files

| commit | on | `test_circuit.py` |
|---|---|---|
| `oh-525-owner` a06e929b | `oh-523-owner` c035824c | 113 passed |
| `oh-525-over-523-over-491` a52865bb | `oh-523-over-491` 41935c65 | 140 passed |
| `oh-525-over-523-over-493` b31470fc | `oh-523-over-493` 05dddade | 147 passed |
| `oh-525-over-523-over-471` 064479c0 | `oh-523-over-471` 40d82d63 | 141 passed |
| `oh-525-over-520-over-523-over-471` 403106bc | `oh-520-over-523-over-471` 7254c031 | 144 passed |
| `oh-525-over-517` 8e009210 | `oh-517-owner` 863a41e3 | 107 passed |
| `oh-525-over-517-over-514` f3a4e73f | `oh-517-over-514` deff8f10 | 111 passed |
| `oh-525-over-517-over-471` 5691ec66 | `oh-517-over-471` 2313352f | 136 passed |
| `oh-525-over-517-over-471-over-514` 0155a63c | `oh-517-over-471-over-514` c7057f68 | 140 passed |

On each, only the new tests were added to what passed before. The four over OH-517 were resolved by hand: OH-517 has a `carries` of its own, which keeps its arguments, `({ id }, at = solved)` or `({ id }, solves = [solved, strongest])`, and takes the body of this one.

Of the 54 local branches that have `noMinimum`, the patch applies as it is to 21 with nothing new failing, OH-510's, OH-521's, OH-522's and OH-531's over OH-515 among them. **It needs OH-516 or OH-515 first.** (That was run at 2a5668b7, before the last changes, to a comment and to a test.) On 6 that have neither it applies, and its first test fails, since that test asks for a figure those trees do not give. The other 27 conflict: the four over OH-517, and 23 older ones without OH-515 and OH-516.

All of `tests/webui`, one process a file: 1,025 passed and none failed on `oh-525-owner`; 1,067 passed and 3 failed on `oh-525-over-520-over-523-over-471`, two in `test_bench_board_change.py` and `test_what_an_uno_cannot_hold_does_not_stop_a_button_beside_it`. The same three fail on `oh-520-over-523-over-471` without the patch. `ruff` was not run, since the environment used has none.

### Review

Two opus reviewers who did not write the change approved it, an architect and a code reviewer, at 2a5668b7 and 7fc0d4b5. Since then only the comment on what `solve` returns and one bench of the test have changed. Review of the first form had found the 30 LEDs above. Each ran random benches of their own, some with the LEDs between the rails: every false "at least" on the code before was gone, and no false "Destroyed" was seen. The code reviewer counted between 0.2% and 1.1% of the minimums told before as withheld though no value tried made them false, and none with 231 ohm resistors only. They also solved 102,541 nets again with the off diodes at 1e14 ohms, which gave the same answer about each part with no model as the second solution does. That holds where a diode turns on or off between the two solutions.

One small thing is left, which the reviewer called optional. No test holds what `carries` says when the second solution fails, which is that the part does carry. That needs a loop on nothing else with a resistor of 3e-5 ohm or less in it, and the page then withholds a minimum that is true.

The architect role looked again at the published branches, this time on sonnet, approved the code and both resolutions over OH-517, and found that the tests let a floor of 5e-8 A through. The bench with 0.001 ohm is the answer to that. It approved that bench too, at a06e929b and 403106bc. It would also have the test ask that the "real" answers start with "no current", since `amps` is null where a solve fails as well; all four do start so.

## To land it

1. OH-161 has to give back `webui/static/circuit.js` and `tests/webui/test_circuit.py`. Claim both.
2. It goes on after OH-474, OH-483, OH-482, OH-488, OH-486, OH-500, OH-514, OH-516, OH-515 and OH-523, and before OH-517, OH-524 and OH-527. OH-527, OH-529 and OH-543 are being written on top of it.
3. Without OH-471, take `oh-525-owner`, the first patch. On 2026-12-25 it went on after those ten commits on origin/master 588cf460 with no conflict, and `test_circuit.py` passed, 113 tests.
4. With OH-471 in, take the second patch, which adds the pull-up bench: `oh-525-over-523-over-471`, or `oh-525-over-520-over-523-over-471` once OH-520 is in. If OH-471 lands after this one, bring that test, `test_a_part_with_no_model_across_a_pulled_up_resistor_leaves_no_minimum`, with it, and let `noMinimum` ask `solves.some((at) => carries(at, id))` in place of `carries(at, id)`, with `solves = [solved, strongest]`.
5. If OH-517 landed first, take its row of the table.
6. OH-517 conflicts with this one in `carries`, which OH-524 then uses. Both are resolved on top of it, in that order: `oh-525-then-517-then-524` ca1d6d8d (115 tests pass) and, over OH-471 and OH-520, `oh-525-over-520-over-471-then-517-then-524` a62fcd94 (147 pass). Take their last two commits in place of OH-517's and OH-524's own. The architect reviewed both resolutions. OH-524's ticket still says `carries` compares with `leaked(at)`; that was the first form of this fix and is gone.

## The patch

On `oh-523-owner`, c035824c.

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 720c52ae..6e9faff1 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -1821,6 +1821,54 @@ def test_a_part_with_no_model_leaves_no_minimum_it_could_lower(tmp_path):
             assert reason == "at least 6.3 mA through it", (case, said)
 
 
+def test_a_part_with_no_model_that_carries_next_to_nothing_can_still_hide_a_current(tmp_path):
+    """**A small current through a part with no model is one all the same**
+    (OH-525). Across 1 ohm that carries 21 mA it takes 0.02 mA of them at the
+    1000 ohms it is solved at, with 0.62 mA across 0.1 ohm it takes 62 nA, and
+    across 0.001 ohm 0.62 nA: a 500th of those ohms in its place leaves next to
+    nothing in the part beside it, so none is told what it carries. Nor is it
+    with 30 LEDs the wrong way round from 5V to GND, which leak more than that
+    and none of it here.
+
+    What off diodes leak into it is no current. Three LEDs the wrong way round
+    in front of it leak 7.5 nA through it and hide nothing of the LED on the
+    same pin."""
+    got = run(tmp_path, """
+        const ohms = (value) => ({label: "R", terminals: ["lead A", "lead B"],
+                                  model: {kind: "resistor", ohms: value}});
+        const buzzer = {label: "12 mm buzzer", terminals: ["lead A", "lead B"],
+                        model: null};
+        const pads = [...PADS, {name: "10", state: "input"}];
+        const at = (part, terminal, pad) => ({pad, part, terminal});
+        const say = (parts, wires) => analyse({supply: UNO, pads, parts, wires})
+          .parts.map(({reason, amps}) => ({reason, amps: amps ?? null}));
+        const beside = (series, value, leds, third) => say(
+          [ohms(series), ohms(value), third, ...Array(leds).fill(LED)],
+          [at(0, "lead A", "5V"), at(0, "lead B", "11"),
+           at(1, "lead A", "11"), at(1, "lead B", "GND"),
+           at(2, "lead A", "11"), at(2, "lead B", "GND"),
+           ...Array(leds).fill().flatMap((_, led) => [
+             at(3 + led, "cathode", "5V"), at(3 + led, "anode", "GND")])])[1];
+        const benches = [[231, 1, 0], [8000, 0.1, 0], [8000, 0.001, 0], [8000, 0.1, 30]];
+        const off = [1, 2, 3];
+        console.log(JSON.stringify({
+          hidden: benches.map((bench) => beside(...bench, buzzer)),
+          real: benches.map((bench) => beside(...bench, ohms(bench[1] / 500))),
+          leaks: say([LED, LED, LED, LED, buzzer, RESISTOR],
+            [at(5, "lead A", "13"), at(5, "lead B", "10"),
+             at(0, "anode", "10"), at(0, "cathode", "GND"),
+             ...off.flatMap((part) => [at(part, "cathode", "10"), at(part, "anode", "11")]),
+             at(4, "lead A", "11"), at(4, "lead B", "GND")])[0],
+        }));
+    """)
+    for beside, real in zip(got["hidden"], got["real"], strict=True):
+        assert beside["reason"].startswith("in a circuit with a part that has no "), beside
+        assert beside["amps"] is None, beside
+        # What the part beside it carries where it is nearly a short.
+        assert real["amps"] is None or real["amps"] < 0.0001, real
+    assert got["leaks"]["reason"] == "at least 9.3 mA through it", got["leaks"]
+
+
 def test_a_part_beside_one_with_no_model_is_not_told_why_it_is_off(tmp_path):
     """**A made-up value decides no part's answer** (OH-486). A buzzer with no
     model from 3V3 to a node, and an LED and 1 kohm from the node to GND: the
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 4060f4c1..2dbe148a 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -232,16 +232,16 @@ function gauss(A, z) {
  *   `{kind: "diode",    id, a, b, volts, ohms}`  -- a is the anode; `analyse`
  *      adds `leastVolts` and `leastOhms`, which nothing here reads
  *
- * Returns `{ok, volts, amps, passes, on}`; `volts` is indexed by node, `amps`
- * is a plain object keyed by element id, and `on` says which diodes conduct,
- * keyed the same way.
+ * Returns `{ok, volts, amps, passes, net, on}`; `volts` is indexed by node,
+ * `amps` is a plain object keyed by element id, `net` is what was solved, and
+ * `on` says which diodes conduct, keyed by their ids.
  */
 export function solve(net) {
   const sources = net.elements.filter((e) => e.kind === "source");
   const size = net.nodes - 1 + sources.length;
   if (size <= 0) {
     return { ok: true, volts: new Float64Array(net.nodes), amps: {}, passes: 0,
-             on: {} };
+             net, on: {} };
   }
   // Which diodes are conducting. All off to begin with, because that is the
   // one starting point that does not depend on the order the parts were
@@ -335,7 +335,7 @@ export function solve(net) {
                             : across / OFF_OHMS;
     }
   }
-  return { ok: true, volts: nodeVoltage, amps, passes,
+  return { ok: true, volts: nodeVoltage, amps, passes, net,
            on: Object.fromEntries(conducting) };
 }
 
@@ -723,11 +723,24 @@ export function analyse(bench) {
   //: The ones that can make "at least" false (OH-488): every such pad, and a
   //: part with no model only where it carries current. One that carries none
   //: has no voltage across it, so the same solution holds whatever its value.
-  //: The floor is above what an off diode leaks through `OFF_OHMS`, nanoamps.
-  const noMinimum = (node, { amps } = solved) =>
-    blindPads.some((at) => grouped.moves(at, node))
-    || standIns.some(({ id, a, b }) => Math.abs(amps[id]) > 1e-7
-      && (grouped.moves(a, node) || grouped.moves(b, node)));
+  //: Carrying is asked of the same solution with the diodes that are off left
+  //: out, because what they leak is no current: all that is left then is what
+  //: `GMIN` takes, at under 20 V a node. No floor on what was solved with them
+  //: will do: across 1 ohm a part with no model carries less than they may leak,
+  //: of a current it could take all of (OH-525).
+  const unleaked = new Map();
+  const carries = (at, id) => {
+    if (!unleaked.has(at)) {
+      unleaked.set(at, solve({ ...at.net, elements: at.net.elements.filter((element) =>
+        element.kind !== "diode" || at.on[element.id]) }));
+    }
+    const { ok, amps } = unleaked.get(at);
+    return !ok || Math.abs(amps[id]) > 20 * GMIN * count;
+  };
+  const noMinimum = (node, at = solved) =>
+    blindPads.some((pad) => grouped.moves(pad, node))
+    || standIns.some(({ id, a, b }) =>
+      (grouped.moves(a, node) || grouped.moves(b, node)) && carries(at, id));
   //: **What is left from node `a` to node `b` when other pins are stronger**
   //: (OH-500) **and other diodes drop less** (OH-515). `amps` was solved with
   //: every pin at its datasheet's worst and every diode at the top of its
```

## The patch over OH-471

On `oh-520-over-523-over-471`, 7254c031. It also applies to `oh-523-over-471`, 40d82d63, as it is.

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 790f232f..17e10589 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -1865,6 +1865,79 @@ def test_a_part_with_no_model_leaves_no_minimum_it_could_lower(tmp_path):
             assert reason == "at least 6.3 mA through it", (case, said)
 
 
+def test_a_part_with_no_model_that_carries_next_to_nothing_can_still_hide_a_current(tmp_path):
+    """**A small current through a part with no model is one all the same**
+    (OH-525). Across 1 ohm that carries 21 mA it takes 0.02 mA of them at the
+    1000 ohms it is solved at, with 0.62 mA across 0.1 ohm it takes 62 nA, and
+    across 0.001 ohm 0.62 nA: a 500th of those ohms in its place leaves next to
+    nothing in the part beside it, so none is told what it carries. Nor is it
+    with 30 LEDs the wrong way round from 5V to GND, which leak more than that
+    and none of it here.
+
+    What off diodes leak into it is no current. Three LEDs the wrong way round
+    in front of it leak 7.5 nA through it and hide nothing of the LED on the
+    same pin."""
+    got = run(tmp_path, """
+        const ohms = (value) => ({label: "R", terminals: ["lead A", "lead B"],
+                                  model: {kind: "resistor", ohms: value}});
+        const buzzer = {label: "12 mm buzzer", terminals: ["lead A", "lead B"],
+                        model: null};
+        const pads = [...PADS, {name: "10", state: "input"}];
+        const at = (part, terminal, pad) => ({pad, part, terminal});
+        const say = (parts, wires) => analyse({supply: UNO, pads, parts, wires})
+          .parts.map(({reason, amps}) => ({reason, amps: amps ?? null}));
+        const beside = (series, value, leds, third) => say(
+          [ohms(series), ohms(value), third, ...Array(leds).fill(LED)],
+          [at(0, "lead A", "5V"), at(0, "lead B", "11"),
+           at(1, "lead A", "11"), at(1, "lead B", "GND"),
+           at(2, "lead A", "11"), at(2, "lead B", "GND"),
+           ...Array(leds).fill().flatMap((_, led) => [
+             at(3 + led, "cathode", "5V"), at(3 + led, "anode", "GND")])])[1];
+        const benches = [[231, 1, 0], [8000, 0.1, 0], [8000, 0.001, 0], [8000, 0.1, 30]];
+        const off = [1, 2, 3];
+        console.log(JSON.stringify({
+          hidden: benches.map((bench) => beside(...bench, buzzer)),
+          real: benches.map((bench) => beside(...bench, ohms(bench[1] / 500))),
+          leaks: say([LED, LED, LED, LED, buzzer, RESISTOR],
+            [at(5, "lead A", "13"), at(5, "lead B", "10"),
+             at(0, "anode", "10"), at(0, "cathode", "GND"),
+             ...off.flatMap((part) => [at(part, "cathode", "10"), at(part, "anode", "11")]),
+             at(4, "lead A", "11"), at(4, "lead B", "GND")])[0],
+        }));
+    """)
+    for beside, real in zip(got["hidden"], got["real"], strict=True):
+        assert beside["reason"].startswith("in a circuit with a part that has no "), beside
+        assert beside["amps"] is None, beside
+        # What the part beside it carries where it is nearly a short.
+        assert real["amps"] is None or real["amps"] < 0.0001, real
+    assert got["leaks"]["reason"] == "at least 9.3 mA through it", got["leaks"]
+
+
+def test_a_part_with_no_model_across_a_pulled_up_resistor_leaves_no_minimum(tmp_path):
+    """**Nor is a part too faint to draw told a minimum there** (OH-525). 13
+    pulls itself up through 1 ohm from 3V3, with a buzzer with no model across
+    the 1 ohm, which was told "at least 0.03 mA through it; too little to draw
+    as lit": the 34 nA in the buzzer was taken for a leak, and 0.002 ohm in
+    its place leaves the 1 ohm none of it."""
+    got = run(tmp_path, """
+        const ohms = (value) => ({label: "R", terminals: ["lead A", "lead B"],
+                                  model: {kind: "resistor", ohms: value}});
+        const pads = PADS.map((pad) => pad.name === "13"
+          ? {...pad, state: "input", pullUp: true} : pad);
+        const say = (...parts) => analyse({supply: UNO, pads, parts,
+          wires: parts.flatMap((_, part) => [{pad: "3V3", part, terminal: "lead A"},
+                                             {pad: "13", part, terminal: "lead B"}])})
+          .parts[0].reason;
+        console.log(JSON.stringify({
+          alone: say(ohms(1)), real: say(ohms(1), ohms(0.002)),
+          buzzer: say(ohms(1), {...ohms(0), model: null}),
+        }));
+    """)
+    assert got["alone"].startswith("at least 0.03 mA through it"), got
+    assert "at least" not in got["real"], got
+    assert got["buzzer"].startswith("in a circuit with a part that has no "), got
+
+
 def test_a_part_beside_one_with_no_model_is_not_told_why_it_is_off(tmp_path):
     """**A made-up value decides no part's answer** (OH-486). A buzzer with no
     model from 3V3 to a node, and an LED and 1 kohm from the node to GND: the
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 2e88c94a..83b74da8 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -265,16 +265,16 @@ function gauss(A, z) {
  *   `{kind: "diode",    id, a, b, volts, ohms}`  -- a is the anode; `analyse`
  *      adds `leastVolts` and `leastOhms`, which nothing here reads
  *
- * Returns `{ok, volts, amps, passes, on}`; `volts` is indexed by node, `amps`
- * is a plain object keyed by element id, and `on` says which diodes conduct,
- * keyed the same way.
+ * Returns `{ok, volts, amps, passes, net, on}`; `volts` is indexed by node,
+ * `amps` is a plain object keyed by element id, `net` is what was solved, and
+ * `on` says which diodes conduct, keyed by their ids.
  */
 export function solve(net) {
   const sources = net.elements.filter((e) => e.kind === "source");
   const size = net.nodes - 1 + sources.length;
   if (size <= 0) {
     return { ok: true, volts: new Float64Array(net.nodes), amps: {}, passes: 0,
-             on: {} };
+             net, on: {} };
   }
   // Which diodes are conducting. All off to begin with, because that is the
   // one starting point that does not depend on the order the parts were
@@ -368,7 +368,7 @@ export function solve(net) {
                             : across / OFF_OHMS;
     }
   }
-  return { ok: true, volts: nodeVoltage, amps, passes,
+  return { ok: true, volts: nodeVoltage, amps, passes, net,
            on: Object.fromEntries(conducting) };
 }
 
@@ -799,14 +799,27 @@ export function analyse(bench) {
   //: The ones that can make "at least" false (OH-488): every such pad, and a
   //: part with no model only where it carries current. One that carries none
   //: has no voltage across it, so the same solution holds whatever its value.
-  //: The floor is above what an off diode leaks through `OFF_OHMS`, nanoamps.
+  //: Carrying is asked of the same solution with the diodes that are off left
+  //: out, because what they leak is no current: all that is left then is what
+  //: `GMIN` takes, at under 20 V a node. No floor on what was solved with them
+  //: will do: across 1 ohm a part with no model carries less than they may leak,
+  //: of a current it could take all of (OH-525).
+  const unleaked = new Map();
+  const carries = (at, id) => {
+    if (!unleaked.has(at)) {
+      unleaked.set(at, solve({ ...at.net, elements: at.net.elements.filter((element) =>
+        element.kind !== "diode" || at.on[element.id]) }));
+    }
+    const { ok, amps } = unleaked.get(at);
+    return !ok || Math.abs(amps[id]) > 20 * GMIN * count;
+  };
   //: At either of the pull-ups' figures: one may light what the other does not
   //: (OH-471), and what is stated is the least of both.
   const noMinimum = (node, solves = [solved, strongest]) =>
     blindPads.some((at) => grouped.moves(at, node))
     || standIns.some(({ id, a, b }) =>
-      solves.some(({ amps }) => Math.abs(amps[id]) > 1e-7)
-      && (grouped.moves(a, node) || grouped.moves(b, node)));
+      (grouped.moves(a, node) || grouped.moves(b, node))
+      && solves.some((at) => carries(at, id)));
   //: **What is left from node `a` to node `b` when other pins are stronger**
   //: (OH-500) **and other diodes drop less** (OH-515). `amps` was solved with
   //: every pin at its datasheet's worst and every diode at the top of its
```

**Note 2026-12-25:** Waits for OH-161 to give back its files, and goes on after OH-474, OH-483, OH-482, OH-488, OH-486, OH-500, OH-514, OH-516, OH-515 and OH-523. The local branches are `oh-525-owner` at a06e929b (on `oh-523-owner`) and `oh-525-over-520-over-523-over-471` at 403106bc (on `oh-520-over-523-over-471`), with the others in the table above. Files: webui/static/circuit.js and tests/webui/test_circuit.py.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-474 to be done, OH-483 to be done, OH-482 to be done, OH-488 to be done, OH-486 to be done, OH-500 to be done, OH-514 to be done, OH-516 to be done, OH-515 to be done, OH-523 to be done, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
