---
id: OH-500
title: A pin tied to another driven pin is told at least a current that a stronger
  second pin would lower
status: blocked
priority: P2
owner: worker/oh-500
created: '2026-12-25'
---

Found in OH-488, by its reviewer. `analyse` in webui/static/circuit.js solves every driven pin at the worst corner of its datasheet and calls the result a minimum ("Pin 13 carries at least N mA", `pinSentence`). That holds for a pin on its own. It does not where a part joins two driven pins, because a second pin stronger than its worst corner takes over some of the load of the first. Measured under node on an Uno supply (5 V, 40 ohm source): 13 and 12 high, two bare 2.2 V LEDs (30 ohm) from 13 to GND, and 10 ohm from 13 to 12, each with a published model. The LEDs are told "Pin 13 carries at least 42 mA, past the 20 mA this board rates a pin for and past the 40 mA absolute maximum ... which is permanent". With pin 12 at 25 ohm in the same solve pin 13 carries 39 mA, and at 10 ohm 33 mA, so neither "at least 42" nor "permanent" holds. It is so on the code before OH-488 and after it. The current of a lit part in that bench only rises with a stronger pin, but one between two pins was not measured. Needs: a pin that another driven pin can move is given no minimum which that pin being stronger could make false, and a pin alone on its circuit keeps its sentence. Done when a test in tests/webui/test_circuit.py gives that bench and fails on the code before. Take it after OH-488, whose `noMinimum` is asked of the same pin. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

## Milestones

- [x] `analyse` given two bare LEDs from 13 to GND, 10 ohm from 13 to 12 and both pins high says nothing "at least" of pin 13 that a stronger pin 12 makes false, and no "permanent", in the note or a part's warning, in a test in tests/webui/test_circuit.py that fails on the code before
- [x] A pin alone on its circuit, on the same bench as such a pair, keeps its sentence, in a test, and every test already in tests/webui/test_circuit.py passes, but for one figure this change corrects
- [x] What a lit part between or beside two driven pins is told holds for every stronger pin, measured on random benches, with a test for any case that needed a change
- [x] On random benches with every model published, no pin sentence is left that some stronger second pin makes false, counted before and after
- [x] The change applies over OH-474, OH-483, OH-482 and OH-488 on origin/master, and over the patches waiting for the same files, failing nothing there that they do not already fail
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after those four and its tests pass from it

**Note 2026-12-25:** Two milestones were reworded after measuring. The first said that pin 13 states no "at least" at all. A minimum does exist there: with pin 12 at next to no resistance pin 13 still carries 24.3 mA, so "at least 24 mA", past its 20 mA rating, is true of every stronger pin 12 and is worth saying. The second said that every test already there passes. One figure in OH-482's test was of the kind this ticket is about: "at least 38 mA" with A0 high as well, where a strong A0 leaves 37.2. It is 37 now.

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches of OH-474, OH-483, OH-482 and OH-488.

## Where it stands, 2026-12-25

**The fix is written, reviewed and tested, and is not on master.** It is the patch below, and it goes on after OH-474's, OH-483's, OH-482's and then OH-488's. OH-161 claims both files, so this ticket is `blocked` and claims nothing.

### What it does

- **The bench above:** pin 13 is told "at least 24 mA", past its 20 mA rating, in place of "at least 42 mA ... which is permanent". With pin 12 at next to no resistance pin 13 still carries 24.3 mA, so that holds for every stronger pin 12.
- **What keeps its sentence:** a pin alone on its circuit, on the same bench, word for word.
- **How:** another driven pin leaves less of a current from one node to another only if it raises the far end or lowers the near one, by a way that does not run through the other end. `leastAmps` solves the bench again with those pins at a millionth of their resistance, and what is left is what is stated.
- **Nothing is claimed** where no minimum is known: another pin moves both ends by ways of their own, a part with no model carries current in that second solve, or 0.5 mA or less is left. A high pin that a part joins to a rail above the supply (a 5V pad on a 3.3 V board) may sink as well as source, so there it is enough that it reaches either end.
- **A lit part** is held to the same rule: its figure, its warning and "destroyed" all come from what is left. One with nothing left is still drawn as conducting, and told that "a pin stronger than its datasheet's worst case could leave it less, so no current is claimed".
- **What does not change:** which parts are lit or off, every input and device, and a typical supply's wording.
- **One figure in OH-482's test** goes from 38 to 37 mA, because a strong A0 leaves 37.2.

### Sentences it no longer gives

Some true ones go with the false ones. On 40,000 random benches at 5 V with every model published, no pin sentence did, nor any "destroyed" that 5 V alone decides; 36 LEDs truly past 20 mA lost their figure, 13 of them past 30 mA. On 40,000 at 3.3 V with a 5V pad wired, 1,679 pins and 336 LEDs past 20 mA did. A pin that reaches both ends of a current gets none even where a minimum exists: finding it needs a solve at each corner of the other pins.

### What was run

- **tests/webui/test_circuit.py:** 103 pass. Against the code before, the new test fails. Each of 22 mutations of the new lines fails a test.
- **180,000 random benches** on the final code, each solved again with the pins at a range of strengths: no false pin sentence, part figure, warning or "destroyed". The code before gave, on 40,000 at 3.3 V with a 5V pad, 9,129 false pin sentences of 44,437, 9,910 false part figures of 43,794, 155 false warnings and 191 false "destroyed".
- **An opus reviewer** who did not write the change approved it, on this branch and those over OH-486 and OH-471. About 157,000 random benches of its own, over two rounds, gave none false. What it asked for since, one comment and one test bench, is in the patch. It did not review the two OH-491 branches.
- **Over OH-486 and OH-471 together**, 100,000 random benches: no false pin sentence, warning or "destroyed". The 25 false part figures there are OH-520's.
- **Every suite** passes over origin/master at 80e12a2e with the four patches, with skips for corpora and toolchains this machine lacks. So do the licence, delta, banned-symbol, board-claim and facts checks. The layering, board-contract and part-schema checks were skipped, because there is no PICSimLab source here.
- **Over the other waiting patches:** 104 pass over OH-486, 128 over OH-471, 130 over both, and 105 with OH-476. With OH-492 `test_a_device_an_unknown_pad_reaches_through_a_diode_that_is_off_is_not_stated` fails, and it fails there without this change too.
- **OH-491** solves again with a destroyed part still in, and two of its tests state figures that this ticket corrects. The branches named below carry it with those two adapted: 106 pass, and 131 over OH-471. The adapted tests still fail without OH-491's fix.

### Found on the way

- **OH-514** and **OH-515** are filed.
- **OH-520** is filed: over OH-471, a part whose current a pull-up can turn round is told "at least" a figure it can pass below. That is OH-471's code, and it happens without this change. It left 49 of 82,403 part figures false on benches with pull-ups, and no pin sentence, warning or "destroyed".
- **Over OH-471** a part that a pull-up barely feeds can be told both "so no current is claimed" and "too little to draw as lit". Both are true.

### To land it

1. Land OH-474, OH-483, OH-482 and then OH-488, by the steps in their tickets.
2. Check that OH-161 no longer claims the two files, then `python tools/tickets.py set OH-500 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
3. Take the patch out of this file and `git apply --3way` it, or cherry-pick the last commit of the local branch `oh-500-owner`.
4. **If others landed first**, cherry-pick instead the last commit of the branch for what is there: `oh-500-over-486`, `oh-500-over-471`, or `oh-500-over-486-over-471` for both.
5. **If OH-491 goes on after this**, take the last two commits of `oh-500-over-491`, or of `oh-500-over-491-over-471`: OH-491's fix, and its two tests adapted.
6. Run the suites and `python tools/checkall.py`.

**Note 2026-12-25:** Waits for OH-474, OH-483, OH-482 and OH-488 to land and for OH-161 to give back its files. The local branches are `oh-500-owner` at 12b1c8f4, `oh-500-over-486` at a1bbb912, `oh-500-over-471` at 5fd65c26, `oh-500-over-486-over-471` at 962ef3c5, `oh-500-over-491` at c766f273 and `oh-500-over-491-over-471` at eb97fa66. Files: webui/static/circuit.js and tests/webui/test_circuit.py.

## The patch

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 774074d5deb708c2123543824ff42292e29dc43a..9be455d9e7c1d1f0f5cd0bfa16a37415d2d2746c 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -1690,7 +1690,8 @@ def test_a_pin_an_unknown_pad_could_feed_is_given_no_minimum(tmp_path):
     """**The solve leaves an unknown pad out, so what it gives a pin beside
     one is not a minimum** (OH-482). A bare LED on 13, and 231 ohms from 13 to
     A0: the note said "at least 40 mA" and "permanent", and with A0 high the
-    pin carries 37.6 mA. The same with 150 ohms in the LED's place, with 13
+    pin carries 37.6 mA, and 37.2 with A0 at no resistance, which is what is
+    said since OH-500. The same with 150 ohms in the LED's place, with 13
     low and sinking the LED, and with A0 behind an LED that the solve left
     off. A pin the pad cannot reach keeps its sentence, one after it on the
     same bench too, and so does one that a rail holds."""
@@ -1730,7 +1731,7 @@ def test_a_pin_an_unknown_pad_could_feed_is_given_no_minimum(tmp_path):
         assert "Pin 13" not in note, (case, note)
     assert "Pin 13" not in got["beside"], got["beside"]
     assert "Pin 12 carries at least 75 mA" in got["beside"], got["beside"]
-    assert "Pin 13 carries at least 38 mA" in got["high"], got["high"]
+    assert "Pin 13 carries at least 37 mA" in got["high"], got["high"]
     assert "permanent" not in got["high"], got["high"]
     for case in ("input", "apart"):
         assert "Pin 13 carries at least 40 mA" in got[case], (case, got[case])
@@ -1804,6 +1805,144 @@ def test_a_part_with_no_model_leaves_no_minimum_it_could_lower(tmp_path):
             assert "Pin 13 carries at least 51 mA" in warning, (case, said)
 
 
+def test_a_minimum_holds_when_another_pin_is_stronger_than_its_worst(tmp_path):
+    """**A stronger second pin leaves the first one less, so "at least" is
+    what it leaves** (OH-500). Two bare LEDs on 13 and 10 ohms from 13 to 12,
+    both high: the note said pin 13 carries "at least 42 mA", which is
+    "permanent", and with pin 12 at next to no resistance it is 24.3 -- 5 V
+    through 40 ohms and 5 V through 10 into 2.2 V behind 15.
+
+    The same upside down, for a part beside two pins or between them, and for
+    a potentiometer. Two pins on one lead may leave each other nothing, so
+    neither is given a number. Nor is one given where a part with no model
+    starts to carry current as a pin gets stronger, or a rail above the supply
+    reaches a high pin, which may be taking current in. What no other pin can
+    lower keeps its sentence: a pin on a circuit of its own, and an LED from a
+    high pin to a low one."""
+    got = run(tmp_path, """
+        const at = (part, terminal, pad) => ({pad, part, terminal});
+        const link = (part, terminal, other, end) =>
+          ({pad: null, part, terminal, from: {part: other, terminal: end}});
+        const ohms = (value) => ({...RESISTOR, model: {kind: "resistor", ohms: value}});
+        const high = {13: "high", 12: "high"}, low = {13: "low", 12: "low"};
+        const pair = [at(0, "anode", "13"), at(0, "cathode", "GND"),
+                      at(1, "anode", "13"), at(1, "cathode", "GND"),
+                      at(2, "lead A", "13"), at(2, "lead B", "12")];
+        const benches = {
+          pair: [high, [LED, LED, ohms(10)], pair],
+          sunk: [low, [LED, LED, ohms(10)], [
+            at(0, "cathode", "13"), at(0, "anode", "5V"),
+            at(1, "cathode", "13"), at(1, "anode", "5V"),
+            at(2, "lead A", "13"), at(2, "lead B", "12")]],
+          apart: [{...high, 11: "high"}, [LED, LED, ohms(10), LED], [
+            ...pair, at(3, "anode", "11"), at(3, "cathode", "GND")]],
+          oneLead: [high, [LED], [
+            at(0, "anode", "13"), at(0, "anode", "12"), at(0, "cathode", "GND")]],
+          across: [{13: "high", 12: "low"}, [LED], [
+            at(0, "anode", "13"), at(0, "cathode", "12")]],
+          // The LED's cathode stands on 47 ohms, and pin 12 raises it.
+          raised: [high, [LED, ohms(47), ohms(100)], [
+            at(0, "anode", "13"), at(1, "lead B", "GND"),
+            link(1, "lead A", 0, "cathode"), link(2, "lead A", 0, "cathode"),
+            at(2, "lead B", "12")]],
+          // Pin 11, low, draws from the lead that pin 13 feeds.
+          drained: [{13: "high", 11: "low"}, [LED, ohms(47)], [
+            at(0, "anode", "13"), at(0, "cathode", "GND"),
+            at(1, "lead A", "11"), at(1, "lead B", "13")]],
+          wiper: [high, [POT], [at(0, "wiper", "13"), at(0, "lead A", "12"),
+                                at(0, "lead B", "GND")]],
+          // A ring: either pin moves both ends of the LED, by ways of its own.
+          ring: [high, [LED, ohms(10), ohms(100), ohms(10)], [
+            at(0, "anode", "13"), link(1, "lead A", 0, "cathode"),
+            at(1, "lead B", "GND"), link(2, "lead A", 0, "cathode"),
+            at(2, "lead B", "12"), at(3, "lead A", "12"), at(3, "lead B", "13")]],
+          // Nothing flows in the buzzer until one pin is the stronger.
+          noModel: [high, [LED, LED, LED, LED, {...RESISTOR, model: null}], [
+            ...["13", "13", "12", "12"].flatMap((pin, part) => [
+              at(part, "anode", pin), at(part, "cathode", "GND")]),
+            at(4, "lead A", "13"), at(4, "lead B", "12")]],
+          noModelSunk: [low, [LED, LED, LED, LED, {...RESISTOR, model: null}], [
+            ...["13", "13", "12", "12"].flatMap((pin, part) => [
+              at(part, "cathode", pin), at(part, "anode", "5V")]),
+            at(4, "lead A", "13"), at(4, "lead B", "12")]],
+          above: [high, [ohms(100), ohms(100), ohms(20)], [
+            at(0, "lead A", "5V"), at(0, "lead B", "13"),
+            at(1, "lead A", "13"), at(1, "lead B", "12"),
+            at(2, "lead A", "12"), at(2, "lead B", "GND")], {volts: 3.3}],
+          // The same rail through two parts, which meet on an input.
+          aboveFar: [{13: "high"}, [ohms(10), ohms(25)], [
+            at(0, "lead A", "5V"), at(0, "lead B", "11"),
+            at(1, "lead A", "11"), at(1, "lead B", "13")], {volts: 3.3}],
+          // The same rail, out of the high pin's reach and feeding the low one.
+          notAbove: [{13: "high", 12: "low"}, [LED, ohms(100)], [
+            at(0, "anode", "13"), at(0, "cathode", "GND"),
+            at(1, "lead A", "5V"), at(1, "lead B", "12")], {volts: 3.3}],
+        };
+        benches.typical = [...benches.ring, {typical: true}];
+        const out = {};
+        for (const [name, [states, parts, wires, more = {}]] of Object.entries(benches)) {
+          const pads = PADS.map((pad) => ({...pad, state: states[pad.name] ?? pad.state}));
+          const driven = Object.keys(states);
+          out[name] = [];
+          // The bench as published, then with every set of its pins stronger.
+          for (let set = 0; set < 2 ** driven.length; set += 1) {
+            for (const factor of set ? [0.5, 0.001] : [1]) {
+              const pins = Object.fromEntries(driven.map((pin, bit) => {
+                const by = (set >> bit) & 1 ? factor : 1;
+                return [pin, {sourceOhms: UNO.sourceOhms * by, sinkOhms: UNO.sinkOhms * by}];
+              }));
+              const report = analyse({supply: {...UNO, ...more, pins}, parts, wires, pads});
+              out[name].push({
+                said: [report.note, ...report.parts.map((part) => part.warning)].join(" "),
+                parts: report.parts});
+            }
+          }
+        }
+        console.log(JSON.stringify(out));
+    """)
+    said = {name: reports[0]["said"] for name, reports in got.items()}
+    parts = {name: reports[0]["parts"] for name, reports in got.items()}
+
+    assert "Pin 13 carries at least 24 mA" in said["pair"], said["pair"]
+    assert "permanent" not in said["pair"], said["pair"]
+    assert "Pin 13 carries at least 22 mA" in said["sunk"], said["sunk"]
+    assert "Pin 13 carries at least 24 mA" in said["apart"], said["apart"]
+    assert "Pin 11 carries at least 40 mA" in said["apart"], said["apart"]
+    assert "Pin 1" not in said["oneLead"], said["oneLead"]
+    assert "Pin 13 carries at least 24 mA" in said["across"], said["across"]
+
+    for name in ("noModel", "noModelSunk"):
+        assert "Pin 1" not in said[name], said[name]
+
+    # The 10 ohms between two high pins may carry nothing at all.
+    assert parts["pair"][2]["amps"] is None, parts["pair"]
+    assert "no current is claimed" in parts["pair"][2]["reason"], parts["pair"]
+    assert parts["ring"][0]["amps"] is None, parts["ring"]
+    assert "No current limiting" not in said["ring"], said["ring"]
+    # A typical figure was never a minimum, and is given as it was.
+    assert parts.pop("typical")[0]["amps"] == pytest.approx(0.0310283, rel=1e-5)
+    # The LED, and the 100 ohms whose current runs from its lead B to its A.
+    for part in (parts["raised"][0], parts["raised"][2]):
+        assert part["amps"] is not None, parts["raised"]
+    assert [part["amps"] for part in parts["above"]] == [None] * 3, parts["above"]
+    assert [part["amps"] for part in parts["aboveFar"]] == [None] * 2, parts["aboveFar"]
+    # 1.1 V over 40 and 30 ohms, and 5 V over 100 and 45.
+    assert [part["amps"] for part in parts["notAbove"]] == [
+        pytest.approx(1.1 / 70, rel=1e-5), pytest.approx(5 / 145, rel=1e-5)]
+
+    # And every current stated holds with any of its pins stronger. The slack
+    # is a thousandth of a pin's resistance against a millionth: a stronger
+    # pin's own bench is judged against one stronger again.
+    for name, stated in parts.items():
+        for index, part in enumerate(stated):
+            if part["amps"] is None:
+                assert not part["destroyed"], (name, index, part)
+                continue
+            for report in got[name][1:]:
+                least = report["parts"][index]["amps"] or 0
+                assert least >= part["amps"] * (1 - 2e-3), (name, index, part, least)
+
+
 # --- the first three-terminal part (OH-126) ----------------------------------
 
 
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 74dd618b6131958e46b67a48ff425d8ba02f67ce..92c76a76b1783c0319b860f8bf1493fa18408355 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -51,6 +51,11 @@
 // because the real current may be anywhere above it. So this file emits a
 // warning and never an all-clear.
 //
+// **One pin's worst corner is not the worst for another** (OH-500). Two driven
+// pins on one node share its load, so a second pin stronger than its datasheet
+// promises leaves the first with less than was solved. What is said of either,
+// and of a part near them, is what is left with the other at no resistance.
+//
 // ## Except through a pin whose drive is only typical (OH-161)
 //
 // An ESP32's datasheet guarantees no output corner -- its VOH and VOL are
@@ -380,10 +385,12 @@ function groups(elements, on, fixed) {
   const whole = nets();
   const local = nets();
   const either = nets();
+  const links = [];
   for (const element of elements) {
     if (element.kind === "current") continue;
     const free = !fixed.has(element.a) && !fixed.has(element.b);
     if (free) either.join(String(element.a), String(element.b));
+    if (free) links.push(element);
     if (element.kind === "diode" && !on[element.id]) continue;
     whole.join(String(element.a), String(element.b));
     if (free) local.join(String(element.a), String(element.b));
@@ -394,6 +401,15 @@ function groups(elements, on, fixed) {
     group: (node) => (fixed.has(node) ? null : local.find(String(node))),
     moves: (one, other) => !fixed.has(one)
       && either.find(String(one)) === either.find(String(other)),
+    //: Whether `one` can move `other` by a way that does not run through
+    //: `past`: two ends of one part move together where it does (OH-500).
+    around: (one, other, past) => {
+      const ways = nets();
+      for (const { a, b } of links) {
+        if (a !== past && b !== past) ways.join(String(a), String(b));
+      }
+      return ways.find(String(one)) === ways.find(String(other));
+    },
   };
 }
 
@@ -420,11 +436,13 @@ export function milliamps(amps) {
  *   wires   `[{pad, part, terminal}]` — `part` is an index into `parts`
  *
  * Returns `{ok, note, parts, inputs, volts}` with one entry per part, in the
- * same order: `{drive, amps, reason, warning, device}`. `device` is null for
- * every part but an I2C one (`model.kind` "i2c_device") that the solve has
- * placed: `{part, sda, scl, vdd, address_pins}`, what `readDevices` says. An
- * I2C device stamps nothing and keeps `drive` "unanswerable": it has no lens
- * and no current. `drive` is one of `parts.js`'s three words. `inputs` is pad name -> "high", "low" or "open"
+ * same order: `{drive, amps, reason, warning, device}`. `amps` is null where
+ * none is claimed, a conducting part's included, or too little to light it:
+ * `reason` says which (OH-500). `device` is null for every part but an I2C one
+ * (`model.kind` "i2c_device") that the solve has placed: `{part, sda, scl,
+ * vdd, address_pins}`, what `readDevices` says. An I2C device stamps nothing and
+ * keeps `drive` "unanswerable": it has no lens and no current. `drive` is one
+ * of `parts.js`'s three words. `inputs` is pad name -> "high", "low" or "open"
  * for every pad in state `input`, on a board whose supply states both input
  * levels, and empty on any other: the file header says what each word
  * means. `volts` is pad name -> solved volts for each of those pads whose
@@ -653,23 +671,59 @@ export function analyse(bench) {
     if (pad.state === "high" || pad.state === "low") drivenGroups.add(group);
     if (pad.state === "unknown") unpublished.push(at);
   }
+  const blindPads = [...unpublished];
+  const standIns = elements.filter((element) => element.assumed);
+  for (const { a, b } of standIns) unpublished.push(a, b);
+  //: Whether one of those can move a node. Asked of `moves` and not of
+  //: `group`: a diode in between may be off only because of the value the
+  //: solve stood in (OH-483).
+  const isBlind = (node) => unpublished.some((at) => grouped.moves(at, node));
   //: The ones that can make "at least" false (OH-488): every such pad, and a
   //: part with no model only where it carries current. One that carries none
   //: has no voltage across it, so the same solution holds whatever its value.
   //: The floor is above what an off diode leaks through `OFF_OHMS`, nanoamps.
-  const loosening = [...unpublished];
-  for (const element of elements) {
-    if (!element.assumed) continue;
-    unpublished.push(element.a, element.b);
-    if (Math.abs(solved.amps[element.id]) > 1e-7) {
-      loosening.push(element.a, element.b);
+  const noMinimum = (node, { amps } = solved) =>
+    blindPads.some((at) => grouped.moves(at, node))
+    || standIns.some(({ id, a, b }) => Math.abs(amps[id]) > 1e-7
+      && (grouped.moves(a, node) || grouped.moves(b, node)));
+  //: **What is left from node `a` to node `b` when other pins are stronger**
+  //: (OH-500). `amps` was solved with every pin at its datasheet's worst, and
+  //: a stronger pin leaves less of it where it raises `b` or lowers `a` by a
+  //: way that does not run through the other end. So those pins are solved
+  //: again at next to no resistance, and `read` takes the current from that.
+  //:
+  //: Null where no minimum is known: a pin moves both ends by ways of their
+  //: own, a part with no model carries current once the pins are stronger, or
+  //: too little is left to light anything. A low pin only ever lowers, and a
+  //: high one raises unless a part joins it to a rail above the supply: it may
+  //: then lower instead, so there it is enough that it reaches either end.
+  const over = new Set(elements.filter(({ kind, volts }) =>
+    kind === "source" && volts > supply.volts).map(({ a }) => a));
+  const beside = elements.flatMap(({ a, b }) =>
+    (over.has(a) ? [b] : over.has(b) ? [a] : []));
+  const above = (node) => beside.some((at) => grouped.moves(at, node));
+  const leastAmps = (amps, a, b, read, own) => {
+    const strong = new Set();
+    for (const { name, state } of bench.pads) {
+      if ((state !== "high" && state !== "low") || name === own) continue;
+      const at = nodeOf(`pad:${name}`);
+      const [near, far] = state === "high" ? [b, a] : [a, b];
+      const less = grouped.around(at, near, far);
+      const more = grouped.around(at, far, near);
+      const either = state === "high" && above(at);
+      if (either ? less || more : less && more) return null;
+      if (less) strong.add(`pin:${name}`).add(`drive:${name}`);
     }
-  }
-  //: Whether one of those can move a node. Asked of `moves` and not of
-  //: `group`: a diode in between may be off only because of the value the
-  //: solve stood in (OH-483).
-  const isBlind = (node) => unpublished.some((at) => grouped.moves(at, node));
-  const noMinimum = (node) => loosening.some((at) => grouped.moves(at, node));
+    if (!strong.size) return amps;
+    const again = solve({ nodes: count, elements: elements.map((element) => {
+      if (!strong.has(element.id)) return element;
+      return element.kind === "current" ? { ...element, amps: element.amps * 1e6 }
+                                        : { ...element, ohms: element.ohms / 1e6 };
+    }) });
+    if (!again.ok || noMinimum(a, again) || noMinimum(b, again)) return null;
+    const least = read(again);
+    return least > LIT_AMPS ? least : null;
+  };
   //: Whether a part's current ran through a pin whose drive is only
   //: typical: the file header says what is then said, and what is not.
   const typical = (index, names) => supply.typical === true
@@ -690,12 +744,15 @@ export function analyse(bench) {
     // left an unknown pad out, and it may be feeding the same parts (OH-482);
     // it gave a part with no model a value, and the real one may be larger or
     // smaller (OH-488). Either way the pin may carry less than was solved.
-    if (noMinimum(nodeOf(`pad:${pad.name}`))) continue;
-    const volts = solved.volts[nodeOf(`pad:${pad.name}`)];
+    const at = nodeOf(`pad:${pad.name}`);
+    if (noMinimum(at)) continue;
     const ohms = driveOhms(bench.supply, pad.name, pad.state);
-    pinAmps.set(pad.name, pad.state === "high"
-      ? Math.abs(bench.supply.volts - volts) / ohms
-      : Math.abs(volts) / ohms);
+    const rail = pad.state === "high" ? bench.supply.volts : 0;
+    const sources = solved.volts[at] < rail;
+    const carried = ({ volts }) => (rail - volts[at]) / (sources ? ohms : -ohms);
+    const least = leastAmps(carried(solved), ...(sources ? [0, at] : [at, 0]),
+                            carried, pad.name);
+    if (least !== null) pinAmps.set(pad.name, least);
   }
 
   //: How many wired parts have one leg in mid-air. See `JUNCTION_NOTE`.
@@ -748,10 +805,11 @@ export function analyse(bench) {
     // **A three-terminal part's number is its busiest leg** (OH-126): the
     // two halves carry different currents whenever the wiper is wired, and
     // the smaller one under-reports what the part is doing.
-    const signed = model?.kind === "potentiometer"
-      ? Math.max(Math.abs(solved.amps[`part:${index}:aw`] ?? 0),
-                 Math.abs(solved.amps[`part:${index}:wb`] ?? 0))
-      : (solved.amps[`part:${index}`] ?? 0);
+    const [busiest] = elements
+      .filter(({ id }) => id === `part:${index}` || id.startsWith(`part:${index}:`))
+      .sort((one, other) => Math.abs(solved.amps[other.id])
+                          - Math.abs(solved.amps[one.id]));
+    const signed = solved.amps[busiest.id];
     // **A diode's current is signed and a resistor's is not**, and that is a
     // fact about the parts rather than a convenience. A diode has a forward
     // direction, so the sign of its current says whether it is being driven or
@@ -815,17 +873,23 @@ export function analyse(bench) {
       continue;
     }
     entry.drive = "lit";
-    entry.amps = assumed ? null : amps;
     // **A typical current is said as one** (OH-161): neither a lower bound
     // nor an upper one, so no warning and no verdict rests on it, and a limit
     // it passes is said as typically passed (`typicallyPast`).
     const rough = typical(index, names);
-    entry.reason = entry.amps === null
+    const least = rough ? amps : leastAmps(amps,
+      ...(signed > 0 ? [busiest.a, busiest.b] : [busiest.b, busiest.a]),
+      (again) => Math.sign(signed) * again.amps[busiest.id]);
+    entry.amps = assumed ? null : least;
+    entry.reason = assumed
       ? "conducting, but a part with no electrical model is in the same circuit"
       : rough
         ? `about ${milliamps(amps)} through it, at the ${supply.chip}'s ` +
           `typical drive -- not a bound`
-        : `at least ${milliamps(amps)} through it`;
+        : least === null
+          ? "conducting, but a pin stronger than its datasheet's worst case " +
+            "could leave it less, so no current is claimed"
+          : `at least ${milliamps(least)} through it`;
     // The busiest driven pin this part reaches. One part can touch two of
     // them -- an LED from a high pad to a low one -- and the one that is
     // closest to its limit is the one worth naming.
@@ -839,13 +903,13 @@ export function analyse(bench) {
     // part may leave less of it, or none.
     if (!names.some((name) => noMinimum(nodeOf(terminalKey(index, name))))) {
       entry.warning = rough ? typicallyPast(amps, model, supply)
-                            : warn(amps, bench.supply, model, pin);
+                            : warn(least ?? 0, bench.supply, model, pin);
     }
     // **The verdict, and it outranks the picture.** A part carrying more than
     // its datasheet's absolute maximum is not a lit part with a caption -- it
     // is a destroyed one, and drawing it glowing beside a paragraph saying so
     // lets the picture win the disagreement.
-    const killed = assumed || rough ? null : destroys(amps, model);
+    const killed = assumed || rough ? null : destroys(least ?? 0, model);
     if (killed) {
       entry.drive = "damaged";
       entry.destroyed = true;
@@ -1141,8 +1205,9 @@ function typicallyPast(amps, model, supply) {
  * What to say about a current that is too large, or null.
  *
  * **Only ever too large.** Every resistance the caller supplies is the upper
- * bound a datasheet guarantees, so `amps` is a lower bound on the real current:
- * over a rating it is a fact, under one it says nothing.
+ * bound a datasheet guarantees, and other pins are taken at no resistance where
+ * that leaves less (`leastAmps`), so `amps` is a lower bound on the real
+ * current: over a rating it is a fact, under one it says nothing.
  *
  * **A rated current and an absolute maximum are different claims**, and this is
  * the distinction the whole of `damaged` rests on. A rated continuous current
```

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
