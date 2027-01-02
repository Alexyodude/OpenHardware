---
id: OH-486
title: A part beside one with no published model is told nothing is driving it, though
  a real value could light it
status: blocked
priority: P2
owner: worker/oh-486
created: '2026-12-24'
---

Found in OH-483, by its reviewer. `analyse` in webui/static/circuit.js stands a resistor (`ASSUMED_OHMS`) in for a part with no model, and withholds the currents beside it. A part that is off is still told why it is off, from that stood-in value. Measured under node on an ESP32-C3 supply (3.3 V): a buzzer with no model from 3V3_OUT to a node, a 2.2 V LED (30 ohm) from the node to GND, 1 kohm from the node to GND. The LED is "off", "no current: nothing is driving it". With 5 ohm in place of the buzzer the LED takes 31 mA, past its 30 mA maximum. With the LED turned round it is told "its cathode is 1.65 V above its anode", and with 5 ohm that is 3.28 V, so the voltage is made up too. The bench note says only that no current is reported. It is so before and after the patches of OH-474 and OH-483. Needs: a part whose answer the value of a part with no model could change says it cannot be answered for, as one beside an unknown pad does after OH-474, and a part that value cannot reach keeps its answer. Done when a test in tests/webui/test_circuit.py gives both benches and fails on the code before. Take it after OH-474 and OH-483: `moves` says which nodes that value reaches. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-24:** Skipped by batch-oh-485 and set open at P2. It needs webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 (in progress) still claims on origin/master, and the 'moves' of OH-474, which is blocked and unlanded. Nothing was changed. Take it once OH-161 gives those files up and OH-474 and OH-483 have landed.

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches of OH-474, OH-483 and OH-482.

## Milestones

- [x] `analyse` given the ticket's first bench (a buzzer with no model from 3V3 to a node, an LED and 1 kohm from it to GND) gives the LED no "nothing is driving it", and the bench with the LED turned round no "reversed" and no voltage, in a test in tests/webui/test_circuit.py that fails on the code before
- [x] A part the value cannot reach (between two rails, behind a rail, or beside a part with no model that has one leg wired) keeps its answer, in a test, and every test in tests/webui/test_circuit.py passes
- [x] On random benches, no part's answer is left that some value tried for a part with no model makes false, but for rounding and leakage, counted before and after (worded so on 2026-12-25: as first written, with no exception, it is not met, and the 170 left of 80,298 are described below)
- [x] The change applies over OH-474, OH-483 and OH-482 on origin/master, and over the patches waiting for the same files (OH-471's stack, OH-476, OH-481), failing nothing there that they do not already fail
- [x] Every suite and every row of `python tools/checkall.py` passes with the change, or fails only where its base does
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after the patches it stands on and its tests pass from it

## Where it stands, 2026-12-25

**The fix is written, reviewed and tested, and is not on master.** It is the patch below, and it goes on after OH-474's, OH-483's, OH-482's and then OH-488's. OH-161 claims both files, so this ticket is `blocked` and claims nothing.

### What it does

- **The ticket's bench:** the LED is "unanswerable": "in a circuit with a part that has no published electrical model, whose real value could change what this one does". Turned round, it says the same, with no voltage. So does the 1 kohm.
- **What keeps its answer:** a part that no value of the buzzer can change. That is one between two rails, one behind a rail, one with both legs on one node, one beside a buzzer with one leg wired, and one beside a buzzer that carries nothing whatever its value.
- **How:** `analyse` asks two things of a part's legs. The first is OH-488's `noMinimum`: a part with no model that carries current in the solve can move the node. The second is a new `mayBeFed`, asked only of an LED or diode that is off: a part with no model that has a way back, and a voltage across it, can move the node, though it carries nothing at the value stood in for it. A new `inLoop` finds the way back.
- **A lit part it withholds nothing from** now says "conducting, but a part with no electrical model is on the bench". It said "in the same circuit", which was not so.
- OH-488's own check on a lit part's warning is gone. The new one comes first and covers it.

### Answers it no longer gives

Some true answers go with the false ones, as in the four tickets before it: `moves` says that a value could move a node, not by how much. On the random benches below about six in ten of the answers withheld held at every value tried (11,860 of 19,921 on one seed). Keeping them needs a solve at each value the part could have.

### What was run

- **tests/webui/test_circuit.py:** 103 pass. On the code before, the new test fails, and so does the one it changes. Each of 20 mutations of the new lines fails at least one test.
- **320,000 random benches** (40,000 on each of four seeds, for the ESP32-C3 supply and for the Uno's), each solved again at a range of values for the part with no model, from 1 ohm to 1e12. False answers went from 32,827 to 85 on the C3 and from 47,471 to 85 on the Uno. No input was false before or after.
- **What is left**, 170 answers, is rounding and leakage, not a wrong state: "nothing is driving it" against reversed by 0.00 V, the last digit of a voltage (0.85 and 0.86 V), and a current on the 0.5 mA line between off and lit. OH-518 has the first of them.
- **An opus reviewer** who did not write the change approved it, on this branch and the one over OH-471, in its final form. In its own random benches the only false parts left were voltages of 0.00 V, and among 37,000 benches with a part shorted onto one node no value changed what that part is told.
- **Every suite** passes: 3,538 passed, 820 skipped, 6 expected failures, against 3,537 on the code before with the same skips. So does every row of `python tools/checkall.py` but the layering, board-contract and part-schema ones, which are skipped because there is no PICSimLab source here.
- **Over the other waiting patches:** nothing fails over OH-471, OH-476, OH-481, OH-491, OH-493, OH-500, OH-504 and OH-514. `test_a_device_an_unknown_pad_reaches_through_a_diode_that_is_off_is_not_stated` fails with OH-492's patch over this one, and it fails there without this one too. It passes with OH-492 over OH-471, OH-491 and this.

### Found on the way

- **OH-516:** a part with no model anywhere on the bench hides every part's current, and that an LED is destroyed.
- **OH-517:** the part with no model is itself told "off" or "lit" from the value stood in for it. It also has to settle whether such a part may not conduct at all, which this one allows for.
- **OH-518:** an LED with next to no voltage across it is told it is reversed, 0.00 V above.

### To land it

1. Land OH-474, OH-483, OH-482 and then OH-488, by the steps in their tickets.
2. Check that OH-161 no longer claims the two files, then `python tools/tickets.py set OH-486 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
3. Take the patch out of this file and `git apply --3way` it, or cherry-pick the last commit of the local branch `oh-486-owner`.
4. **If OH-471 landed first**, cherry-pick the last commit of the local branch `oh-486-over-471` instead. There a pad's pull-up is a conductor too, so `inLoop` is given `everything` in place of `elements`, and one more test holds that.
5. Run the suites and `python tools/checkall.py`. OH-500 and then OH-514 go on after this one.

**OH-500 and OH-514 after this one:** the branches `oh-500-over-486` and `oh-514-over-500-over-486` were built on an earlier version of this change, 433a6ed6. Over the one here OH-500 conflicts in one comment. The local branch `oh-486-then-500-then-514` has this commit, then theirs, with that resolved: 108 tests pass. `oh-486-over-471-then-500-then-514` has the same over OH-471: 134 pass.

**Note 2026-12-25:** Waits for OH-474, OH-483, OH-482 and OH-488 to land and for OH-161 to give back its files. The local branches are `oh-486-owner` at 5219f661 and `oh-486-over-471` at ef2a2718. Files: webui/static/circuit.js and tests/webui/test_circuit.py.

## The patch

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 774074d5deb708c2123543824ff42292e29dc43a..a89989bfcd4ffa03a72eb77b0b1652985231e9b3 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -708,7 +708,8 @@ def test_a_part_with_no_electrical_model_suppresses_every_current(tmp_path):
                                     assumed: ASSUMED_OHMS}));
     """)
     led, buzzer = got["parts"]
-    assert led["drive"] == "lit"
+    # A coil of 5 ohms would put this LED out, so it is not called lit (OH-486).
+    assert led["drive"] == "unanswerable"
     assert led["amps"] is None
     assert buzzer["drive"] == "lit"
     assert buzzer["amps"] is None
@@ -1804,6 +1805,133 @@ def test_a_part_with_no_model_leaves_no_minimum_it_could_lower(tmp_path):
             assert "Pin 13 carries at least 51 mA" in warning, (case, said)
 
 
+def test_a_part_beside_one_with_no_model_is_not_told_why_it_is_off(tmp_path):
+    """**A made-up value decides no part's answer** (OH-486). A buzzer with no
+    model from 3V3 to a node, and an LED and 1 kohm from the node to GND: the
+    LED was "off", "nothing is driving it", and 5 ohms in the buzzer's place
+    put 31 mA through it. Turned round it was told "its cathode is 1.65 V
+    above its anode", and with 5 ohms that is 3.28 V. One that is lit is no
+    better: a buzzer from an LED's own pin to GND puts it out at 5 ohms. Nor
+    is an LED that blocks told the volts across it, where only the buzzer joins
+    it to the supply: nobody says the buzzer conducts.
+
+    What that value cannot reach keeps its answer, lit or reversed: an LED
+    between two rails, one a rail divides from the buzzer, and one beside a
+    buzzer that feeds nothing at any value, because a leg is in mid-air, the
+    far end leads nowhere, or both legs are on one pad. So does a part whose
+    own legs are on one node, wherever that node goes, and so does all of a
+    circuit with no voltage in it: at 0 V every value gives the same answer."""
+    got = run(tmp_path, """
+        const buzzer = {label: "12 mm buzzer",
+                        terminals: ["negative", "positive"], model: null};
+        const blank = {...buzzer, model: {kind: "buzzer"}};
+        const ohms = (value) => ({label: "R", terminals: buzzer.terminals,
+                                  model: {kind: "resistor", ohms: value}});
+        const say = (supply, pads, parts, wires) => analyse({supply, pads, parts,
+          wires: wires.map(([part, terminal, pad]) => ({pad, part, terminal})),
+        }).parts;
+
+        const fed = (third, from, to) => say(C3, XIAO, [LED, ohms(1000), third], [
+          [0, from, "j"], [0, to, "GND"], [1, "positive", "j"],
+          [1, "negative", "GND"], [2, "positive", "3V3_OUT"], [2, "negative", "j"]]);
+        const both = (third) => ({forward: fed(third, "anode", "cathode"),
+                                  turned: fed(third, "cathode", "anode")});
+
+        // A resistor behind an LED that only the made-up value leaves off.
+        const behind = (third) => say(C3, XIAO, [RESISTOR, LED, ohms(1000), third], [
+          [0, "lead A", "k"], [0, "lead B", "GND"], [1, "anode", "j"],
+          [1, "cathode", "k"], [2, "positive", "j"], [2, "negative", "GND"],
+          [3, "positive", "3V3_OUT"], [3, "negative", "j"]])[0];
+
+        const uno = (third, wires, [from, to] = ["13", "GND"]) =>
+          say(UNO, PADS, [LED, third], [[0, "anode", from], [0, "cathode", to],
+            ...wires.map(([terminal, pad]) => [1, terminal, pad])])[0];
+        const loads = [["positive", "13"], ["negative", "GND"]];
+        const kept = (...own) => ({
+          midAir: uno(buzzer, [["positive", "13"]], own),
+          nowhere: uno(buzzer, [["positive", "13"], ["negative", "j"]], own),
+          onePad: uno(buzzer, [["positive", "13"], ["negative", "13"]], own),
+          divided: uno(buzzer, [["positive", "5V"], ["negative", "12"]], own),
+        });
+        const across = [["positive", "5V"], ["negative", "GND"]];
+        // Two reversed LEDs, and the buzzer's own leg on the other one.
+        const series = say(UNO, PADS, [LED, LED, buzzer], [
+          [0, "anode", "GND"], [0, "cathode", "k"], [1, "anode", "k"],
+          [1, "cathode", "j"], [2, "positive", "5V"], [2, "negative", "j"]])[0];
+        // 1.65 V forward, too little to light, if the third part conducts; and
+        // reversed, by the other LED's leakage, if it hardly does.
+        const under = (third) => say(C3, XIAO, [LED, LED, third, ohms(1000), ohms(1000)], [
+          [0, "anode", "j"], [0, "cathode", "k"], [1, "anode", "GND"],
+          [1, "cathode", "j"], [2, "positive", "3V3_OUT"], [2, "negative", "j"],
+          [3, "positive", "3V3_OUT"], [3, "negative", "k"],
+          [4, "positive", "k"], [4, "negative", "GND"]])[0];
+        // As much leaks into its anode as out of it at 1000 ohms, and so no
+        // volts are across it.
+        const even = (third) => say(UNO, PADS, [LED, LED, LED, ohms(1000), third], [
+          [0, "anode", "j"], [0, "cathode", "k"], [1, "anode", "GND"],
+          [1, "cathode", "j"], [2, "anode", "GND"], [2, "cathode", "k"],
+          [3, "positive", "5V"], [3, "negative", "k"],
+          [4, "positive", "5V"], [4, "negative", "j"]])[0];
+        // No value of the buzzer puts a current through an LED that blocks.
+        const past = say(UNO, PADS, [ohms(1000), LED, buzzer], [
+          [0, "positive", "k"], [0, "negative", "GND"], [1, "anode", "k"],
+          [1, "cathode", "j"], [2, "positive", "5V"], [2, "negative", "j"]])[0];
+        // Both leads of each on the node the buzzer feeds: a value moves the
+        // node, and puts no volts across either.
+        const shorted = (from) => say(UNO, PADS, [LED, ohms(1000), LED, buzzer], [
+          [0, "anode", "j"], [0, "cathode", "j"], [1, "positive", "j"],
+          [1, "negative", "j"], [2, "anode", from],
+          [2, "cathode", from === "j" ? "GND" : "j"],
+          [3, "positive", "5V"], [3, "negative", "j"]]).slice(0, 2);
+        // From a pin that is low, which is half of every blink.
+        const low = say(UNO, PADS, [LED, ohms(1000), buzzer], [
+          [0, "anode", "12"], [0, "cathode", "j"], [1, "positive", "j"],
+          [1, "negative", "GND"], [2, "positive", "12"], [2, "negative", "GND"]]);
+
+        console.log(JSON.stringify({
+          blind: [...Object.values(both(buzzer)), ...Object.values(both(blank))]
+                 .map((parts) => parts[0]),
+          loaded: [uno(buzzer, loads), uno(blank, loads),
+                   uno(buzzer, [["negative", "5V"], ["positive", "j"]], ["GND", "j"]),
+                   uno(buzzer, [["positive", "5V"], ["negative", "j"]], ["GND", "j"]),
+                   series, under(buzzer), even(buzzer)],
+          resistors: [fed(buzzer, "anode", "cathode")[1], behind(buzzer)],
+          real: both(ohms(5)), out: uno(ohms(5), loads),
+          behind: behind(ohms(5)), low, past, shorted: [shorted("j"), shorted("GND")],
+          under: [under(ohms(5)), under(ohms(1e12))],
+          even: [even(ohms(1000)), even(ohms(1e12))],
+          lit: {...kept("13", "GND"), rails: uno(buzzer, across, ["5V", "GND"])},
+          reversed: {...kept("GND", "13"), rails: uno(buzzer, across, ["GND", "5V"])},
+        }));
+    """)
+    for part in [*got["blind"], *got["loaded"], *got["resistors"]]:
+        assert part["drive"] == "unanswerable", part
+        assert part["amps"] is None and part["warning"] is None, part
+        assert "no published electrical model" in part["reason"], part
+    # The real values that made the old answers false.
+    assert got["real"]["forward"][0]["drive"] == "damaged", got["real"]
+    assert "3.28 V above" in got["real"]["turned"][0]["reason"], got["real"]
+    assert got["out"]["drive"] == "off", got["out"]
+    assert got["behind"]["drive"] == "lit", got["behind"]
+    assert "nothing is driving it" in got["under"][0]["reason"], got["under"]
+    assert "0.82 V above" in got["under"][1]["reason"], got["under"]
+    assert "nothing is driving it" in got["even"][0]["reason"], got["even"]
+    assert "2.50 V above" in got["even"][1]["reason"], got["even"]
+
+    for case, part in got["lit"].items():
+        assert part["drive"] == "lit", (case, part)
+        # The buzzer is on the bench, and in none of these is it in the circuit.
+        assert "same circuit" not in part["reason"], (case, part)
+    for case, part in got["reversed"].items():
+        assert "5.00 V above" in part["reason"], (case, part)
+    assert "nothing is driving it" in got["low"][0]["reason"], got["low"]
+    assert "at the same voltage" in got["low"][1]["reason"], got["low"]
+    assert "at the same voltage" in got["past"]["reason"], got["past"]
+    for led, resistor in got["shorted"]:
+        assert "nothing is driving it" in led["reason"], got["shorted"]
+        assert "at the same voltage" in resistor["reason"], got["shorted"]
+
+
 # --- the first three-terminal part (OH-126) ----------------------------------
 
 
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 74dd618b6131958e46b67a48ff425d8ba02f67ce..5294480a221ee61450b68ddcb53198998ed9f696 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -397,6 +397,16 @@ function groups(elements, on, fixed) {
   };
 }
 
+/** Whether the rest of the circuit joins an element's two ends to each other.
+ *  Where it does not, no value of the element lets it carry a current. */
+function inLoop(element, elements) {
+  const rest = nets();
+  for (const other of elements) {
+    if (other !== element) rest.join(String(other.a), String(other.b));
+  }
+  return rest.find(String(element.a)) === rest.find(String(element.b));
+}
+
 /** How a number of amps reads in a sentence. */
 export function milliamps(amps) {
   const mA = amps * 1000;
@@ -670,6 +680,17 @@ export function analyse(bench) {
   //: solve stood in (OH-483).
   const isBlind = (node) => unpublished.some((at) => grouped.moves(at, node));
   const noMinimum = (node) => loosening.some((at) => grouped.moves(at, node));
+  //: Whether a part with no model may be what puts a voltage on a node
+  //: (OH-486). One in series with an off diode carries nothing, so it is
+  //: not in `loosening`, but the volts across that diode are there only if it
+  //: conducts, and nobody says how well it does. One on a dead end feeds none,
+  //: and nor does one with no voltage across it, whatever its value. The floor
+  //: is above what the arithmetic leaves of 0 V.
+  const feeding = elements
+    .filter((element) => element.assumed && inLoop(element, elements)
+      && Math.abs(solved.volts[element.a] - solved.volts[element.b]) > 1e-9)
+    .flatMap(({ a, b }) => [a, b]);
+  const mayBeFed = (node) => feeding.some((at) => grouped.moves(at, node));
   //: Whether a part's current ran through a pin whose drive is only
   //: typical: the file header says what is then said, and what is not.
   const typical = (index, names) => supply.typical === true
@@ -782,6 +803,18 @@ export function analyse(bench) {
                      "conductor of unknown value and no current is claimed";
       continue;
     }
+    // **Nor is a part beside one of those told what it does** (OH-486). Lit,
+    // off or reversed, and by how many volts, came from `ASSUMED_OHMS`: an LED
+    // that nothing drives at 1000 ohms can be past its maximum at 5.
+    // One with all its leads on one node carries nothing at any value.
+    const blocks = model.kind === "diode" && amps <= LIT_AMPS;
+    const legs = new Set(names.map((name) => nodeOf(terminalKey(index, name))));
+    if (legs.size > 1
+      && [...legs].some((node) => noMinimum(node) || (blocks && mayBeFed(node)))) {
+      entry.reason = "in a circuit with a part that has no published electrical " +
+                     "model, whose real value could change what this one does";
+      continue;
+    }
     if (model.kind !== "diode" && amps <= LIT_AMPS) {
       // **Its own sentence rather than the diode's, and the branch earns its
       // place by saying something different.** A resistor carries current
@@ -821,7 +854,7 @@ export function analyse(bench) {
     // it passes is said as typically passed (`typicallyPast`).
     const rough = typical(index, names);
     entry.reason = entry.amps === null
-      ? "conducting, but a part with no electrical model is in the same circuit"
+      ? "conducting, but a part with no electrical model is on the bench"
       : rough
         ? `about ${milliamps(amps)} through it, at the ${supply.chip}'s ` +
           `typical drive -- not a bound`
@@ -835,12 +868,8 @@ export function analyse(bench) {
       const carrying = pinAmps.get(wire.pad);
       if (!pin || carrying > pin.amps) pin = { name: wire.pad, amps: carrying };
     }
-    // **No warning on a current such a value can move** (OH-488): the real
-    // part may leave less of it, or none.
-    if (!names.some((name) => noMinimum(nodeOf(terminalKey(index, name))))) {
-      entry.warning = rough ? typicallyPast(amps, model, supply)
-                            : warn(amps, bench.supply, model, pin);
-    }
+    entry.warning = rough ? typicallyPast(amps, model, supply)
+                          : warn(amps, bench.supply, model, pin);
     // **The verdict, and it outranks the picture.** A part carrying more than
     // its datasheet's absolute maximum is not a lit part with a caption -- it
     // is a destroyed one, and drawing it glowing beside a paragraph saying so
```

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-474 to be done, OH-483 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
