---
id: OH-524
title: A part with no model and three legs hides no current through its third leg
status: blocked
priority: P2
owner: worker/oh-524
created: '2026-12-25'
---

Found in OH-516 by its reviewer, and it comes with that patch: before it, a part with no model hid every current on the bench, whichever legs were wired. No part the page offers can reach it today: the only one with no model is the 12 mm buzzer, which has two legs. `analyse` in webui/static/circuit.js stands a part with no model in as 1000 ohm across its first two terminals only, so a path through a third leg is not seen. Measured under node on the Uno supply the tests use: 1000 ohm from pin 13 to a node, an LED from that node to GND, and beside the LED a part with `model: null` and three terminals. Wired by legs 1 and 2, the LED gives no current, because the value could change it. Wired by legs 1 and 3, it is told "at least 2.6 mA through it", which any low resistance there makes false. The same goes for a part whose model states neither a drop nor a resistance. Needs: every wired leg of a part with no model counts as joined to its others, for what its value can reach. Done when a test in tests/webui/test_circuit.py gives both benches and fails on the code before. Take it after OH-516 and OH-517. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

## Milestones

- [x] `analyse` given the ticket's bench, a part with no model wired beside the LED by legs 1 and 3, gives the LED no current and no "at least", as it does wired by legs 1 and 2, in a test in tests/webui/test_circuit.py that fails on the code before.
- [x] The same test holds for a part whose model states neither a drop nor a resistance, and a bench where the third leg can change nothing keeps its figure.
- [x] On random benches with a three-legged part with no model, no current, verdict or "off" is given that some set of values between its legs makes false, and the code before gives some.
- [x] All of tests/webui passes with the change, and tests/webui/test_circuit.py over OH-471 and the other patches waiting for the same files.
- [x] A reviewer who did not write the change approves it.
- [x] The change is on origin/master, or, while OH-161 claims its files, its patch in this ticket applies after the patches it stands on.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by batch-oh-524 and set P2, nothing changed. The fix is in webui/static/circuit.js and its test in tests/webui/test_circuit.py, both claimed by OH-161 (in-progress); no unclaimed file can hold either. It also stands on OH-516's and OH-517's patches, which are not on master.

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files.

## Where it stands, 2026-12-25

**The fix is written, tested and reviewed, and is not on master.** It is the patch below, and it goes on after OH-517's patch. OH-161 claims webui/static/circuit.js and tests/webui/test_circuit.py, so this ticket is `blocked` and claims nothing.

### What it does

- **The ticket's bench:** wired by legs 1 and 3, the LED is "unanswerable" and is given no current and no "at least", as it is by legs 1 and 2. The same goes for a part whose model states neither a drop nor a resistance.
- **How:** such a part now stands in as 1000 ohm between every pair of its legs, wired or not. `assumed` on each of those elements names the part, so that `inLoop` does not count the part's own other legs as a way back.
- **Why every pair:** a stand-in from one leg to the others, in a row, or to a middle node leaves out a pair, and each still gave false answers on the random benches or on a bench in the new test.
- **A figure stays** where no value between the legs can change it: the part on pads the LED does not share, or a third leg that leads nowhere.
- **A part with two legs** is solved as before.

### Answers it no longer gives

Some true answers go with the false ones. On 6,000 random benches the answers withheld that held at every value tried went from 290 to 735. An input that only the third leg reaches is now "open", as one that the first leg reaches already was.

### What was run

- **tests/webui/test_circuit.py:** 114 pass, and 142 over OH-471. The new test fails on the code before. 12 of 13 mutations of the new lines fail a test; the other builds the same circuit for a part with three legs.
- **Random benches** with a three-legged part with no model, each solved again at a range of values between its legs. On 24,000 benches the patch gave about 70,500 answers and none was false. On 6,000 of them the code before gave 19,401 answers and 1,987 were false. Over OH-471 none was false on the same 6,000.
- **Every suite:** no failure. tests/webui gave 1,056 passed, 351 skipped and 4 expected failures, and the core suites 1,451 passed and 85 skipped. tests/rules passed. The core suites and tests/rules ran before the review's two test rows were added; circuit.js has not changed since.
- **Checkers:** the licence, delta, banned-symbol, board-claim and facts checks pass. The layering, board-contract and part-schema ones are skipped, because there is no PICSimLab source here.
- **Review:** an opus reviewer who did not write the change approved it, over OH-517 and over OH-471, after about 87,000 random benches with a solver of its own. It named two mutations that no test caught; a row for each is in the test now.
- **Cost:** under 1 ms for a part with 8 legs, about 20 ms for one with 40.

### Over the other waiting patches

tests/webui/test_circuit.py passes over each of these, with OH-517's commit picked first: OH-521, OH-521 over OH-471, OH-520 over OH-471, and OH-523 over OH-491 and over OH-493. It passed too over OH-510, OH-522 and OH-531, and with OH-518 on top, before the two test rows were added.

**OH-525** is being written in another session. The agreed order is OH-525, then OH-517, then this one. With its commits of 2026-12-25 below OH-517, 115 tests pass, 147 over OH-471, and no answer was false on random benches. One line of OH-517 conflicts with it: `carries` compares with `leaked(at)` in place of 1e-7.

### Left as they are

- A part with no model and only one leg in all no longer brings the note that a part publishes no electrical model. No part on the page has one leg.
- OH-546: the sentence for a part with one leg wired says "wiper and b is in mid-air".

### To land it

1. Land OH-517 and what it waits for, by the steps in their tickets. OH-515 and OH-523 go before OH-517, and so does OH-525 if it is ready.
2. Check that OH-161 no longer claims the files, then `python tools/tickets.py set OH-524 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
3. Cherry-pick the last commit of the local branch that fits what has landed:

   | Landed before it | Local branch | Commit |
   |---|---|---|
   | OH-517, without OH-471 | `oh-524-owner` | e4b39e12 |
   | and OH-471 | `oh-524-over-471` | 738bd812 |
   | and OH-471 and OH-520 | `oh-524-over-520-over-471` | 74563b91 |

   In the OH-471 version one word differs from the patch below: the part's own verdict asks `inLoop(element, everything)`, not `inLoop(element, elements)`, so that a pad's pull-up counts as a way round. Without OH-471, `git apply --3way` of the patch below does as well: on OH-517's commit it gives exactly e4b39e12. Over OH-471 it conflicts, so cherry-pick there.
4. Run the suites and `python tools/checkall.py`.

**Note 2026-12-25:** Waits for OH-517, and what it waits for, to land and for OH-161 to give back webui/static/circuit.js and tests/webui/test_circuit.py. The local branches are `oh-524-owner` at e4b39e12, `oh-524-over-471` at 738bd812 and `oh-524-over-520-over-471` at 74563b91. No other file is needed. There is no simplify step, screenshot tool or ticket sync in this repository, so none was run.

**Note 2026-12-25:** Landing came back: the claim check refused OH-546's new file in the same range as this ticket's commit. OH-546 goes first, alone and under its own id, then this one.

## The patch

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 55d40107..caac595c 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -2404,6 +2404,79 @@ def test_a_part_with_no_model_is_not_told_whether_it_is_on(tmp_path):
         assert "whatever this part conducts" in part["reason"], part
 
 
+def test_a_part_with_no_model_stands_in_between_every_pair_of_its_legs(tmp_path):
+    """**A part with no model stands in from each leg to every other** (OH-524),
+    not across its first two only. 1000 ohm from pin 13 to a node, an LED from
+    the node to GND and such a part beside the LED: wired by its first and third
+    legs, the LED was told "at least 2.6 mA through it", and 330 ohms between
+    those legs puts it out.
+
+    Each pair has a stand-in of its own. On 5V, GND and a node 220 ohm from pin
+    13, one from 5V to the node carries nothing, and the resistor read "off"
+    unless GND and the node had theirs, whichever legs those are.
+
+    A figure stays where no value between the legs can change it: the part on
+    pads the LED does not share, or a third leg that leads nowhere. Nor is a part
+    that only its own legs lead back to in any circuit."""
+    got = run(tmp_path, """
+        const blank = (kind) => ({label: "3-leg part", terminals: ["1", "2", "3"],
+                                  model: kind && {kind}});
+        const ohms = (value) => ({label: "R", terminals: ["1", "2"],
+                                  model: {kind: "resistor", ohms: value}});
+        // Each row is a part and the pads its terminals are on, in their order.
+        const on = (supply) => (...rows) => analyse({supply, pads: PADS,
+          parts: rows.map(([part]) => part),
+          wires: rows.flatMap(([part, ...ends], index) => ends.flatMap((pad, end) =>
+            pad ? [{pad, part: index, terminal: part.terminals[end]}] : [])),
+        });
+        const say = on(UNO);
+        const lit = [LED, "GND", "j"], fed = [ohms(1000), "13", "j"];
+        // The LED, and the part itself, with the part's legs on these pads.
+        const beside = (part, ...ends) => say(lit, fed, [part, ...ends]);
+        const pulled = (part, ...ends) => say([ohms(220), "13", "j"], [part, ...ends]);
+        const ways = [["j", "GND"], ["j", null, "GND"], [null, "j", "GND"],
+                      ["GND", null, "j"], ["11", "j", "GND"], ["GND", "GND", "j"],
+                      ["j", "GND", "GND"]];
+        console.log(JSON.stringify({
+          untold: [null, "buzzer"].flatMap((kind) =>
+            ways.map((ends) => beside(blank(kind), ...ends))),
+          // Its third leg alone reaches the node, so only the third leg feeds it.
+          fedByThird: say(lit, [blank(), "5V", null, "j"]),
+          input: on(C3)([blank(), "3V3", null, "11"], [ohms(1000), "11", "GND"]),
+          pulled: [["5V", "GND", "j"], ["5V", "j", "GND"], ["GND", "5V", "j"],
+                   ["GND", "j", "5V"], ["j", "5V", "GND"], ["j", "GND", "5V"],
+                  ].map((ends) => pulled(blank(), ...ends)),
+          low: [beside(ohms(330), "j", "GND"), pulled(ohms(1), "j", "GND")]
+            .map(({parts}) => parts[0].drive),
+          // The last part is in a circuit only through the one before it.
+          throughAnother: say([ohms(1000), "5V", "j"], [ohms(1000), "j", "GND"],
+                              [blank(), "5V", "k", "GND"], [blank(), "j", null, "k"]),
+          noWayBack: say([blank(), "13", "j", "k"], [blank(), "13", null, "GND"]),
+          alone: say(lit, fed).parts[0],
+          kept: [beside(blank(), "5V", null, "GND"), beside(blank(), "j", null, "k"),
+                 beside(blank(), "j", "j", "j"), beside(blank(), null, null, "j"),
+                ].map(({parts}) => [parts[0], parts[2]]),
+        }));
+    """)
+    for bench in [*got["untold"], got["fedByThird"], *got["pulled"]]:
+        for part in (bench["parts"][0], bench["parts"][-1]):
+            assert part["drive"] == "unanswerable" and part["amps"] is None, bench
+            assert "no published electrical model" in part["reason"], bench
+    assert got["throughAnother"]["parts"][3]["drive"] == "unanswerable", got["throughAnother"]
+    # An input the third leg reaches: "low" is what 1000 ohms to GND makes of it.
+    assert got["input"]["inputs"]["11"] == "open", got["input"]
+    assert "11 would read whatever a part with no published model" in got["input"]["note"]
+
+    # The values that make a figure false, and the figure without the part.
+    assert got["low"] == ["off", "lit"], got["low"]
+    assert got["alone"]["drive"] == "lit", got["alone"]
+    for led, _ in got["kept"]:
+        assert led["reason"] == got["alone"]["reason"], led
+    assert got["kept"][0][1]["drive"] == "unanswerable"
+    assert [part["drive"] for _, part in got["kept"][1:]] == ["off"] * 3, got["kept"]
+    assert got["noWayBack"]["parts"][0]["drive"] == "off", got["noWayBack"]
+
+
 # --- the first three-terminal part (OH-126) ----------------------------------
 
 
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 699d7a39..f8ea68a0 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -422,12 +422,13 @@ function groups(elements, on, fixed) {
   };
 }
 
-/** Whether the rest of the circuit joins an element's two ends to each other.
- *  Where it does not, no value of the element lets it carry a current. */
+/** Whether the rest of the circuit joins the two ends of a stood-in element to
+ *  each other. Where it does not, no value of its part carries a current from
+ *  one to the other: the part's own other legs are no way back (OH-524). */
 function inLoop(element, elements) {
   const rest = nets();
   for (const other of elements) {
-    if (other !== element) rest.join(String(other.a), String(other.b));
+    if (other.assumed !== element.assumed) rest.join(String(other.a), String(other.b));
   }
   return rest.find(String(element.a)) === rest.find(String(element.b));
 }
@@ -661,16 +662,13 @@ export function analyse(bench) {
     if (model?.kind === "i2c_device") continue;
     const a = nodeOf(terminalKey(index, names[0]));
     const b = nodeOf(terminalKey(index, names[1]));
-    // `assumed` on the element too, so that no input is read off a node a
-    // stood-in value moves (OH-161).
-    if (!model) { elements.push({ kind: "resistor", id: `part:${index}`, a, b, ohms: ASSUMED_OHMS, assumed: true }); continue; }
-    if (model.kind === "diode") {
+    if (model?.kind === "diode") {
       elements.push({ kind: "diode", id: `part:${index}`,
                       a: nodeOf(terminalKey(index, model.from)),
                       b: nodeOf(terminalKey(index, model.to)),
                       volts: model.forwardVolts, ohms: model.seriesOhms,
                       leastVolts: model.forwardVoltsLow, leastOhms: model.seriesOhmsLow });
-    } else if (model.ohms) {
+    } else if (model?.ohms) {
       // **A stated resistance is a published model like any other**, so this
       // is NOT `assumed`. It used to be: the branch was written when no such
       // part existed, and the first resistor on the bench would have
@@ -679,12 +677,21 @@ export function analyse(bench) {
       elements.push({ kind: "resistor", id: `part:${index}`, a, b,
                       ohms: model.ohms });
     } else {
-      // A model that is neither a diode nor a resistance is a part whose
-      // behaviour nobody has stated, whatever else it says about itself. It
-      // stands in as `ASSUMED_OHMS` and takes with it every current that its
-      // real value could make wrong, which is what `assumed` means.
-      elements.push({ kind: "resistor", id: `part:${index}`, a, b,
-                      ohms: ASSUMED_OHMS, assumed: true });
+      // No model, or one that is neither a diode nor a resistance, is a part
+      // whose behaviour nobody has stated, whatever else it says about itself.
+      // It stands in as `ASSUMED_OHMS` and takes with it every current that its
+      // real value could make wrong. `assumed` names the part, so that no input
+      // is read off a node a stood-in value moves (OH-161).
+      //
+      // **From every leg to every other** (OH-524), not across the first two
+      // only: nobody states which legs conduct to which. Nor in a row, from
+      // one leg or to a middle node: those leave out a pair, and on some
+      // benches that is the pair whose real value makes an answer false.
+      names.forEach((name, one) => names.slice(one + 1).forEach((other) =>
+        elements.push({ kind: "resistor", id: `part:${index}:${name}:${other}`,
+                        a: nodeOf(terminalKey(index, name)),
+                        b: nodeOf(terminalKey(index, other)),
+                        ohms: ASSUMED_OHMS, assumed: `part:${index}` })));
     }
   }
 
@@ -917,9 +924,10 @@ export function analyse(bench) {
     // give it a current. One that carries none has no voltage across it, so
     // only another such part, on a circuit both are in, could change that.
     if (!model || !(model.kind === "diode" || model.ohms)) {
-      const own = elements.find((element) => element.id === `part:${index}`);
-      if (carries(own) || (own.a !== own.b && inLoop(own, elements)
-          && [own.a, own.b].some((node) => noMinimum(node)))) {
+      const own = standIns.filter(({ assumed }) => assumed === `part:${index}`);
+      if (own.some((element) => carries(element)
+          || (element.a !== element.b && inLoop(element, elements)
+            && [element.a, element.b].some((node) => noMinimum(node))))) {
         entry.reason = "no published electrical model for this part, so nothing " +
                        "says how well it conducts, if at all";
       } else {
```

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-516 to be done, OH-517 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
