---
id: OH-516
title: A part with no model anywhere on the bench hides every part's current, and
  that an LED is destroyed
status: blocked
priority: P2
owner: worker/oh-516
created: '2026-12-25'
---

Found in OH-486. One part with no model on the bench makes `analyse` in webui/static/circuit.js withhold the current of every part and the verdict "damaged", also where no value of that part can change either. Measured under node on the Uno supply the tests use (5 V), a bare 2.2 V LED (30 ohm) from 5V to GND and a buzzer with no model that has one leg wired, to a node nothing else is on. The LED is "lit", with no current given, and warned of "at least 93 mA through it, past the 20 mA this part is rated for". With any resistor in place of the buzzer the LED is "Destroyed: at least 93 mA through a part whose absolute maximum is 30 mA". So the page shows a lit LED where the part would be dead. It is so on master and after OH-486's patch, which decides per part whether the value can reach it, by `noMinimum` and `mayBeFed`. Needs: a part that the value cannot reach gives its current and its verdict as it does with no such part on the bench, and one it can reach still gives neither. Done when a test in tests/webui/test_circuit.py gives this bench and one the value reaches, and fails on the code before. Take it after OH-486. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

## Milestones

- [x] `analyse` given the ticket's bench (5 V Uno supply, a bare 2.2 V LED from 5V to GND, a buzzer with no model with one leg wired) gives the LED "damaged" and "Destroyed: at least 93 mA", as with a resistor in place of the buzzer, in a test in tests/webui/test_circuit.py that fails on the code before
- [x] On a bench where the buzzer's value reaches one LED and not another, the one it cannot reach gives its current and the other gives no current and no verdict, in a test, and the bench note claims neither more nor less than that
- [x] On random benches with a part with no model, no current and no "destroyed" is given that some value tried for that part makes false, and the parts that gained a current are counted
- [x] The change applies over the patches it stands on (OH-474, OH-483, OH-482, OH-488, OH-486), and over the others waiting for the same files, failing nothing there that they do not already fail
- [x] Every test suite and every row of `python tools/checkall.py` passes with the change, or fails only where its base does
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after the patches it stands on and its tests pass from it

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files.

## Where it stands, 2026-12-25

**The fix is written, reviewed and tested, and is not on master.** It is the patch below, and it goes on after OH-474's, OH-483's, OH-482's, OH-488's, OH-486's and then OH-500's. OH-161 claims three of its four files, so this ticket is `blocked` and claims nothing.

### What it does

- **The bench above:** the LED is "damaged" and told "Destroyed: at least 93 mA through a part whose absolute maximum is 30 mA", the same as with a resistor in place of the buzzer.
- **How:** `analyse` counted the parts with no model and, if there was one, withheld every current and verdict. That count is gone. OH-488 and OH-486 already turn away each part whose figure the unknown value could make wrong, before this point, so what is left keeps its figure.
- **What stays hidden:** the part with no model itself, and every part its value could move. They get no current, no warning and no verdict.
- **The bench note** now says "A part on this bench publishes no electrical model, so no current is reported for it, or where its real value could make the figure wrong."
- **Comments** that described the old rule are corrected in circuit.js, webui/static/parts.js and tools/import_3d_model.py.
- **Over OH-471** there is one more change: OH-500's `leastAmps` now asks what the part with no model hides at each of a pull-up's two figures. Without it a minimum could rest on that part where only the stronger pull-up lights it.

### What was run

- **tests/webui/test_circuit.py:** 105 pass. Against the code before, three fail, the new test for this ticket among them. Each of 10 mutations of the changed lines fails a test, and each of 11 over OH-514 and OH-471.
- **195,000 random benches** with a part with no model, on this branch and those over OH-514, OH-471 and both. Each was solved again with a range of resistors in that part's place. No current and no "destroyed" was false, and none that the code before gave was lost. With the guard taken out on purpose the same script finds 4,375 false currents and 117 false verdicts.
- **What is gained:** on 80,000 of those benches, 34,700 of 320,043 parts have a current they did not have, and 10,751 are now said to be destroyed.
- **An opus reviewer** who did not write the change approved all six branches named below. About 459,000 random benches of its own gave no false current shown, no false "destroyed" and no false pin sentence. Two comments were tidied after it. It found two false "at least" sentences on parts too faint to draw, only over OH-471: see "Found on the way".
- **Every suite** passes over origin/master at a0446a5f with the six patches and this one taken out of this file, with skips for corpora and toolchains this machine lacks.
- **Checkers:** licences, deltas, banned symbols, board claims, ticket claims, the ticket guard's self-test, facts and the board-source page pass. Layering, board contract and part schemas were skipped, with this change and without it, because there is no PICSimLab source here. `ruff` is not installed here, so no lint was run, and nothing was looked at in a browser.

### Over the waiting patches

`test_circuit.py` passes on each branch below: 109 with OH-514, 132 with OH-471, 136 with both, 135 with OH-471 and OH-491, and 142 with OH-471, OH-476, OH-481 and OH-493. With OH-471, OH-491, OH-492 and OH-504 it applies cleanly and all 141 pass. Without OH-471, one test fails over OH-492 and two over OH-491 and OH-504, and the same ones fail there without this change.

- **Over OH-514** one line conflicts, the lit part's reason. It becomes `` : `${atLeast(least, model)} through it`; ``.
- **Over OH-471** the reason lines are in `carrying`, and the extra change to `leastAmps` is needed.

### Found on the way

- **OH-523:** on a board whose drive is only typical, a weaker pin can undercut an "at least".
- **OH-524:** a part with no model and three legs is handled by its first two only.
- **OH-525:** no test holds the 1e-7 A below which a part with no model is taken to carry nothing. Over OH-471 that floor can let a false "at least" through, on a part of under about 10 ohm that is too faint to draw. The code before did not say that sentence there.
- **OH-520**, already filed, was met again: a pull-up can turn a current round.

### To land it

1. Land OH-474, OH-483, OH-482, OH-488, OH-486 and then OH-500, by the steps in their tickets. OH-514 can go before this or after it.
2. Check that OH-161 no longer claims the files, then `python tools/tickets.py set OH-516 --touch webui/static/circuit.js tests/webui/test_circuit.py webui/static/parts.js tools/import_3d_model.py`.
3. Cherry-pick the last commit of the local branch for what is there: `oh-516-owner`, `oh-516-over-514`, `oh-516-over-471`, `oh-516-over-514-over-471`, `oh-516-over-491` or `oh-516-over-493`.
4. **If those branches are gone**, take the patch out of this file, `git apply --3way` it, and settle the lines named above.
5. Run the suites and `python tools/checkall.py`.

**Note 2026-12-25:** Waits for OH-474, OH-483, OH-482, OH-488, OH-486 and OH-500 to land and for OH-161 to give back its files. The local branches are `oh-516-owner` at 01238296, `oh-516-over-514` at af8bea26, `oh-516-over-471` at 3e21a842, `oh-516-over-514-over-471` at 3f38fa21, `oh-516-over-491` at 5a683dc3 and `oh-516-over-493` at 3819e0b8. OH-517's branches hold an earlier copy of the first four, which differs in two comments only; the last commit of each still applies on these. Files: webui/static/circuit.js, tests/webui/test_circuit.py, webui/static/parts.js and tools/import_3d_model.py.

## The patch

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 83f1e6fa61eedeb1053c3735bc6abe5bd3398283..5710e64d17921e88e08d8ccfcdc19913be6f139d 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -685,14 +685,14 @@ def test_a_board_with_no_supply_model_computes_nothing(tmp_path):
     assert got["note"]
 
 
-def test_a_part_with_no_electrical_model_suppresses_every_current(tmp_path):
+def test_a_part_with_no_electrical_model_suppresses_a_current_it_could_change(tmp_path):
     """The buzzer, and why it takes the LED's number with it.
 
     `tools/import_3d_model.py` publishes no `Electrical` for a 12 mm buzzer
     because a generic mesh does not say whether it drew a magnetic coil or a
     piezo element, and those differ by three orders of magnitude. So it is a
     conductor of unknown value — and a value nobody can state, standing in a
-    circuit, decides the current through everything else in it. Reporting the
+    circuit, can decide the current through what else is in it. Reporting the
     LED's amps beside it would be reporting `ASSUMED_OHMS`.
     """
     got = run(tmp_path, """
@@ -1074,8 +1074,8 @@ def test_the_led_the_page_loads_carries_the_parameters_the_tests_use():
         assert LED["model"][JS_NAME[name]] == value, name
     # And every part in the catalogue publishes a model except the buzzer,
     # which deliberately does not -- see its comment, and
-    # `test_a_part_with_no_electrical_model_suppresses_every_current`. Stated
-    # as "the buzzer and nothing else" rather than "the LEDs and nothing else",
+    # `test_a_part_with_no_electrical_model_suppresses_a_current_it_could_change`.
+    # Stated as "the buzzer and nothing else" rather than "the LEDs and nothing else",
     # which is what it said until a resistor joined them: the rule was never
     # about the word LED, it is that a part whose behaviour cannot be stated
     # gets no model, and exactly one part is in that position.
@@ -1270,15 +1270,15 @@ def test_a_resistor_does_not_suppress_the_current_through_the_led_beside_it(tmp_
     """**The fault the netlist branch was one line away from having.**
 
     `analyse` counted every non-diode part as `assumed` — a conductor of
-    unknown value, which suppresses the reported current through *everything*
-    on the bench, because a stand-in resistance decides them all. That branch
-    was written when no part had a stated resistance, and the first one added
-    would have turned every LED beside it into a part with no number.
+    unknown value, which then suppressed the reported current through
+    *everything* on the bench. That branch was written when no part had a
+    stated resistance, and the first one added would have turned every LED
+    beside it into a part with no number.
 
     A current-limiting resistor whose presence deletes the current it limits is
     the opposite of the thing. The buzzer is still `assumed` and still does
-    exactly that, which is what makes this test about the distinction rather
-    than about the flag: the same bench, one part swapped.
+    that to an LED in series with it, which is what makes this test about the
+    distinction rather than about the flag: the same bench, one part swapped.
     """
     got = run(tmp_path, """
         const buzzer = {label: "12 mm buzzer",
@@ -1763,6 +1763,7 @@ def test_a_part_with_no_model_leaves_no_minimum_it_could_lower(tmp_path):
           const report = analyse({supply, pads: PADS, wires,
                                   parts: [LED, LED, third, ...more]});
           return {note: report.note ?? "",
+                  reasons: report.parts.map((part) => part.reason),
                   warnings: report.parts.map((part) => part.warning)};
         };
         const ohms = (value) => ({label: "R", terminals: buzzer.terminals,
@@ -1797,8 +1798,9 @@ def test_a_part_with_no_model_leaves_no_minimum_it_could_lower(tmp_path):
 
     beside = got["beside"]
     assert beside["warnings"][:3] == [None] * 3, beside
-    assert "Pin 12 carries at least 37 mA" in beside["warnings"][3], beside
-    assert "No current limiting: at least 93 mA" in beside["warnings"][4], beside
+    assert "Pin 12 carries at least 37 mA" in beside["note"], beside
+    assert "Destroyed: at least 37 mA" in beside["reasons"][3], beside
+    assert "Destroyed: at least 93 mA" in beside["reasons"][4], beside
     assert "Pin 13" not in beside["note"], beside
     for case, said in got["idle"].items():
         for warning in said["warnings"][:2]:
@@ -1855,6 +1857,8 @@ def test_a_part_beside_one_with_no_model_is_not_told_why_it_is_off(tmp_path):
           divided: uno(buzzer, [["positive", "5V"], ["negative", "12"]], own),
         });
         const across = [["positive", "5V"], ["negative", "GND"]];
+        const alone = (from, to) => say(UNO, PADS, [LED],
+                                        [[0, "anode", from], [0, "cathode", to]])[0];
         // Two reversed LEDs, and the buzzer's own leg on the other one.
         const series = say(UNO, PADS, [LED, LED, buzzer], [
           [0, "anode", "GND"], [0, "cathode", "k"], [1, "anode", "k"],
@@ -1901,6 +1905,7 @@ def test_a_part_beside_one_with_no_model_is_not_told_why_it_is_off(tmp_path):
           behind: behind(ohms(5)), low, past, shorted: [shorted("j"), shorted("GND")],
           under: [under(ohms(5)), under(ohms(1e12))],
           even: [even(ohms(1000)), even(ohms(1e12))],
+          alone: {pin: alone("13", "GND"), rails: alone("5V", "GND")},
           lit: {...kept("13", "GND"), rails: uno(buzzer, across, ["5V", "GND"])},
           reversed: {...kept("GND", "13"), rails: uno(buzzer, across, ["GND", "5V"])},
         }));
@@ -1919,10 +1924,12 @@ def test_a_part_beside_one_with_no_model_is_not_told_why_it_is_off(tmp_path):
     assert "nothing is driving it" in got["even"][0]["reason"], got["even"]
     assert "2.50 V above" in got["even"][1]["reason"], got["even"]
 
+    # The buzzer is on the bench, and in none of these is it in the circuit.
     for case, part in got["lit"].items():
-        assert part["drive"] == "lit", (case, part)
-        # The buzzer is on the bench, and in none of these is it in the circuit.
-        assert "same circuit" not in part["reason"], (case, part)
+        assert part["drive"] == "damaged", (case, part)
+        alone = got["alone"]["rails" if case == "rails" else "pin"]
+        # Not to the last digit: `GMIN` hangs off the buzzer's far node too.
+        assert part == {**alone, "amps": pytest.approx(alone["amps"])}, case
     for case, part in got["reversed"].items():
         assert "5.00 V above" in part["reason"], (case, part)
     assert "nothing is driving it" in got["low"][0]["reason"], got["low"]
@@ -1933,6 +1940,74 @@ def test_a_part_beside_one_with_no_model_is_not_told_why_it_is_off(tmp_path):
         assert "at the same voltage" in resistor["reason"], got["shorted"]
 
 
+def test_a_part_with_no_model_hides_only_what_its_value_could_change(tmp_path):
+    """**A buzzer that leads nowhere hides no other part's current** (OH-516).
+    A bare LED from 5V to GND, and one leg of the buzzer on a node nothing
+    else is on: the LED was "lit" with no current, "a part with no electrical
+    model is on the bench", under a warning that said at least 93 mA. That is
+    past its 30 mA absolute maximum, so it is destroyed, as it is with a
+    resistor on that dead end or with nothing there.
+
+    Where the value does reach a part, that part still has neither a current
+    nor a verdict: 5 ohms beside the LED on pin 13 put it out. The one between
+    two rails on the same bench has both, and so does one a pin feeds through
+    a resistor. The bench note says which is which."""
+    got = run(tmp_path, """
+        const buzzer = {label: "12 mm buzzer",
+                        terminals: ["negative", "positive"], model: null};
+        const blank = {...buzzer, model: {kind: "buzzer"}};
+        const at = (part, terminal, pad) => ({pad, part, terminal});
+        const say = (parts, wires) => {
+          const pads = PADS.map((pad) => (pad.name === "12"
+            ? {...pad, state: "high"} : pad));
+          const {parts: said, note} = analyse({supply: UNO, pads, parts, wires});
+          return {parts: said, note};
+        };
+        const rails = [at(0, "anode", "5V"), at(0, "cathode", "GND")];
+        const nowhere = [...rails, at(1, "positive", "GND"), at(1, "negative", "j")];
+        const swapped = nowhere.map((wire) => (wire.part === 0 ? wire
+          : {...wire, terminal: wire.terminal === "positive" ? "lead A" : "lead B"}));
+        // Pin 12 feeds an LED through a resistor; pin 13 an LED and the buzzer.
+        const some = (third) => say([LED, LED, third, LED, RESISTOR], [
+          ...rails, at(1, "anode", "13"), at(1, "cathode", "GND"),
+          at(2, "positive", "13"), at(2, "negative", "GND"),
+          at(4, "lead A", "12"), at(4, "lead B", "k"),
+          at(3, "anode", "k"), at(3, "cathode", "GND")]);
+        console.log(JSON.stringify({
+          alone: say([LED], rails), resistor: say([LED, RESISTOR], swapped),
+          nowhere: [buzzer, blank].map((part) => say([LED, part], nowhere)),
+          some: [buzzer, blank].map(some),
+          real: some({...buzzer, model: {kind: "resistor", ohms: 5}}),
+        }));
+    """)
+    alone = got["alone"]["parts"][0]
+    assert alone["drive"] == "damaged" and alone["destroyed"], alone
+    assert "Destroyed: at least 93 mA" in alone["reason"], alone
+    assert got["resistor"]["parts"][0] == alone, got["resistor"]
+    for said in got["nowhere"]:
+        assert said["parts"][0] == alone, said
+        assert said["parts"][1]["amps"] is None, said
+
+    real = got["real"]["parts"]
+    assert real[1]["drive"] == "off", real
+    for said in got["some"]:
+        rails, reached, buzzer, fed, resistor = said["parts"]
+        assert rails == alone, said
+        assert reached["drive"] == "unanswerable", said
+        for part in (reached, buzzer):
+            assert part["amps"] is None and not part["destroyed"], said
+            assert part["warning"] is None, said
+        assert fed == real[3] and fed["amps"] is not None, said
+        assert resistor == real[4] and resistor["amps"] is not None, said
+
+    # What the note says is true of each: none for the part itself, nor where
+    # its value could make one wrong, and it claims nothing of the others.
+    for said in got["nowhere"] + got["some"]:
+        assert ("no current is reported for it, or where its real value could "
+                "make the figure wrong.") in said["note"], said
+        assert "any of them" not in said["note"], said
+
+
 def test_a_minimum_holds_when_another_pin_is_stronger_than_its_worst(tmp_path):
     """**A stronger second pin leaves the first one less, so "at least" is
     what it leaves** (OH-500). Two bare LEDs on 13 and 10 ohms from 13 to 12,
@@ -2012,17 +2087,22 @@ def test_a_minimum_holds_when_another_pin_is_stronger_than_its_worst(tmp_path):
           const pads = PADS.map((pad) => ({...pad, state: states[pad.name] ?? pad.state}));
           const driven = Object.keys(states);
           out[name] = [];
-          // The bench as published, then with every set of its pins stronger.
+          // The bench as published, then with every set of its pins stronger,
+          // and with real values in the place of a part with no model.
+          const real = parts.some((part) => !part.model) ? [5, 1000, 1e6] : [null];
           for (let set = 0; set < 2 ** driven.length; set += 1) {
             for (const factor of set ? [0.5, 0.001] : [1]) {
               const pins = Object.fromEntries(driven.map((pin, bit) => {
                 const by = (set >> bit) & 1 ? factor : 1;
                 return [pin, {sourceOhms: UNO.sourceOhms * by, sinkOhms: UNO.sinkOhms * by}];
               }));
-              const report = analyse({supply: {...UNO, ...more, pins}, parts, wires, pads});
-              out[name].push({
-                said: [report.note, ...report.parts.map((part) => part.warning)].join(" "),
-                parts: report.parts});
+              for (const value of set ? real : [null]) {
+                const report = analyse({supply: {...UNO, ...more, pins}, wires, pads,
+                  parts: parts.map((part) => (part.model || !value ? part : ohms(value)))});
+                out[name].push({
+                  said: [report.note, ...report.parts.map((part) => part.warning)].join(" "),
+                  parts: report.parts});
+              }
             }
           }
         }
diff --git a/tools/import_3d_model.py b/tools/import_3d_model.py
index aa816a87e394636b9dd81b0600d70c65e66bf4b1..a5c33abee16abeb132c17d01fede02c85e393124 100644
--- a/tools/import_3d_model.py
+++ b/tools/import_3d_model.py
@@ -2121,8 +2121,8 @@ class Electrical:
 
     #: What kind of element this is in the netlist. `diode` is the only one so
     #: far, and a part with no `Electrical` at all is honestly modelled as a
-    #: conductor of unknown value -- see `analyse`, which then refuses to report
-    #: a current for anything on that bench.
+    #: conductor of unknown value -- see `analyse`, which then reports no
+    #: current that its real value could make wrong.
     kind: str
     #: name -> (value in SI units, where the value came from).
     cited: dict[str, tuple[float, str]]
@@ -2332,9 +2332,9 @@ class Part:
     #: What it does in a circuit, or `None` for a part nobody has published one
     #: for. **`None` is a real answer and not a gap**: `circuit.js` treats such
     #: a part as a conductor of unknown value, which still needs a complete
-    #: circuit to do anything and produces no current claim for the bench it is
-    #: on. Inventing a resistance to fill this in would decide every other
-    #: part's current by it.
+    #: circuit to do anything and leaves no current claim that its real value
+    #: could change. Inventing a resistance to fill this in would decide those
+    #: currents by it.
     electrical: Electrical | None = None
     #: KiCad's footprint for it, as `Library.pretty/name.kicad_mod`, for a part
     #: whose leads `lead_tips` cannot find: a surface-mount one, whose leads
@@ -2534,8 +2534,8 @@ PARTS: tuple[Part, ...] = (
     #: mesh does not say which it drew, and the two are not distinguishable
     #: from the outside of a plastic can. So it is a conductor of unknown
     #: value: it still needs a complete circuit before it shows anything, and
-    #: `circuit.js` reports no current for any bench it stands on rather than
-    #: letting a number invented here decide an LED's.
+    #: `circuit.js` reports no current that its real value could make wrong,
+    #: rather than letting a number invented here decide an LED's.
     Part(library="Buzzer_Beeper", name="Buzzer_12x9.5RM7.6", label="12 mm buzzer",
          lens="#ce6d26", terminals=("negative", "positive"),
          step_pin=(20394, "89359e7649ee81e9ccf6c41ffe8c31d53c6d65b85ac4f4c12c5b4a07ba02e956")),
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 0205d34d5427d91203054a190895a72c63353a6a..fc27dd75c9fe26ba58ed8425a12efccc8b781cda 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -169,7 +169,7 @@ export const OFF_OHMS = 1e9;
 export const MAX_PASSES = 40;
 
 //: Ohms stood in for a part whose electrical behaviour nobody published — see
-//: `analyse`, which refuses to report a current for any bench containing one.
+//: `analyse`, which reports no current that it could make wrong (OH-516).
 //: It exists to make such a part a conductor rather than a break, so that a
 //: circuit through it still closes.
 export const ASSUMED_OHMS = 1000;
@@ -601,7 +601,6 @@ export function analyse(bench) {
                    `is a short circuit, not a circuit this can solve.` };
   }
 
-  let assumed = 0;
   for (const [index, part] of bench.parts.entries()) {
     if (!wired.has(index)) continue;
     const model = part.model;
@@ -631,7 +630,7 @@ export function analyse(bench) {
     const b = nodeOf(terminalKey(index, names[1]));
     // `assumed` on the element too, so that no input is read off a node a
     // stood-in value moves (OH-161).
-    if (!model) { assumed++; elements.push({ kind: "resistor", id: `part:${index}`, a, b, ohms: ASSUMED_OHMS, assumed: true }); continue; }
+    if (!model) { elements.push({ kind: "resistor", id: `part:${index}`, a, b, ohms: ASSUMED_OHMS, assumed: true }); continue; }
     if (model.kind === "diode") {
       elements.push({ kind: "diode", id: `part:${index}`,
                       a: nodeOf(terminalKey(index, model.from)),
@@ -639,18 +638,17 @@ export function analyse(bench) {
                       volts: model.forwardVolts, ohms: model.seriesOhms });
     } else if (model.ohms) {
       // **A stated resistance is a published model like any other**, so this
-      // does NOT count towards `assumed`. It used to: the branch was written
-      // when no such part existed, and the first resistor on the bench would
-      // have suppressed the current through every LED beside it -- the exact
+      // is NOT `assumed`. It used to be: the branch was written when no such
+      // part existed, and the first resistor on the bench would have
+      // suppressed the current through every LED beside it -- the exact
       // opposite of what a current-limiting resistor is for.
       elements.push({ kind: "resistor", id: `part:${index}`, a, b,
                       ohms: model.ohms });
     } else {
       // A model that is neither a diode nor a resistance is a part whose
       // behaviour nobody has stated, whatever else it says about itself. It
-      // stands in as `ASSUMED_OHMS` and takes every current on this bench with
-      // it, which is what `assumed` means.
-      assumed++;
+      // stands in as `ASSUMED_OHMS` and takes with it every current that its
+      // real value could make wrong, which is what `assumed` means.
       elements.push({ kind: "resistor", id: `part:${index}`, a, b,
                       ohms: ASSUMED_OHMS, assumed: true });
     }
@@ -913,16 +911,14 @@ export function analyse(bench) {
     const least = rough ? amps : leastAmps(amps,
       ...(signed > 0 ? [busiest.a, busiest.b] : [busiest.b, busiest.a]),
       (again) => Math.sign(signed) * again.amps[busiest.id]);
-    entry.amps = assumed ? null : least;
-    entry.reason = assumed
-      ? "conducting, but a part with no electrical model is on the bench"
-      : rough
-        ? `about ${milliamps(amps)} through it, at the ${supply.chip}'s ` +
-          `typical drive -- not a bound`
-        : least === null
-          ? "conducting, but a pin stronger than its datasheet's worst case " +
-            "could leave it less, so no current is claimed"
-          : `at least ${milliamps(least)} through it`;
+    entry.amps = least;
+    entry.reason = rough
+      ? `about ${milliamps(amps)} through it, at the ${supply.chip}'s ` +
+        `typical drive -- not a bound`
+      : least === null
+        ? "conducting, but a pin stronger than its datasheet's worst case " +
+          "could leave it less, so no current is claimed"
+        : `at least ${milliamps(least)} through it`;
     // The busiest driven pin this part reaches. One part can touch two of
     // them -- an LED from a high pad to a low one -- and the one that is
     // closest to its limit is the one worth naming.
@@ -938,7 +934,7 @@ export function analyse(bench) {
     // its datasheet's absolute maximum is not a lit part with a caption -- it
     // is a destroyed one, and drawing it glowing beside a paragraph saying so
     // lets the picture win the disagreement.
-    const killed = assumed || rough ? null : destroys(least ?? 0, model);
+    const killed = rough ? null : destroys(least ?? 0, model);
     if (killed) {
       entry.drive = "damaged";
       entry.destroyed = true;
@@ -1005,10 +1001,10 @@ export function analyse(bench) {
     notes.push(...readDevices(bench, report, wiring, nodeOf, solved, grouped,
                               isBlind));
   }
-  if (assumed) {
-    notes.push("One part on this bench publishes no electrical model, so no " +
-               "current is reported for any of them: a value stood in for it " +
-               "would decide theirs.");
+  if (standIns.length) {
+    notes.push("A part on this bench publishes no electrical model, so no " +
+               "current is reported for it, or where its real value could " +
+               "make the figure wrong.");
   }
   if (bench.parts.length > 1 && midAir
       && !bench.wires.some((wire) => wire.from !== undefined)) {
diff --git a/webui/static/parts.js b/webui/static/parts.js
index 4cb194f6ec749afa1a43179114ec121b44c1aff5..decc56833891e470cb7477dcb3acb266747963c0 100644
--- a/webui/static/parts.js
+++ b/webui/static/parts.js
@@ -244,11 +244,11 @@ function electricalOf(extras) {
     seriesOhms: spec.series_ohms,
     //: The resistance of a part that is a resistance. **Named here or it is
     //: dropped in transit** -- `analyse` reads `model.ohms`, and a value the
-    //: glTF carries but this function does not copy makes the part a conductor
-    //: of unknown value that suppresses every current on the bench. That is
-    //: exactly what happened to `absolute_amps` on its first pass, which is
-    //: why `test_circuit.py`'s `JS_NAME` now checks every published number has
-    //: a spelling here.
+    //: glTF carries but this function does not copy makes the part one of
+    //: unknown value that suppresses every current it could make wrong. That is
+    //: exactly what happened to `absolute_amps` on its first pass, which is why
+    //: `test_circuit.py`'s `JS_NAME` now checks every published number has a
+    //: spelling here.
     ohms: spec.ohms,
     ratedAmps: spec.rated_amps,
     //: The only number that can license "destroyed". Absent for a part whose
```

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-486 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
