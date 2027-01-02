---
id: OH-488
title: A pin and a lit part beside one with no published model are told at least a
  current that a real value could lower
status: blocked
priority: P2
owner: worker/oh-488
created: '2026-12-24'
---

Found in OH-482. `analyse` in webui/static/circuit.js stands a resistor (`ASSUMED_OHMS`) in for a part with no model, says on the bench note that no current is reported for any part, and still states two currents from that value: a pin's ("Pin 13 carries at least N mA", `pinSentence`) and a lit part's ("No current limiting: at least N mA through it"). Measured under node on an Uno supply (5 V, 40 ohm source): two bare 2.2 V LEDs (30 ohm) from 13 to GND, 13 high, and a buzzer with no model from 13 to 5V. Each LED's warning says "Pin 13 carries at least 50 mA ... past the 40 mA absolute maximum ... which is permanent". With 5 ohm in place of the buzzer the pin carries 16 mA. With the buzzer from 13 to GND each LED is told "at least 24 mA through it", and with 5 ohm there both LEDs are off. It is so on master and after the patches of OH-474, OH-483 and OH-482. Needs: neither sentence gives a number that the value of a part with no model could make false, and a pin and a part that value cannot reach keep theirs. Done when a test in tests/webui/test_circuit.py gives both benches and fails on the code before. Take it after OH-474, OH-483 and OH-482: OH-482 withholds a pin's current beside an unknown pad by asking `moves`, and the same question can be asked of a part with no model. OH-486 is the same fault in what a part that is off is told, so the two are best done together. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-24:** Likely fix for the pin's half, tried while reviewing OH-482: in the `pinAmps` loop of `analyse`, ask `isBlind(nodeOf(...))` of the pin's own node in place of the guard OH-482 adds, not beside it. `isBlind` (OH-483) already covers both an unknown pad and a part with no model. The tests in tests/webui/test_circuit.py all pass with it, and on the reviewer's random benches with such a part the pin sentences a real value could make false went from 1,679 of 20,378 to 0 of 9,709. It withholds more than OH-482 does, true sentences among them. It does not touch the lit part's own "at least", which still needs its own answer.

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches of OH-474, OH-483 and OH-482. OH-486 is held by another session at the same time: this ticket keeps to the pin's current and what a lit part is warned of, and leaves what an off part is told to OH-486.

## Milestones

- [x] `analyse` given two bare LEDs from 13 to GND, 13 high, and a buzzer with no model from 13 to 5V states no current for pin 13, in the note or in a part's warning, in a test in tests/webui/test_circuit.py that fails on the code before
- [x] `analyse` given the same two LEDs and the buzzer from 13 to GND warns neither LED of a current through it, in a test that fails on the code before
- [x] A pin and a lit part that no value of the part with no model can reach keep their sentences on the same bench, in a test, and every test already in tests/webui/test_circuit.py passes
- [x] On random benches with a part with no model, no pin sentence and no lit part's sentence is left that some real value of it makes false, counted before and after
- [x] The change applies over OH-474, OH-483 and OH-482 on origin/master, and over the patches waiting for the same files, failing nothing there that they do not already fail
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after OH-474's, OH-483's and OH-482's and its tests pass from it

## Where it stands, 2026-12-25

**The fix is written, reviewed and tested, and is not on master.** It is the patch below, and it goes on after OH-474's, OH-483's and then OH-482's. OH-161 claims both files, so this ticket is `blocked` and claims nothing.

### What it does

- **The buzzer from 13 to 5V:** nothing states a current for pin 13 any more, neither the note nor a part.
- **The buzzer from 13 to GND:** neither LED is told "at least 24 mA through it".
- **What keeps its sentence:** a pin and a lit part that the buzzer's value cannot move, on the same bench. Every sentence stays when the buzzer carries nothing: a leg in mid-air or on an input, both legs on one pin, or an LED that is off in series with it. With no current there is no voltage across it, so the same solution holds at any value.
- **How:** `analyse` asks a new `noMinimum(node)` of the pin, in place of OH-482's own check, which it covers, and of a lit part's legs before it is warned. It is true where an unknown pad can move the node, or a part with no model that carries current in the solve.
- **What does not change:** OH-483's `isBlind`, and so every input and device; and a lit part's own state, which is still "lit" with no current. OH-486 has the wording of parts that are off.

### Sentences it no longer gives

Some true warnings go with the false ones, as in OH-474, OH-483 and OH-482: `moves` says that a value could move a node, not by how much. On the random benches below, 2,702 pin sentences and 802 of lit parts were withheld that held at every value tried. Keeping them needs a solve at each value the part could have.

### What was run

- **tests/webui/test_circuit.py:** 102 pass. Against the code before, only the new test fails. Each of 13 mutations of the new lines fails at least one test.
- **80,000 random benches**, each solved again at a range of values for the part with no model (20,000 on each of four seeds). False pin sentences went from 3,091 of 15,395 to 0 of 9,602, and false sentences of lit parts from 1,791 of 11,514 to 0 of 8,921. No sentence was added and nothing else in the report changed.
- **The reviewer's own random benches**, 34,131 of them, with typical supplies, potentiometers and unknown pads: 2,104 false pin sentences, 1,630 of lit parts and 688 typical ones before, none after. No input changed.
- **The reviewer's second set**, 54,940 benches with up to four parts with no model at independent values: no false sentence of any kind.
- **Every suite** passes, with skips for corpora and toolchains this machine lacks. So do the licence, delta, banned-symbol, board-claim, ticket-claim and facts checks. The layering, board-contract and part-schema checks were skipped, because there is no PICSimLab source here.
- **Over the other waiting patches:** nothing fails over OH-476. Over OH-471, and over OH-471 with OH-476 and OH-481, `test_what_an_uno_cannot_hold_does_not_stop_a_button_beside_it` fails, and it fails there without this change too.

### Found on the way

- **OH-500:** a pin tied through a part to another driven pin is told "at least" a current that a stronger second pin would lower, with every part's model published.
- A part with no model is stood in between its first two terminals only, so one with a third would leave that leg unguarded, here as before. The only part here with no model is the buzzer, which has two, so no ticket was filed.

### To land it

1. Land OH-474, OH-483 and then OH-482, by the steps in their tickets.
2. Check that OH-161 no longer claims the two files, then `python tools/tickets.py set OH-488 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
3. Take the patch out of this file and `git apply --3way` it, or cherry-pick the last commit of the local branch `oh-488-owner`.
4. **If OH-471 landed first**, cherry-pick the last commit of the local branch `oh-488-over-471` instead.
5. Run the suites and `python tools/checkall.py`. OH-486 goes on after this one.

**Note 2026-12-25:** Waits for OH-474, OH-483 and OH-482 to land and for OH-161 to give back its files. The branches are `oh-488-owner` at f89c2078 and `oh-488-over-471` at d886700f. Files: webui/static/circuit.js and tests/webui/test_circuit.py.

## The patch

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index a08e44ed343f3baf4cb55db4c03d31b47ed71bbb..774074d5deb708c2123543824ff42292e29dc43a 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -1737,6 +1737,73 @@ def test_a_pin_an_unknown_pad_could_feed_is_given_no_minimum(tmp_path):
     assert "Pin 13 carries at least 125 mA" in got["rail"], got["rail"]
 
 
+def test_a_part_with_no_model_leaves_no_minimum_it_could_lower(tmp_path):
+    """**"At least" is not said of a current that a made-up value decided**
+    (OH-488). Two bare LEDs from 13 to GND and a buzzer with no model: from 13
+    to 5V the note said pin 13 carries "at least 50 mA", and 5 ohms in the
+    buzzer's place leave it 16. From 13 to GND each LED was told "at least
+    24 mA through it", and 5 ohms there put both out.
+
+    What that value cannot reach keeps its sentence: a pin and a part beside
+    them, an LED between two rails, and all of them when the buzzer carries
+    nothing and so carries nothing at any value: a leg in mid-air or on an
+    input, both on one pin, or an LED that is off in series with it."""
+    got = run(tmp_path, """
+        const buzzer = {label: "12 mm buzzer",
+                        terminals: ["negative", "positive"], model: null};
+        const blank = {...buzzer, model: {kind: "buzzer"}};
+        const at = (part, terminal, pad) => ({pad, part, terminal});
+        const leds = [at(0, "anode", "13"), at(0, "cathode", "GND"),
+                      at(1, "anode", "13"), at(1, "cathode", "GND")];
+        const to = (pad) => [...leds, at(2, "positive", "13"),
+                             ...(pad ? [at(2, "negative", pad)] : [])];
+        const say = (third, wires, more = [], supply = UNO) => {
+          const report = analyse({supply, pads: PADS, wires,
+                                  parts: [LED, LED, third, ...more]});
+          return {note: report.note ?? "",
+                  warnings: report.parts.map((part) => part.warning)};
+        };
+        const ohms = (value) => ({label: "R", terminals: buzzer.terminals,
+                                  model: {kind: "resistor", ohms: value}});
+        const beside = [at(3, "anode", "5V"), at(3, "cathode", "12"),
+                        at(4, "anode", "5V"), at(4, "cathode", "GND")];
+        console.log(JSON.stringify({
+          blind: {
+            feeds: say(buzzer, to("5V")), loads: say(buzzer, to("GND")),
+            blank: say(blank, to("5V")),
+            turned: say(buzzer, [...leds, at(2, "negative", "13"),
+                                 at(2, "positive", "GND")]),
+            typical: say(buzzer, to("GND"), [], {...UNO, typical: true}),
+          },
+          real: {feeds: say(ohms(5), to("5V")), loads: say(ohms(5), to("GND"))},
+          beside: say(buzzer, [...to("GND"), ...beside], [LED, LED]),
+          idle: {
+            midAir: say(buzzer, to(null)), blank: say(blank, to(null)),
+            input: say(buzzer, to("11")), shorted: say(buzzer, to("13")),
+            off: say(buzzer, [...to(null), {pad: null, part: 3,
+                 terminal: "cathode", from: {part: 2, terminal: "negative"}},
+                 at(3, "anode", "GND")], [LED]),
+          },
+        }));
+    """)
+    for case, said in got["blind"].items():
+        assert "Pin 13" not in said["note"], (case, said)
+        assert said["warnings"] == [None] * 3, (case, said)
+    # The two real values that made the old sentences false.
+    assert "Pin 13" not in str(got["real"]["feeds"]), got["real"]
+    assert got["real"]["loads"]["warnings"][:2] == [None] * 2, got["real"]
+
+    beside = got["beside"]
+    assert beside["warnings"][:3] == [None] * 3, beside
+    assert "Pin 12 carries at least 37 mA" in beside["warnings"][3], beside
+    assert "No current limiting: at least 93 mA" in beside["warnings"][4], beside
+    assert "Pin 13" not in beside["note"], beside
+    for case, said in got["idle"].items():
+        for warning in said["warnings"][:2]:
+            assert "No current limiting: at least 25 mA" in warning, (case, said)
+            assert "Pin 13 carries at least 51 mA" in warning, (case, said)
+
+
 # --- the first three-terminal part (OH-126) ----------------------------------
 
 
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 7ec96b5f63d40d6dab4a10f48fabf3a814285e38..74dd618b6131958e46b67a48ff425d8ba02f67ce 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -653,13 +653,23 @@ export function analyse(bench) {
     if (pad.state === "high" || pad.state === "low") drivenGroups.add(group);
     if (pad.state === "unknown") unpublished.push(at);
   }
+  //: The ones that can make "at least" false (OH-488): every such pad, and a
+  //: part with no model only where it carries current. One that carries none
+  //: has no voltage across it, so the same solution holds whatever its value.
+  //: The floor is above what an off diode leaks through `OFF_OHMS`, nanoamps.
+  const loosening = [...unpublished];
   for (const element of elements) {
-    if (element.assumed) unpublished.push(element.a, element.b);
+    if (!element.assumed) continue;
+    unpublished.push(element.a, element.b);
+    if (Math.abs(solved.amps[element.id]) > 1e-7) {
+      loosening.push(element.a, element.b);
+    }
   }
   //: Whether one of those can move a node. Asked of `moves` and not of
   //: `group`: a diode in between may be off only because of the value the
   //: solve stood in (OH-483).
   const isBlind = (node) => unpublished.some((at) => grouped.moves(at, node));
+  const noMinimum = (node) => loosening.some((at) => grouped.moves(at, node));
   //: Whether a part's current ran through a pin whose drive is only
   //: typical: the file header says what is then said, and what is not.
   const typical = (index, names) => supply.typical === true
@@ -676,11 +686,11 @@ export function analyse(bench) {
   const pinAmps = new Map();
   for (const pad of bench.pads) {
     if (pad.state !== "high" && pad.state !== "low") continue;
-    // **No current for a pin an unknown pad can move** (OH-482). The solve
-    // left that pad out, and it may be feeding the same parts, so the pin may
-    // carry less than was solved and "at least" would not hold.
-    if (bench.pads.some((other) => other.state === "unknown" && grouped.moves(
-      nodeOf(`pad:${other.name}`), nodeOf(`pad:${pad.name}`)))) continue;
+    // **No current for a pin a value nobody published can move.** The solve
+    // left an unknown pad out, and it may be feeding the same parts (OH-482);
+    // it gave a part with no model a value, and the real one may be larger or
+    // smaller (OH-488). Either way the pin may carry less than was solved.
+    if (noMinimum(nodeOf(`pad:${pad.name}`))) continue;
     const volts = solved.volts[nodeOf(`pad:${pad.name}`)];
     const ohms = driveOhms(bench.supply, pad.name, pad.state);
     pinAmps.set(pad.name, pad.state === "high"
@@ -825,8 +835,12 @@ export function analyse(bench) {
       const carrying = pinAmps.get(wire.pad);
       if (!pin || carrying > pin.amps) pin = { name: wire.pad, amps: carrying };
     }
-    entry.warning = rough ? typicallyPast(amps, model, supply)
-                          : warn(amps, bench.supply, model, pin);
+    // **No warning on a current such a value can move** (OH-488): the real
+    // part may leave less of it, or none.
+    if (!names.some((name) => noMinimum(nodeOf(terminalKey(index, name))))) {
+      entry.warning = rough ? typicallyPast(amps, model, supply)
+                            : warn(amps, bench.supply, model, pin);
+    }
     // **The verdict, and it outranks the picture.** A part carrying more than
     // its datasheet's absolute maximum is not a lit part with a caption -- it
     // is a destroyed one, and drawing it glowing beside a paragraph saying so
@@ -879,8 +893,8 @@ export function analyse(bench) {
   // maximum -- and the whole report used to say only "off ... cathode is in
   // mid-air": `warn` was reachable only through a lit part, and nothing in
   // that circuit lights. The pin's current is already in `pinAmps` whatever
-  // the parts do, unless an unknown pad can move the pin (OH-482), so the
-  // check belongs to the pin. A pin a surviving warning
+  // the parts do, unless a value nobody published can move the pin (OH-482,
+  // OH-488), so the check belongs to the pin. A pin a surviving warning
   // already names is skipped -- one sentence per fact, not one per place that
   // noticed it.
   for (const [name, amps] of pinAmps) {
```

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
