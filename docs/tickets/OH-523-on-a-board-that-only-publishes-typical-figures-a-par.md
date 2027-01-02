---
id: OH-523
title: On a board that only publishes typical figures, a part is told at least a current
  that a weaker pin would undercut
status: blocked
priority: P2
owner: worker/oh-523
created: '2026-12-25'
---

Found in OH-516 by its reviewer. It is so with OH-500's patch, with or without OH-516's. `analyse` in webui/static/circuit.js says "at least" of a part between a rail and a node that has no pin of its own, on a board whose `supply` is `typical`. A typical pin may be weaker than its figure as well as stronger, so that is not a minimum. Measured under node on the ESP32-C3 the tests use (3.3 V, 33 ohm source, 35.4 ohm sink, typical), D10 high, D9 low, D1 input: LED (2.2 V, 30 ohm) from 3V3_OUT to D1, 10 ohm from D1 to GND, a second LED from D9 to D1, 10 ohm from D10 to D9. The first LED solves as 26.96 mA with D10 as strong as OH-500 allows, and is told "at least 27 mA through it" (26 once OH-514 rounds it down). With D9's sink also at twice its resistance, D9 rises, the second LED lights and the first solves as 25.25 mA. OH-500 tries the pins stronger and never weaker. Needs: where a typical pin being weaker can lower a part's current, the figure is said as typical ("about") or not at all, and a part no typical pin can move still gets "at least". Done when a test in tests/webui/test_circuit.py gives this bench and one no pin can move, and fails on the code before. Take it after OH-516. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [x] A new test in tests/webui/test_circuit.py gives the bench above: on the typical board the first LED is told no "at least" figure that a weaker pin undercuts, and the test fails on the code before
- [x] A test gives a part on a typical board that no pin can move, which still gets "at least", and the same bench on a board with worst-case figures keeps its words
- [x] On random benches with a typical supply, no "at least" and no "destroyed" is left that some weaker or stronger pin makes false, counted before and after
- [x] The change applies over the patches it stands on, OH-516's last, and over the others waiting for the same files, failing nothing there that they do not already fail
- [x] All of tests/webui passes with the change, or fails only where its base does
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after the patches it stands on and its tests pass from it

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files.

## Where it stands, 2026-12-25

**OH-515's patch carries the fix, and this ticket adds its test.** OH-515 rewrites the same few lines of `leastAmps`, and its worker and this one agreed to keep one rule there: on a board whose `supply` is `typical`, a part is solved again with each other pin at its strongest and, where that leaves less, at next to no drive, and the lowest figure is the one told. A second rule written here did the same work and was dropped. The patch below is one test in `tests/webui/test_circuit.py` and no code. It passes on OH-515's patch with nothing added, and "fails on the code before" in the first milestone means OH-516's code.

On this ticket's bench the first LED was told "at least" 26.96 mA. A weaker D9 leaves it 25.25 mA. It is now told "at least 23 mA", which is what is left with D10 at next to no resistance and D9 at next to no drive (23.16 mA when solved so). So the figure is a true minimum and the words stay, where this ticket had asked for "about" or nothing. The LED across the rails on the same bench keeps "at least" and its "destroyed", and with `typical: false` the first LED keeps its 26.96 mA.

The second LED in the test has the low end of its bands equal to its typical figures, so that only the pins can move it. Without that OH-515's other rule, on the drops of neighbouring diodes, fixes the bench by itself and the test passes with the rule on weaker pins removed.

### The test fails without the rule

| `circuit.js` | the new test |
|---|---|
| OH-516's | fails: 0.026958 A told, 0.025249 A left |
| OH-515's, weaker pins not tried | fails the same way |
| OH-515's, weaker pins tried on a worst-case board too | fails: that board's 26.96 mA is gone |
| OH-515's | passes |

### Random benches on a typical supply

The reviewer's own fuzzer, 25 s each, solving every bench again at weaker and stronger pins. "Tight" means the diodes' low bands equal their typical figures, so only pins move anything; "mixed" means some have the shipped bands.

| `circuit.js` | bands | "at least" told | of them false | false "destroyed" |
|---|---|---|---|---|
| OH-516's | tight | 109,826 | 31 | 2 |
| OH-515's, weaker pins not tried | tight | 96,060 | 24 | 2 |
| OH-515's | tight | 93,872 | 0 | 0 |
| OH-516's | mixed | 68,383 | 441 | 23 |
| OH-515's, weaker pins not tried | mixed | 64,600 | 23 | 0 |
| OH-515's | mixed | 66,461 | 0 | 0 |

Six longer runs, about 1.27 million benches, on OH-515's code: no false "destroyed", and two "at least" figures above the current they should not pass. One is a tie at 30.0000 mA. The other says 4.7 mA where 4.6988 mA is left: the strongest pin is solved at a millionth of its resistance and not at none, which is OH-500's choice. The fuzzer builds no part without an electrical model and no typical board that also states pin ratings.

### Over the patches waiting for the same files

| commit | on | `test_circuit.py` |
|---|---|---|
| `oh-523-owner` c035824c | `oh-515-owner` 04f0ca24 | 112 passed |
| `oh-523-over-471` 40d82d63 | `oh-515-over-471` 7210addb | 139 passed |
| `oh-523-over-491` 41935c65 | `oh-515-over-491` 6cc30872 | 138 passed |
| `oh-523-over-493` 05dddade | `oh-515-over-493` 30b8a769 | 145 passed |

All of `tests/webui` was run on `oh-523-owner` before two lines of the test's docstring were reworded: 1,054 passed, 351 skipped, 4 expected failures, none failed. The patch was also applied to copies of the trees of OH-476, OH-481, OH-492, OH-504 and OH-517 with OH-515's last rule put in. The new test passes on all five. The one failure in each is `test_a_typical_pin_that_could_be_weaker_leaves_no_minimum`, an earlier test of OH-515's that its last commit replaces and those trees still carry.

An opus reviewer who did not write it approved it, after asking for the worst-case board's figure to be checked as a number and for the test's name and docstring to say what it shows. `ruff` was not run, since the environment used has none.

## The patch

On `oh-515-owner`, 04f0ca24. It also applies to the other three bases as it is.

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index e727b6fe..720c52ae 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -2831,6 +2831,49 @@ def test_a_bench_that_does_not_solve_and_a_board_that_reads_nothing_carry_no_vol
     assert got == {"ok": False, "volts": {}, "uno": {}}, got
 
 
+def test_a_typical_pin_beyond_a_diode_that_is_off_leaves_no_false_minimum(tmp_path):
+    """**A pin moves a part through a diode that is off at its typical drive
+    and lit at another** (OH-523). At the C3's typical figures the second LED
+    is off and the first carries 26.96 mA, which was told as "at least"; with
+    D10 at next to no resistance and D9's sink at twice its own, the second
+    lights and the first carries 25.25 mA. It is told at least 23 mA, what is
+    left with D10 so and D9 at next to no drive. The second LED is as good as
+    it gets, so that only the pins move it. The LED across the rails on the
+    same bench is out of every pin's reach and keeps its minimum, and the first
+    LED keeps its 26.96 mA on a board whose figures are the datasheet's worst."""
+    got = run(tmp_path, """
+        const ohms = (value) => ({...RESISTOR, model: {kind: "resistor", ohms: value}});
+        const best = {...LED, model: {...LED.model, forwardVoltsLow: LED.model.forwardVolts,
+                                      seriesOhmsLow: LED.model.seriesOhms}};
+        const on = (more) => analyse({supply: {...C3, ...more}, pads: XIAO,
+          parts: [LED, best, ohms(10), ohms(10), LED], wires: [
+            {pad: "3V3_OUT", part: 0, terminal: "anode"},
+            {pad: "D1", part: 0, terminal: "cathode"},
+            {pad: "D9", part: 1, terminal: "anode"},
+            {pad: "D1", part: 1, terminal: "cathode"},
+            {pad: "D1", part: 2, terminal: "lead A"},
+            {pad: "GND", part: 2, terminal: "lead B"},
+            {pad: "D10", part: 3, terminal: "lead A"},
+            {pad: "D9", part: 3, terminal: "lead B"},
+            {pad: "3V3_OUT", part: 4, terminal: "anode"},
+            {pad: "GND", part: 4, terminal: "cathode"},
+          ]}).parts;
+        console.log(JSON.stringify({
+          typical: on({}), worst: on({typical: false}),
+          real: on({pins: {D10: {sourceOhms: C3.sourceOhms / 1e6},
+                             D9: {sinkOhms: 2 * C3.sinkOhms}}}),
+        }));
+    """)
+    first, second, *_, rails = got["typical"]
+    assert second["drive"] == "off", second
+    assert got["real"][1]["drive"] == "lit", got["real"][1]
+    assert abs(got["real"][0]["amps"] - 0.02525) < 1e-5, got["real"][0]
+    assert 0 < first["amps"] <= got["real"][0]["amps"], first
+    assert "at least" in rails["reason"] and rails["destroyed"], rails
+    assert got["worst"][0]["reason"].startswith("at least "), got["worst"][0]
+    assert got["worst"][0]["amps"] == pytest.approx(0.026958, rel=1e-4), got["worst"][0]
+
+
 def test_a_current_through_a_typical_pin_is_said_as_typical_and_nothing_is_declared(tmp_path):
     """**The first supply that is not a bound** (OH-161). A current through a
     pin whose drive the datasheet states only as typical is neither a lower
```

**Note 2026-12-25:** Waits for OH-161 to give back its files, and goes on after OH-474, OH-483, OH-482, OH-488, OH-486, OH-500, OH-514, OH-516 and OH-515, whose patch carries the fix. The local branches are `oh-523-owner` at c035824c (on `oh-515-owner`), `oh-523-over-471` at 40d82d63 (on `oh-515-over-471`), `oh-523-over-491` at 41935c65 (on `oh-515-over-491`) and `oh-523-over-493` at 05dddade (on `oh-515-over-493`). File: tests/webui/test_circuit.py. It is a test only, so it can also go in the same landing as OH-515, right after it.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-474 to be done, OH-483 to be done, OH-482 to be done, OH-488 to be done, OH-486 to be done, OH-500 to be done, OH-514 to be done, OH-516 to be done, OH-515 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
