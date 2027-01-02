---
id: OH-517
title: A part with no published model is told it is off or lit from the value stood
  in for it
status: blocked
priority: P2
owner: worker/oh-517
created: '2026-12-25'
---

Found in OH-486, and not the same fault: OH-486 is what the parts beside it are told, this is what the part with no model is told itself. `analyse` in webui/static/circuit.js solves with `ASSUMED_OHMS` in place of a part with no model, and then calls that part "off" or "lit" by the current the stand-in carries. Measured under node on the Uno supply the tests use (5 V): 2 kohm from 5V to a node, 231 ohm and a buzzer with no model from the node to GND. The buzzer is "off", "no published electrical model for this part, so it is a conductor of unknown value and no current is claimed". With 5 ohm in its place it is "lit", 2.4 mA. It is so on master and after OH-486's patch, which withholds the two resistors' answers and leaves the buzzer's own. To settle first: the reason calls the part a conductor of unknown value, while OH-486 allows for one that does not conduct at all (it tries up to 1e12 ohm), and a comment in `analyse` says nobody claims that it conducts. Both should say the same. Needs: a part with no model is not told it is on or off where some value of its own would make that false, and keeps "off" where no value can give it a current (one leg wired, both legs on one node). Done when a test in tests/webui/test_circuit.py gives this bench and one that keeps its answer, and fails on the code before. Take it after OH-486. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches of OH-474, OH-483, OH-482, OH-488 and OH-486.

## Milestones

- [x] A new test in tests/webui/test_circuit.py gives the bench above, where the buzzer is told neither "off" nor "lit", and fails on the code before.
- [x] A test gives benches that keep "off", one leg wired and both legs on one node, and passes.
- [x] On random benches, no part with no model is told "off" or "lit" where some value of its own makes that false.
- [x] The reason text and the comments in `analyse` say the same about whether such a part conducts, and no text calls it a conductor.
- [x] All of tests/webui passes with the patch, and a reviewer who did not write it approves it.
- [x] The patch is in this ticket and applies to master after the patches it waits for.

## Where it stands, 2026-12-25

**The fix is written, tested and reviewed, and is not on master.** It is the patch below, and it goes on after the patches of OH-474, OH-483, OH-482, OH-488, OH-486, OH-500 and OH-516, in that order. OH-161 claims webui/static/circuit.js and tests/webui/test_circuit.py, so this ticket is `blocked` and claims nothing.

### What it does

- **The ticket's bench:** the buzzer is "unanswerable": "no published electrical model for this part, so nothing says how well it conducts, if at all".
- **It is never "lit".** Nobody states that such a part conducts, so no current through it is known.
- **It is "off" only where no value could give it a current:** one leg wired, both legs on one node, or nothing in the circuit that drives one through it. The reason is then "no current, whatever this part conducts: nothing here drives one through it".
- **How:** the part is asked whether it carries a current in the solve. One that carries none has no voltage across it, so the same solve holds at every value of its own. Only another part with no model, or a pad nobody can answer for, could change that, and OH-488's `noMinimum` and OH-486's `inLoop` find those.
- **The words agree now.** The part may not conduct at all. The comments in circuit.js and in tools/import_3d_model.py, and the line that tool prints, called it a conductor of unknown value; none does now.

### Answers it no longer gives

Some true answers go with the false ones. On the random benches below, 473 of 17,763 answers withheld (2.7%) held at every value tried. The rest were false at some value.

### What was run

- **tests/webui/test_circuit.py:** 106 pass. The new test fails on the code before. 15 of 16 mutations of the new lines fail at least one test; the other changes no answer.
- **Random benches**, each solved again at a range of values for the part with no model, for the ESP32-C3's supply and the Uno's. On 48,000 benches with 95,874 such parts, false answers went from 16,421 to 0. That was before the change moved onto the last version of OH-486, which left its own lines as they were. On 8,000 more benches with the patch below, with 15,968 such parts, they went from 2,753 to 0, and over OH-471 from 2,752 to 0.
- **Every suite** passes: 3,530 passed, 771 skipped, 6 expected failures.
- **Checkers:** the licence, delta, banned-symbol, board-claim, ticket-claim and facts checks pass, and so do the ticket guard's self-test and `render.py --check`. The layering, board-contract and part-schema ones are skipped, because there is no PICSimLab source here.
- **Review:** an opus reviewer who did not write the change approved all four commits below. Its own 140,559 random benches found no such part wrongly called "off" or "lit".
- **Over the other waiting patches**, tests/webui/test_circuit.py passes over OH-471, over OH-514, over both, over OH-491, over OH-491 with OH-504 on top, and over OH-476, OH-481 and OH-493 with OH-492 on top.

### Found on the way

- **OH-527:** a part is told no current flows through it, though a stronger pin than the datasheet's worst would drive one. That is about the parts beside this one too, and it needs OH-500's work.
- **Left as they are,** each of small effect:
  - Without OH-471, a buzzer fed only by a pad's pull-up is told "no current", because the solve does not have the pull-up yet. The OH-471 version below puts that right.
  - A buzzer across a 5 ohm resistor that carries only a pull-up's trickle is told "no current", though at 0.01 ohm it would carry 0.25 µA.
  - A part with no model and three terminals would be solved between its first two only. No part in the catalogue is one. OH-524 is that fault, seen from the parts beside it.

### To land it

1. Land OH-474, OH-483, OH-482, OH-488, OH-486, OH-500 and OH-516, by the steps in their tickets.
2. Check that OH-161 no longer claims the files, then `python tools/tickets.py set OH-517 --touch webui/static/circuit.js tests/webui/test_circuit.py tools/import_3d_model.py`.
3. Take the patch out of this file and `git apply --3way` it, or cherry-pick the last commit of the local branch that fits what has landed:

   | Landed before it | Local branch | Commit |
   |---|---|---|
   | the seven above | `oh-517-owner` | 863a41e3 |
   | and OH-514 | `oh-517-over-514` | deff8f10 |
   | and OH-471 | `oh-517-over-471` | 2313352f |
   | and both | `oh-517-over-471-over-514` | c7057f68 |

   Over OH-471 a pad's pull-up is a conductor too, so the version there reads both pull-up solves, and one more test holds that.
4. Run the suites and `python tools/checkall.py`. OH-518 and OH-527 go on after this one.

**Note 2026-12-25:** Waits for OH-474, OH-483, OH-482, OH-488, OH-486, OH-500 and OH-516 to land and for OH-161 to give back webui/static/circuit.js and tests/webui/test_circuit.py. The local branches are `oh-517-owner` at 863a41e3, `oh-517-over-514` at deff8f10, `oh-517-over-471` at 2313352f and `oh-517-over-471-over-514` at c7057f68. Files: those two and tools/import_3d_model.py, which nobody claims but OH-516 also changes.

## The patch

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 9c9f1fdf..0c1f8ad0 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -690,8 +690,8 @@ def test_a_part_with_no_electrical_model_suppresses_a_current_it_could_change(tm
 
     `tools/import_3d_model.py` publishes no `Electrical` for a 12 mm buzzer
     because a generic mesh does not say whether it drew a magnetic coil or a
-    piezo element, and those differ by three orders of magnitude. So it is a
-    conductor of unknown value — and a value nobody can state, standing in a
+    piezo element, and those differ by three orders of magnitude. So nobody
+    says how well it conducts — and a value nobody can state, standing in a
     circuit, can decide the current through what else is in it. Reporting the
     LED's amps beside it would be reporting `ASSUMED_OHMS`.
     """
@@ -711,7 +711,7 @@ def test_a_part_with_no_electrical_model_suppresses_a_current_it_could_change(tm
     # A coil of 5 ohms would put this LED out, so it is not called lit (OH-486).
     assert led["drive"] == "unanswerable"
     assert led["amps"] is None
-    assert buzzer["drive"] == "lit"
+    assert buzzer["drive"] == "unanswerable"
     assert buzzer["amps"] is None
     assert "no electrical model" in got["note"]
 
@@ -1269,7 +1269,7 @@ def test_a_resistor_makes_an_led_on_an_uno_a_circuit_that_warns_about_nothing(tm
 def test_a_resistor_does_not_suppress_the_current_through_the_led_beside_it(tmp_path):
     """**The fault the netlist branch was one line away from having.**
 
-    `analyse` counted every non-diode part as `assumed` — a conductor of
+    `analyse` counted every non-diode part as `assumed` — a part of
     unknown value, which then suppressed the reported current through
     *everything* on the bench. That branch was written when no part had a
     stated resistance, and the first one added would have turned every LED
@@ -2151,6 +2151,71 @@ def test_a_minimum_holds_when_another_pin_is_stronger_than_its_worst(tmp_path):
                 assert least >= part["amps"] * (1 - 2e-3), (name, index, part, least)
 
 
+def test_a_part_with_no_model_is_not_told_whether_it_is_on(tmp_path):
+    """**Nor does the made-up value answer for the part itself** (OH-517). 2
+    kohm from 5V to a node, 231 ohm and a buzzer with no model from the node to
+    GND: the buzzer was "off", and 5 ohms in its place carries 2.4 mA. Straight
+    across a pin it was "lit", and nobody says it conducts at all. Nor is it off
+    for carrying nothing at 1000 ohms, where that rests on another such part.
+
+    It stays off where no value could give it a current: a leg in mid-air, a far
+    end that leads nowhere, both legs on one pad, 0 V, an LED that blocks. The
+    first three hold beside another buzzer that does carry one."""
+    got = run(tmp_path, """
+        const buzzer = {label: "12 mm buzzer",
+                        terminals: ["negative", "positive"], model: null};
+        const blank = {...buzzer, model: {kind: "buzzer"}};
+        const ohms = (value) => ({label: "R", terminals: buzzer.terminals,
+                                  model: {kind: "resistor", ohms: value}});
+        // Each row is a part and the pads its positive and negative are on.
+        const say = (...rows) => analyse({supply: UNO, pads: PADS,
+          parts: rows.map(([part]) => part),
+          wires: rows.flatMap(([part, ...ends], index) => ends.map((pad, end) =>
+            ({pad, part: index, terminal: (part === LED
+              ? ["anode", "cathode"] : ["positive", "negative"])[end]}))),
+        }).parts[0];
+
+        const divider = (part) => say([part, "j", "GND"],
+          [ohms(2000), "5V", "j"], [ohms(231), "j", "GND"]);
+        const pin = (part) => say([part, "13", "GND"]);
+        const rails = (part) => say([part, "5V", "GND"]);
+        // Balanced while both buzzers are 1000 ohms.
+        const bridge = (part, other) => say([part, "j", "k"], [other, "5V", "j"],
+          [ohms(1000), "j", "GND"], [ohms(1000), "5V", "k"], [ohms(1000), "k", "GND"]);
+        // Behind an LED that is off while the other buzzer is 1000 ohms.
+        const behind = (part, other, ...ends) => say([part, ...ends],
+          [LED, "k", "j"], [other, "5V", "k"], [ohms(231), "k", "GND"]);
+
+        const beside = [buzzer, "13", "GND"];
+        console.log(JSON.stringify({
+          untold: [buzzer, blank].flatMap((part) => [divider(part), pin(part),
+            rails(part), bridge(part, buzzer),
+            behind(part, buzzer, "j", "GND"), behind(part, buzzer, "GND", "j")]),
+          low: [divider(ohms(5)), pin(ohms(5)), rails(ohms(5)),
+                bridge(ohms(5), ohms(5)), behind(ohms(5), ohms(5), "j", "GND")],
+          high: [divider, pin, rails].map((bench) => bench(ohms(1e12))),
+          midAir: [say([buzzer, "13"]), say([buzzer, "13"], beside)],
+          never: [say([buzzer, "13", "j"]), say([buzzer, "13", "j"], beside),
+                  say([buzzer, "13", "13"]), say([buzzer, "13", "13"], beside),
+                  say([buzzer, "12", "GND"]),
+                  say([buzzer, "5V", "j"], [LED, "GND", "j"])],
+        }));
+    """)
+    for part in got["untold"]:
+        assert part["drive"] == "unanswerable", part
+        assert part["amps"] is None and part["warning"] is None, part
+        assert "no published electrical model" in part["reason"], part
+    # The real values that make either answer false.
+    assert [part["drive"] for part in got["low"]] == ["lit"] * 5, got["low"]
+    assert [part["drive"] for part in got["high"]] == ["off"] * 3, got["high"]
+
+    for part in got["midAir"]:
+        assert part["drive"] == "off" and "mid-air" in part["reason"], part
+    for part in got["never"]:
+        assert part["drive"] == "off", part
+        assert "whatever this part conducts" in part["reason"], part
+
+
 # --- the first three-terminal part (OH-126) ----------------------------------
 
 
diff --git a/tools/import_3d_model.py b/tools/import_3d_model.py
index a5c33abe..437f2cd8 100644
--- a/tools/import_3d_model.py
+++ b/tools/import_3d_model.py
@@ -2121,8 +2121,8 @@ class Electrical:
 
     #: What kind of element this is in the netlist. `diode` is the only one so
     #: far, and a part with no `Electrical` at all is honestly modelled as a
-    #: conductor of unknown value -- see `analyse`, which then reports no
-    #: current that its real value could make wrong.
+    #: part of unknown value, which may not conduct at all -- see `analyse`,
+    #: which then reports no current that its real value could make wrong.
     kind: str
     #: name -> (value in SI units, where the value came from).
     cited: dict[str, tuple[float, str]]
@@ -2331,10 +2331,10 @@ class Part:
     terminals: tuple[str, ...]
     #: What it does in a circuit, or `None` for a part nobody has published one
     #: for. **`None` is a real answer and not a gap**: `circuit.js` treats such
-    #: a part as a conductor of unknown value, which still needs a complete
-    #: circuit to do anything and leaves no current claim that its real value
-    #: could change. Inventing a resistance to fill this in would decide those
-    #: currents by it.
+    #: a part as one of unknown value, which still needs a complete circuit to
+    #: do anything, may not conduct even then, and leaves no current claim that
+    #: its real value could change. Inventing a resistance to fill this in would
+    #: decide those currents by it.
     electrical: Electrical | None = None
     #: KiCad's footprint for it, as `Library.pretty/name.kicad_mod`, for a part
     #: whose leads `lead_tips` cannot find: a surface-mount one, whose leads
@@ -2532,8 +2532,8 @@ PARTS: tuple[Part, ...] = (
     #: tens of ohms or a piezo element that is very nearly an open circuit at
     #: DC, and those two draw currents three orders of magnitude apart. KiCad's
     #: mesh does not say which it drew, and the two are not distinguishable
-    #: from the outside of a plastic can. So it is a conductor of unknown
-    #: value: it still needs a complete circuit before it shows anything, and
+    #: from the outside of a plastic can. So it is a part of unknown
+    #: value: it still needs a complete circuit before it can do anything, and
     #: `circuit.js` reports no current that its real value could make wrong,
     #: rather than letting a number invented here decide an LED's.
     Part(library="Buzzer_Beeper", name="Buzzer_12x9.5RM7.6", label="12 mm buzzer",
@@ -2898,7 +2898,7 @@ def convert_part(part: Part, deflection: float, check: bool) -> int:
         f"({tips[i][0]:.3f}, {tips[i][1]:.3f}, {tips[i][2]:.3f})"
         for i in range(len(part.terminals))))
     if part.electrical is None:
-        print("  circuit  none published -- a conductor of unknown value")
+        print("  circuit  none published -- not known to conduct at all")
     else:
         values = ", ".join(f"{name} {value:g}"
                            for name, (value, _why) in part.electrical.cited.items())
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index fc27dd75..f4bb4b0b 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -170,8 +170,8 @@ export const MAX_PASSES = 40;
 
 //: Ohms stood in for a part whose electrical behaviour nobody published — see
 //: `analyse`, which reports no current that it could make wrong (OH-516).
-//: It exists to make such a part a conductor rather than a break, so that a
-//: circuit through it still closes.
+//: Nobody states whether such a part conducts either. It is here to close the
+//: circuit through one, so that `analyse` can tell which answers rest on it.
 export const ASSUMED_OHMS = 1000;
 
 // --- the linear solver ------------------------------------------------------
@@ -690,10 +690,11 @@ export function analyse(bench) {
   //: part with no model only where it carries current. One that carries none
   //: has no voltage across it, so the same solution holds whatever its value.
   //: The floor is above what an off diode leaks through `OFF_OHMS`, nanoamps.
-  const noMinimum = (node, { amps } = solved) =>
+  const carries = ({ id }, { amps } = solved) => Math.abs(amps[id]) > 1e-7;
+  const noMinimum = (node, by = solved) =>
     blindPads.some((at) => grouped.moves(at, node))
-    || standIns.some(({ id, a, b }) => Math.abs(amps[id]) > 1e-7
-      && (grouped.moves(a, node) || grouped.moves(b, node)));
+    || standIns.some((part) => carries(part, by)
+      && (grouped.moves(part.a, node) || grouped.moves(part.b, node)));
   //: **What is left from node `a` to node `b` when other pins are stronger**
   //: (OH-500). `amps` was solved with every pin at its datasheet's worst, and
   //: a stronger pin leaves less of it where it raises `b` or lowers `a` by a
@@ -852,11 +853,21 @@ export function analyse(bench) {
     }
     // A part with no model at all, and a model that states neither a forward
     // drop nor a resistance, are the same thing to a reader: nothing here can
-    // say what it does.
+    // say what it does. **Nor whether it is on** (OH-517): it may not conduct
+    // at all, so it is never "lit", and it is "off" only where no value could
+    // give it a current. One that carries none has no voltage across it, so
+    // only another such part, on a circuit both are in, could change that.
     if (!model || !(model.kind === "diode" || model.ohms)) {
-      entry.drive = amps > LIT_AMPS ? "lit" : "off";
-      entry.reason = "no published electrical model for this part, so it is a " +
-                     "conductor of unknown value and no current is claimed";
+      const own = elements.find((element) => element.id === `part:${index}`);
+      if (carries(own) || (own.a !== own.b && inLoop(own, elements)
+          && [own.a, own.b].some((node) => noMinimum(node)))) {
+        entry.reason = "no published electrical model for this part, so nothing " +
+                       "says how well it conducts, if at all";
+      } else {
+        entry.drive = "off";
+        entry.reason = "no current, whatever this part conducts: nothing here " +
+                       "drives one through it";
+      }
       continue;
     }
     // **Nor is a part beside one of those told what it does** (OH-486). Lit,
```

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-474 to be done, OH-482 to be done, OH-483 to be done, OH-486 to be done, OH-488 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
