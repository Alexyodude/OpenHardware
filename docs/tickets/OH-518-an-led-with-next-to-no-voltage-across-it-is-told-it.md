---
id: OH-518
title: An LED with next to no voltage across it is told it is reversed, 0.00 V above
status: blocked
priority: P2
owner: worker/oh-518
created: '2026-12-25'
---

Found in OH-486. `analyse` in webui/static/circuit.js tells an off diode that it is reversed for any voltage the wrong way, however small. Measured under node on the Uno supply the tests use (5 V): 1 Mohm from 5V to a node, 0.5 ohm from the node to GND, and an LED with its cathode on the node and its anode on GND. The LED is told "reversed: its cathode is 0.00 V above its anode, and a diode blocks that way". The voltage is 2.5 microvolts, and the sentence says it is reversed by nothing. It is so on master and after OH-486's patch, on whose random benches it is most of what is left: a leakage-size voltage reads as "reversed" at one value of a part and as "nothing is driving it" at another. Needs: a voltage that would be printed as 0.00 V is not called reversed. Done when a test in tests/webui/test_circuit.py gives this bench and one reversed by 0.01 V or more, which keeps its sentence, and fails on the code before. Take it after OH-486. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

## Milestones

- [x] `analyse` given the bench below (1 Mohm from 5V to a node, 0.5 ohm from it to GND, an LED with its cathode on the node and its anode on GND) does not call the LED reversed, in a test in tests/webui/test_circuit.py that fails on the code before
- [x] The same test holds that an LED reversed by a voltage that prints as 0.01 V, and one reversed by the whole 5 V, keep the sentence with their voltage in it
- [x] On random benches solved by the code before and after, the only reports that differ are off diodes that were told "reversed ... 0.00 V above", and none is left that says it
- [x] The change and its test apply over each end of the circuit.js queue (OH-517, OH-522, OH-523 and OH-510 branches), and tests/webui/test_circuit.py fails nothing there that it does not already fail
- [x] Every test suite and every row of `python tools/checkall.py` passes with the change, or fails only where master does
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master and its tests pass from it

## Where it stands, 2026-12-25

**The fix is written, reviewed and tested, and is not on master.** It is the patch below, one condition in `webui/static/circuit.js` and one test. OH-161 claims both files, so this ticket is `blocked` and claims nothing.

- **What it does:** an off diode is called reversed only where the voltage prints as 0.01 V or more. Below that (under 5 mV) it is told "no current: nothing is driving it", which an off LED with 1.5 V forward across it is already told.
- **The test** gives the bench above, a voltage each side of the rounding (4.995 and 5.045 mV) and the whole 5 V. On the code before, it fails with "0.00 V above".
- **It needs none of the other waiting patches.** OH-486 need not go first, though it may.

### What was run

- **Random benches**, the code before against the code after. Only the sentences that said "0.00 V above" changed, and none is left:

| Code | Benches | Sentences changed | Any other difference |
|---|---|---|---|
| master | 20,000 | 2,886 | 0 |
| each of `oh-523-owner`, `oh-517-over-471-over-514`, `oh-522-over-515-over-491`, `oh-510-over-515-over-493` | 10,000 | 1,356 | 0 |

- **An opus reviewer** who did not write the change approved it. Its own fuzz, with wires between parts and I2C devices as well, ran 567,565 benches: 121,334 sentences changed, no other difference. Of its 15 mutations of the condition, 11 fail a test and the other 4 differ only at exactly 5 mV.
- **Every test suite** passes on the change over master at 3bd1bad4. The rows of `tools/checkall.py` were run one by one and pass, but for three SKIPPED for want of a PICSimLab source checkout: layering, the board contract and part schemas. Of the change itself, the claim check says only that OH-161 claims both files. After those runs one docstring was reworded, and `test_circuit.py` was run again.
- **Not run:** the page was not looked at in a browser.

### Over the waiting patches

It was cherry-picked over the 75 local branches that change `circuit.js`. On 71 it went on without conflict, and `test_circuit.py` passed with one test more than before.

The other four are `oh-500-over-486`, `oh-514-over-500-over-486` and those two names with `-over-471`. They hold an older OH-486, and `oh-486-then-500-then-514` and `oh-486-over-471-then-500-then-514`, where this goes on cleanly, replace them. If one is used all the same, keep its side and change only `across < 0` to `Number(across.toFixed(2)) < 0`.

### To land it

1. Check that OH-161 no longer claims the files, then `python tools/tickets.py set OH-518 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
2. `git cherry-pick oh-518-owner` (e4a6d653, a local branch), whatever of the queue has landed. If the branch is gone, take the patch out of this file and `git apply --3way` it.
3. Run the suites and `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 2788eeef..11201341 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -313,6 +313,34 @@ def test_an_led_wired_backwards_does_not_light(tmp_path):
     assert "reversed" in got["reason"]
 
 
+def test_an_led_reversed_by_no_voltage_worth_printing_is_not_called_reversed(tmp_path):
+    """**"0.00 V above" is not reversed** (OH-518). A megohm from 5V over
+    half an ohm to GND leaves 2.5 microvolts on the LED's cathode, and the page
+    said it was reversed by 0.00 V. The figure as printed decides: 4.995 mV
+    prints as 0.00 and 5.045 mV as 0.01.
+    """
+    got = run(tmp_path, """
+        const ohms = (value) => ({label: "R", terminals: ["lead A", "lead B"],
+                                  model: {kind: "resistor", ohms: value}});
+        const over = (top, bottom) => analyse({supply: UNO, pads: PADS,
+          parts: [LED, ohms(top), ohms(bottom)], wires: [
+            {pad: "5V", part: 1, terminal: "lead A"},
+            {pad: "11", part: 1, terminal: "lead B"},
+            {pad: "11", part: 2, terminal: "lead A"},
+            {pad: "GND", part: 2, terminal: "lead B"},
+            {pad: "11", part: 0, terminal: "cathode"},
+            {pad: "GND", part: 0, terminal: "anode"},
+          ]}).parts[0];
+        console.log(JSON.stringify([over(1e6, 0.5), over(1e6, 1000),
+                                    over(1e6, 1010), over(0.5, 1e6)]));
+    """)
+    assert [part["drive"] for part in got] == ["off"] * 4
+    idle = "no current: nothing is driving it"
+    by = "reversed: its cathode is {} V above its anode, and a diode blocks that way"
+    assert [part["reason"] for part in got] == [
+        idle, idle, by.format("0.01"), by.format("5.00")]
+
+
 def test_a_pin_driven_low_carries_no_current_to_ground(tmp_path):
     """Both ends at zero volts, so nothing flows. Dark for the right reason.
 
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 6452f38a..1750bafc 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -770,7 +770,9 @@ export function analyse(bench) {
       entry.drive = "off";
       const across = solved.volts[nodeOf(terminalKey(index, model.from))]
                    - solved.volts[nodeOf(terminalKey(index, model.to))];
-      entry.reason = across < 0
+      // Asked of the figure as printed, so that nothing is told it is reversed
+      // by 0.00 V (OH-518).
+      entry.reason = Number(across.toFixed(2)) < 0
         ? `reversed: its ${model.to} is ${(-across).toFixed(2)} V above its ` +
           `${model.from}, and a diode blocks that way`
         : "no current: nothing is driving it";
```

**Note 2026-12-25:** Skipped on 2026-12-25 by the batch of OH-512: the fix needs webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161, in progress, claims. Left open at P2; no code was changed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Waits for OH-161 to give back its files, and for nothing else. The local branch is `oh-518-owner` at e4a6d653, on master. Files: webui/static/circuit.js and tests/webui/test_circuit.py.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
