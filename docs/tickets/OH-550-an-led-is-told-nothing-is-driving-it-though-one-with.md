---
id: OH-550
title: An LED is told nothing is driving it, though one with a lower drop would light
status: blocked
priority: P2
owner: worker/oh-550
created: '2026-12-25'
---

Found in OH-527, and not in its code: it is so on master, and with every waiting patch up to OH-527 in. It is not OH-486, which is about a part with no published model.

`analyse` in webui/static/circuit.js solves each LED at the top of its band, 2.2 V, and calls it "off" where that solve gives it no current. OH-515 gives circuit.js the bottom of the band, 1.8 V and 10 ohm, but uses it only for the least current of a part that is lit. OH-527 asks what a stronger pin does to a part that is off, and not what a lower drop does.

Measured under node on the Uno supply the tests use: 330 ohm from 5V to a node, 240 ohm from the node to GND, and an LED from the node to GND. Without the LED the node is at 2.1 V. The LED is "off", "no current: nothing is driving it". Solved with a 1.8 V, 10 ohm LED in the same place, it is "lit" with 2.0 mA. No pin is on this bench, so OH-527 changes nothing here. The parts the page offers can make such a bench: seven 231 ohm resistors in a row from 5V to GND, with the LED across the last three, do the same.

What to change: say an LED is off only where the bottom of its band gives it no current too. Elsewhere say that one with a lower drop could light. The other LEDs on the bench have a band as well, and one of those can take the current away. `mayCarry`, which OH-527 adds, already solves again with other pins, so the drop can be one more thing it varies.

Done when a test in tests/webui/test_circuit.py gives the bench above and fails on the code before, one gives an LED across a node that never reaches 1.8 V and stays off, and random benches solved at both ends of the band give no false "off". Take it after OH-515 and OH-527. The files are webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims, so touches is empty and this waits for it.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/circuit.js is OH-161's and tests/webui/test_circuit.py is OH-536's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files.

## Milestones

- [x] A test in tests/webui/test_circuit.py gives the bench above and the one of seven 231 ohm resistors: the LED is not told "off", and its reason says one with a lower drop could light. It fails on the code before
- [x] A test gives an LED across a node that never reaches 1.8 V, one wired backwards and one with both legs on one node: each stays "off"
- [x] A test gives a bench where another LED's drop decides whether this one gets a current, and the answer holds at every mix of the two ends of the bands
- [x] On random benches solved at the ends of every LED's band and at points between, no LED is told it is off, or that no current flows, where one of those solves gives it one
- [x] All of tests/webui passes with the change, or fails only where its base does, over the patches it stands on and over the others waiting for the same files
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while its files are claimed, the patch in this ticket applies to origin/master after the patches it stands on and its tests pass from it

## Where it stands, 2026-12-25

**The fix is written, tested and reviewed, and is not on master.** It is the patch below, and it goes on after OH-527's patch. OH-161 claims webui/static/circuit.js and OH-536 claims tests/webui/test_circuit.py, so this ticket is `blocked` and claims nothing.

### What it does

- **The ticket's bench,** and the one of seven 231 ohm resistors: the LED is no longer "off". It is told "no current with every LED at its highest drop, but a lower drop may light it".
- **Another LED's drop:** an LED is told the same where only another LED at a lower drop would light it. An LED across another one that is lit already is one such bench.
- **A pin and a drop together:** where neither is enough alone, it is told "no current with every pin at its datasheet's worst case and every LED at its highest drop, but a stronger pin and a lower drop together may light it".
- **How:** `mayCarry`, which OH-527 adds, now varies the drops as well as the pins. It tries the pins alone, then the drops alone, then both, and says which of the three was enough. The part's own LED is at the bottom of its band, and so is each other LED where a lower drop there helps.
- **Where another LED's lower drop both helps and harms,** nothing is claimed. A drop inside its band can light a part that neither end of the band lights: the test has such a bench, lit at 1.95 V and at neither 1.8 nor 2.2 V.
- **"Off" stays** for an LED across a node that never reaches 1.8 V, one wired backwards, one with both legs on one node, and the dark LEDs of a matrix up to 8 by 8.

### What was run

- **tests/webui/test_circuit.py:** 121 pass, 152 over OH-471, 155 over OH-471 and OH-520, and 123 over OH-529. The new test fails on OH-527's code.
- **Random benches,** each solved at both ends of every LED's band, at drops between them and at other pin strengths: 68,889 LEDs and other parts told "off", and none of them false. Over the other patches 70,475 more, and none false. OH-527's code gives 179 false in 32,246.
- **Mutations:** all 15 changes made to the new lines fail a test.
- **Every suite:** all of tests/webui gives 1,108 passed, 298 skipped and 4 expected failures. One comment changed after that, and tests/webui/test_circuit.py was run again. Over OH-471 the same suites give 1,102 passed and 3 failed, and over OH-471 and OH-520 1,105 and 3. The same 3 fail there without this change: 2 in test_bench_board_change.py and 1 in test_bench_drive.py. Over OH-529 1,110 pass and none fails. tests/rules gave 1,050 passed, 394 skipped and 2 expected failures.
- **On master:** merged with master at 708db006 there is no conflict, and tests/webui/test_circuit.py passes there.
- **Checkers:** the licence, delta, banned-symbol and board-claim checks pass. The layering, board-contract and part-schema ones are skipped, because there is no PICSimLab source here. `checkall.py` was not run as one command.
- **Review:** a separate agent rejected the first version for two faults. It called an LED "off" that only a drop inside another LED's band lights, and it could throw where a solve fails. Both are fixed. It then approved the change, after 278,086 parts told "off" on benches of its own with none wrong because of an LED's drop. The one comment it asked for is changed.
- **Cost:** `analyse` takes about as long as before on LED matrices, 3 to 8 ms at 4 by 5 and 9 to 16 ms at 8 by 8, on a busy machine. It is slower on dense benches: the reviewer measured the slowest twentieth at 1.0 ms before and 5.0 after with 8 resistors and 8 LEDs, and a ladder of 60 LEDs at 26 ms before and 946 after.

### Answers it no longer gives

- An LED that another LED's lower drop both helps and harms is told that a lower drop may light it, whether or not one can. The reviewer's count is 3,088 of 263,169 parts that were "off" on random benches of 231 ohm resistors.
- On the random benches above, 27 of the 201 parts told of a lower drop with no pin on the bench got no current at any drop tried.

### Over the other waiting patches

- **OH-518** goes on top with no conflict: 122 pass.
- **OH-543** conflicts with this in circuit.js, at `noMinimum`, `carries` and `leastAmps`. That is where it conflicts with OH-527, whose ticket says how to resolve it. It goes before OH-527, so before this.
- **OH-529** goes on in either order; its branch is in the table. There each resistance has a band too, and OH-568 is about that.

### Left as they are

- **OH-568:** a resistor or a trimmer is solved at the top of its tolerance, and one at another value can light an LED that is told "off".
- **OH-569:** a pin that both helps and harms is tried at its weakest and its strongest, and one between them can light an LED that is told "off". That is OH-527's code. The reviewer's own random benches met it once in 70,075 parts told "off", on a resistor, and OH-527's code gives the same answer there. The comment at the top of circuit.js, that a part is "off" where no strength its pins may have gives it a current, is not quite true until then.
- Without OH-471, an LED that carries under 0.5 mA with every part at its worst can be told "no current: nothing is driving it". 10 kohm from 5V to it does this, at 0.28 mA. It was so before, and OH-471 replaces that sentence.

### Filed from this

OH-568 and OH-569. Both wait for this one and for its files.

### To land it

1. Land OH-527 and what it waits for, by the steps in their tickets.
2. Check that OH-161 no longer claims webui/static/circuit.js and OH-536 no longer claims tests/webui/test_circuit.py, then `python tools/tickets.py set OH-550 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
3. Cherry-pick the last commit of the local branch that fits what has landed:

   | Landed before it | Local branch | Commit |
   |---|---|---|
   | OH-527, without OH-471 | `oh-550-owner` | 1ba77b97 |
   | and OH-471 | `oh-550-over-527-over-471` | d1bcddf0 |
   | and OH-471 and OH-520 | `oh-550-over-527-over-520-over-471` | 4f0877f9 |
   | and OH-529, without OH-471 | `oh-550-over-529-over-527-at-9c221b5d` | 57cf2a44 |

   Without OH-471 and OH-529, `git apply --3way` of the patch below does as well.
4. Build the cores (`python tools/build_core.py`), then run the suites and `python tools/checkall.py`.

**Note 2026-12-25:** Waits for OH-527 and what it waits for to land, for OH-161 to give back webui/static/circuit.js, and for OH-536 to give back tests/webui/test_circuit.py. The local branches are `oh-550-owner` at 1ba77b97, `oh-550-over-527-over-471` at d1bcddf0, `oh-550-over-527-over-520-over-471` at 4f0877f9 and `oh-550-over-529-over-527-at-9c221b5d` at 57cf2a44. No other file is needed. There is no simplify step, screenshot tool or ticket sync in this repository, so none was run.

## The patch

It applies to 27b6143f, the head of `oh-527-owner`.

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 9fc8fc60..5bbcc401 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -1510,6 +1510,7 @@ def test_a_resistor_on_the_weakest_pin_is_still_well_clear_of_the_threshold(tmp_
           return analyse({supply: {...xiao, ...more}, pads, parts, wires}).parts[count];
         };
         console.log(JSON.stringify({one: chain(1), eight: chain(8), ten: chain(10),
+                                    thirteen: chain(13),
                                     real: chain(8, {sourceOhms: 200}),
                                     lit: LIT_AMPS, rated: xiao.ratedAmps}));
     """)
@@ -1527,12 +1528,15 @@ def test_a_resistor_on_the_weakest_pin_is_still_well_clear_of_the_threshold(tmp_
     assert got["one"]["amps"] < got["rated"]
     # And eight of them in series is where it finally goes dark, which is the
     # other half of the claim: the margin is large but it is not infinite. It is
-    # "off" only from ten: a pin of 200 ohms lights it through eight.
+    # "off" only from thirteen: a pin of 200 ohms lights it through eight, and a
+    # 1.8 V LED lights through ten (OH-550), 1.5 V over 2,650 ohm being 0.57 mA.
     assert got["eight"]["drive"] == "unanswerable", got["eight"]
     assert got["eight"]["reason"].startswith("too little current to light it")
     assert got["real"]["drive"] == "lit", got["real"]
-    assert got["ten"]["drive"] == "off", got["ten"]
-    assert got["eight"]["amps"] is None and got["ten"]["amps"] is None
+    assert got["ten"]["drive"] == "unanswerable", got["ten"]
+    assert got["ten"]["reason"].endswith("but a lower drop may light it")
+    assert got["thirteen"]["drive"] == "off", got["thirteen"]
+    assert all(got[one]["amps"] is None for one in ("eight", "ten", "thirteen"))
 
 
 # --- two parts cannot be joined to each other, and the page says so (OH-84) --
@@ -2722,6 +2726,119 @@ def test_each_strength_a_pin_may_have_is_tried_before_a_part_is_off(tmp_path):
         assert part["drive"] == "off", (name, part)
 
 
+def test_an_led_is_off_only_where_no_drop_in_its_band_lights_it(tmp_path):
+    """**2.1 V does not light an LED that drops 2.2, and lights one that drops
+    1.8** (OH-550). 330 ohm from 5V and 240 to GND leave a node at 2.1 V, and
+    the LED across it was "off", "nothing is driving it". So was one across the
+    last three of seven 231 ohm resistors in a row, all of them on the page.
+
+    Another LED's drop counts as well, either way. Two in a row across 3.9 V
+    light only where both drop less. And one fed by 10/11 of what the other holds
+    a node at lights only where it drops less and the other does not, though
+    that other also feeds it by a way of its own (`fed`). A pin and a drop may
+    each be too little alone (`both`). And one is lit by another's 1.95 V though
+    neither end of any band lights it (`between`): that other raises first one
+    leg of it and then the other.
+
+    It is still "off" where no drop in the bands gives a current: a node that
+    never reaches 1.8 V, an LED backwards, both legs on one node, one in
+    a row of two across 3.3 V, whose two drops are at least 3.6, and one across
+    under four fifths of what seven others hold a node at. Those take its current
+    at any drop, so they are one try and not 128."""
+    got = run(tmp_path, """
+        const ohms = (value) =>
+          ({...RESISTOR, model: {kind: "resistor", ohms: value, ohmsLow: value}});
+        const none = {label: "X", terminals: ["lead A", "lead B"], model: null};
+        const pads = [{name: "12", state: "high"}, ...["5V", "3V3", "GND"].map(
+          (name) => ({name, state: "unknown"}))];
+        // `real` is what the first LEDs are, where not at their highest drop.
+        const drops = (forwardVolts, seriesOhms) =>
+          ({...LED, model: {...LED.model, forwardVolts, seriesOhms}});
+        const low = drops(1.8, 10);
+        const say = (rows, real = [], supply = UNO) => analyse({supply, pads,
+          parts: rows.map(([part], index) => (part === LED && real[index] || part)),
+          wires: rows.flatMap(([part, ...ends], index) => ends.map((pad, end) => ({
+            pad, part: index, terminal: part === LED ? ["anode", "cathode"][end]
+                                                     : part.terminals[end]}))),
+        }).parts[0];
+        const divider = (top, bottom) => [[ohms(top), "5V", "j"], [ohms(bottom), "j", "GND"]];
+        const node = (top, bottom, real) =>
+          say([[LED, "j", "GND"], ...divider(top, bottom)], real);
+        const row = ["5V", "a", "b", "c", "d", "e", "f", "GND"];
+        const seven = (real) => say([[LED, "d", "GND"], ...row.slice(1).map((pad, at) =>
+          [ohms(231), row[at], pad])], real);
+        const two = (real) => say([[LED, "j", "k"], [LED, "k", "GND"],
+          ...divider(110, 390)], real);
+        const shared = (real) => say([[LED, "k", "GND"], [LED, "j", "GND"],
+          [ohms(100), "j", "k"], [ohms(1000), "k", "GND"], [ohms(470), "5V", "j"]], real);
+        const fed = (real) => say([[LED, "k", "GND"], [LED, "j", "m"],
+          [ohms(100), "j", "k"], [ohms(1000), "k", "GND"], [ohms(470), "5V", "j"],
+          [ohms(5), "m", "GND"], [ohms(10000), "m", "k"]], real);
+        const between = (real) => say([[LED, "p", "q"], [LED, "s", "GND"], [LED, "s", "q"],
+          [ohms(536), "5V", "p"], [ohms(869), "3V3", "p"], [ohms(193), "p", "GND"],
+          [ohms(131), "s", "p"], [ohms(92.4), "q", "GND"], [ohms(840), "s", "GND"],
+          [ohms(129), "5V", "s"], [ohms(615), "3V3", "s"]], real);
+        // Every mix of two LEDs' lowest and highest drops.
+        const mixes = [[LED, LED], [LED, low], [low, LED], [low, low]];
+        // 2 V at the node from a perfect pin, and under 1.8 from the stated one.
+        const both = (top, supply, real) => say([[LED, "j", "GND"],
+          [ohms(top), "12", "j"], [ohms(40), "j", "GND"]], real, supply);
+
+        console.log(JSON.stringify({
+          told: {node: node(330, 240), seven: seven(), two: two(), shared: shared(),
+                 fed: fed(), between: between()},
+          real: {node: node(330, 240, [low]), seven: seven([low]), two: two([low, low]),
+                 shared: shared([low]), fed: fed([low]),
+                 between: between([low, drops(1.95, 20)]),
+                 both: both(60, {...UNO, sourceOhms: 1}, [low])},
+          mixes: [two, shared, fed].map((bench) => mixes.map((real) => bench(real).drive)),
+          ends: mixes.flatMap((others) => [LED, low].map((own) =>
+            between([own, ...others]).drive)),
+          dark: [both(60, UNO, [low]), both(60, {...UNO, sourceOhms: 1})],
+          both: [both(60, UNO), both(26, C3)],
+          // 1.85 V: a current through one that drops 1.8, and not 0.5 mA of it.
+          slight: node(6300, 3700),
+          blind: say([[none, "k", "GND"], [LED, "j", "k"], ...divider(330, 240)]),
+          off: {
+            under: node(330, 180),
+            backwards: say([[LED, "GND", "j"], ...divider(330, 240)]),
+            onePad: say([[LED, "j", "j"], ...divider(330, 240)]),
+            two: say([[LED, "3V3", "j"], [LED, "j", "GND"]]),
+            seven: say([[LED, "j", "k"], [ohms(3800), "j", "k"], [ohms(1000), "k", "GND"],
+              [ohms(470), "5V", "j"], ...Array(7).fill([LED, "j", "GND"])]),
+          },
+        }));
+    """)
+    assert [part["reason"] for part in got["both"]] == [
+        "no current with every pin at its datasheet's worst case and every LED at "
+        "its highest drop, but a stronger pin and a lower drop together may light it",
+        "no current at the ESP32-C3's typical drive and every LED's highest drop, "
+        "but another drive and a lower drop together may light it"], got["both"]
+    assert got["real"]["both"]["drive"] == "lit", got["real"]["both"]
+    for name, part in got["told"].items():
+        assert part["drive"] == "unanswerable", (name, part)
+        assert part["amps"] is None and part["warning"] is None, (name, part)
+        assert part["reason"] == (
+            "no current with every LED at its highest drop, but a lower drop "
+            "may light it"), (name, part)
+        assert got["real"][name]["drive"] == "lit", (name, got["real"][name])
+    assert got["real"]["node"]["amps"] == pytest.approx(
+        (5 * 240 / 570 - 1.8) / (330 * 240 / 570 + 10), rel=1e-3)
+    assert all(part["drive"] != "lit" for part in got["dark"]), got["dark"]
+    # Two in a row need both low, and the others one low and the other not.
+    assert [[drive == "lit" for drive in bench] for bench in got["mixes"]] == [
+        [False, False, False, True], [False, False, True, False],
+        [False, False, True, False]], got["mixes"]
+    assert "lit" not in got["ends"], got["ends"]
+    for name in ("slight", "blind"):
+        assert got[name]["drive"] == "unanswerable", (name, got[name])
+        assert got[name]["reason"] == (
+            "no current with every LED at its highest drop, but a lower drop "
+            "may drive one through it"), (name, got[name])
+    for name, part in got["off"].items():
+        assert part["drive"] == "off" and part["amps"] is None, (name, part)
+
+
 def test_a_dark_led_of_a_matrix_is_still_off(tmp_path):
     """**Every pin of a multiplexed display reaches both ends of a dark LED**
     (OH-527), so nine of them are more than `MAX_TRIES` tries. None is needed:
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index aa7379dc..810885dc 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -67,6 +67,11 @@
 // a current through it. So a part is "off" where no strength its pins may have
 // gives it one, and elsewhere it is told what a stronger pin may do.
 //
+// **Nor is no current at the top of an LED's bands** (OH-550). 2.1 V does not
+// light one that drops 2.2, and lights one that drops 1.8. So "off" is also
+// what no drop in its bands changes, nor any in the bands of the other LEDs,
+// and elsewhere a part is told what a lower drop may do.
+//
 // ## Except through a pin whose drive is only typical (OH-161)
 //
 // An ESP32's datasheet guarantees no output corner -- its VOH and VOL are
@@ -247,7 +252,9 @@ function gauss(A, z) {
  *   `{kind: "current",  id, a, b, amps}`   -- forced, from a to b
  *   `{kind: "source",   id, a, b, volts}`  -- ideal: V(a) - V(b) = volts
  *   `{kind: "diode",    id, a, b, volts, ohms}`  -- a is the anode; `analyse`
- *      adds `leastVolts` and `leastOhms`, which nothing here reads
+ *      adds `leastVolts` and `leastOhms`, which nothing here reads. One with
+ *      `only`, one of its two nodes, is felt by that node and not by the
+ *      other, which no real part is: `analyse` bounds a node with it (OH-550)
  *
  * Returns `{ok, volts, amps, passes, net, on}`; `volts` is indexed by node,
  * `amps` is a plain object keyed by element id, `net` is what was solved, and
@@ -279,16 +286,18 @@ export function solve(net) {
 
     for (let node = 1; node < net.nodes; node++) A[k(node)][k(node)] += GMIN;
 
-    const conductance = (a, b, g) => {
-      if (a > 0) A[k(a)][k(a)] += g;
-      if (b > 0) A[k(b)][k(b)] += g;
-      if (a > 0 && b > 0) { A[k(a)][k(b)] -= g; A[k(b)][k(a)] -= g; }
+    const conductance = (a, b, g, only) => {
+      for (const [at, far] of [[a, b], [b, a]]) {
+        if (at === 0 || (only !== undefined && at !== only)) continue;
+        A[k(at)][k(at)] += g;
+        if (far > 0) A[k(at)][k(far)] -= g;
+      }
     };
-    const inject = (a, b, amps) => {
+    const inject = (a, b, amps, only) => {
       // Amps forced from `a` to `b` inside the element: leaving `a`, so it is
       // a negative injection there and a positive one at `b`.
-      if (a > 0) z[k(a)] -= amps;
-      if (b > 0) z[k(b)] += amps;
+      if (a > 0 && (only ?? a) === a) z[k(a)] -= amps;
+      if (b > 0 && (only ?? b) === b) z[k(b)] += amps;
     };
 
     let at = net.nodes - 1;
@@ -303,8 +312,10 @@ export function solve(net) {
         // passes `i = (Va - Vb - Vf)/R`, which is a conductance `1/R` between
         // the two nodes plus a fixed `Vf/R` pushed from b to a.
         const g = 1 / (conducting.get(element.id) ? element.ohms : OFF_OHMS);
-        conductance(element.a, element.b, g);
-        if (conducting.get(element.id)) inject(element.a, element.b, -element.volts * g);
+        conductance(element.a, element.b, g, element.only);
+        if (conducting.get(element.id)) {
+          inject(element.a, element.b, -element.volts * g, element.only);
+        }
       } else if (element.kind === "source") {
         const column = at++;
         if (element.a > 0) { A[k(element.a)][column] += 1; A[column][k(element.a)] += 1; }
@@ -484,6 +495,15 @@ function atLeast(amps, limits) {
   return `at least ${down(digits).toFixed(digits)} mA`;
 }
 
+/** The first thing `ask` answers of `list` that is not null, or null. */
+function firstOf(list, ask) {
+  for (const one of list) {
+    const answer = ask(one);
+    if (answer !== null) return answer;
+  }
+  return null;
+}
+
 /** Whether a current is past a limit by more than the solve can leak (OH-521).
  *  A limit nobody states is never passed. */
 function isPast(amps, limit) {
@@ -773,18 +793,24 @@ export function analyse(bench) {
     blindPads.some((at) => grouped.moves(at, node))
     || standIns.some((part) => carries(part, by)
       && (grouped.moves(part.a, node) || grouped.moves(part.b, node)));
-  //: The bench solved again with some pins that many times stronger, and some
-  //: diodes at the bottom of their bands.
-  const solveWith = (taken) => solve({ nodes: count, elements: elements.map((element) => {
+  const diodes = elements.filter(({ kind, a, b }) => kind === "diode" && a !== b);
+  //: A diode at the bottom of its bands, or at nothing where its model states
+  //: no bottom.
+  const lowest = (diode) => ({ ...diode, volts: diode.leastVolts ?? 0,
+                               ohms: diode.leastOhms ?? diode.ohms / 1e6 });
+  //: The bench with some pins that many times stronger, and some diodes at the
+  //: bottom of their bands.
+  const elementsWith = (taken) => elements.map((element) => {
     const times = taken.get(element.id);
     if (times === undefined) return element;
-    if (element.kind === "diode") {
-      return { ...element, volts: element.leastVolts ?? 0,
-               ohms: element.leastOhms ?? element.ohms / times };
-    }
+    if (element.kind === "diode") return lowest(element);
     return element.kind === "current" ? { ...element, amps: element.amps * times }
                                       : { ...element, ohms: element.ohms / times };
-  }) });
+  });
+  const solveWith = (taken) => solve({ nodes: count, elements: elementsWith(taken) });
+  //: Whether less drop in a diode raises node `a` against node `b`.
+  const lifts = ({ id, a: anode, b: cathode }, a, b) => anode !== a && cathode !== b
+    && (grouped.around(cathode, a, b, id) || grouped.around(anode, b, a, id));
   //: **What is left from node `a` to node `b` when other pins are stronger**
   //: (OH-500) **and other diodes drop less** (OH-515). `amps` was solved with
   //: every pin at its datasheet's worst and every diode at the top of its
@@ -824,14 +850,10 @@ export function analyse(bench) {
       const times = less ? 1e6 : 1e-6;
       taken.set(`pin:${name}`, times).set(`drive:${name}`, times);
     }
-    for (const { kind, id, a: anode, b: cathode } of elements) {
-      if (kind !== "diode" || id === own || anode === cathode) continue;
-      const less = anode !== b && cathode !== a
-        && (grouped.around(anode, a, b, id) || grouped.around(cathode, b, a, id));
-      const more = anode !== a && cathode !== b
-        && (grouped.around(anode, b, a, id) || grouped.around(cathode, a, b, id));
-      if (less && more) return null;
-      if (less) taken.set(id, 1e6);
+    for (const diode of diodes) {
+      if (diode.id === own || !lifts(diode, b, a)) continue;
+      if (lifts(diode, a, b)) return null;
+      taken.set(diode.id, 1e6);
     }
     if (!taken.size) return amps;
     const again = solveWith(taken);
@@ -845,47 +867,73 @@ export function analyse(bench) {
     .map(({ name, state }) => ({ at: nodeOf(`pad:${name}`), high: state === "high",
       ids: [`pin:${name}`, `drive:${name}`], strong: 1e6,
       weak: supply.typical === true ? 1e-6 : 1 }));
-  //: The solves `mayCarry` starts from, kept because every part asks for the same.
-  const ends = new Map();
-  //: **Whether some allowed drive puts a current, of more than `floor`,
-  //: through an element** (OH-527). `solved` has every pin at its datasheet's
-  //: worst, and two pins that hold a part's ends level there need not be
-  //: equally strong. With no floor, any current counts that `carries` counts.
+  //: **How far any allowed bench can raise a node, or lower it** (OH-527,
+  //: OH-550), by one solve each way that every part shares. Every high pin is at
+  //: its strongest and every low one at its weakest, or the other way round.
   //:
-  //: `furthest` settles most of them, by two solves that every part shares. No
-  //: drive raises a node further than every high pin at its strongest with every
-  //: low one at its weakest, nor lowers it further than the other way round. So
-  //: where the end the current enters by cannot get far enough above the other,
-  //: there is none. Nothing is known of a node that a part with no model that
-  //: carries current moves, or a high pin near a rail above the supply, which
+  //: A diode that drops less raises its cathode and lowers its anode, so no one
+  //: drop is the furthest for every node. So here its two ends feel two diodes:
+  //: to raise the nodes, the cathode is fed by one at the bottom of its bands
+  //: and the anode is drained by one at the top. Each node is then given at
+  //: least what any allowed drops give it at the same voltages around it, and a
+  //: node that is given more never lowers another. So no node of a real bench is
+  //: past these, though no one bench need reach them, but for one that is fed by
+  //: nothing but what the diodes that are off leak.
+  //:
+  //: Nothing is known of a node that a part with no model that carries current
+  //: moves, nor of any where a high pin is near a rail above the supply, which
   //: sinks where its node is above its own.
+  const bounded = !drives.some(({ at, high }) => high && above(at));
+  const ends = new Map();
+  const furthest = (up, node) => {
+    if (!bounded) return up ? Infinity : -Infinity;
+    if (!ends.has(up)) {
+      const driven = elementsWith(new Map(drives.flatMap(({ high, ids, strong, weak }) =>
+        ids.map((one) => [one, high === up ? strong : weak]))));
+      ends.set(up, solve({ nodes: count, elements: driven.flatMap((element) => {
+        if (element.kind !== "diode") return [element];
+        const { id, a, b } = element;
+        return [{ ...lowest(element), id: `${id}:least`, only: up ? b : a },
+                { ...element, id: `${id}:most`, only: up ? a : b }];
+      }) }));
+    }
+    const again = ends.get(up);
+    return again.ok && !noMinimum(node, again) ? again.volts[node]
+      : up ? Infinity : -Infinity;
+  };
+  //: **What puts a current of more than `floor` through an element that has
+  //: none**: other "pins" (OH-527), other "drops" (OH-550), or "both" together
+  //: where neither does alone. Null where nothing allowed does. `solved` has
+  //: every pin at its datasheet's worst and every diode at the top of its bands.
+  //: With no floor, any current counts that `carries` counts.
+  //:
+  //: `furthest` settles most of them: there is none where the end the current
+  //: enters by cannot get far enough above the other.
   //:
   //: Else each pin is solved again where it helps the current most: at its
   //: strongest where it raises the end the current enters by, or lowers the
   //: other, and at its weakest where it does the opposite. One that does both
   //: by ways of their own is tried each way, and so is a high pin near a rail
-  //: above the supply. True as well where that is more tries than are worth
-  //: making, or where a part with no model carries current in one of them.
+  //: above the supply. A diode is at the bottom of its bands where that helps,
+  //: and the element itself is at the bottom of its own.
+  //:
+  //: A current is said to be possible as well where a diode both helps and
+  //: harms, as a drop inside its bands may give one that neither end of them
+  //: does; where that is more tries than are worth making; and where a part with
+  //: no model carries current in one of them.
   const mayCarry = (element, floor = 0) => {
-    const { id, a, b, ohms } = element;
-    if (a === b || !inLoop(element, elements)) return false;
-    const furthest = (up, node) => {
-      if (!ends.has(up)) {
-        ends.set(up, solveWith(new Map(drives.flatMap(({ high, ids, strong, weak }) =>
-          ids.map((one) => [one, high === up ? strong : weak])))));
-      }
-      const again = ends.get(up);
-      return again.ok && !noMinimum(node, again) ? again.volts[node]
-        : up ? Infinity : -Infinity;
-    };
-    const bounded = !drives.some(({ at, high }) => high && above(at));
-    const drop = element.kind === "diode" ? element.volts : 0;
-    const ways = element.kind === "diode" ? [[a, b]] : [[a, b], [b, a]];
-    return ways.some(([from, to]) => {
-      if (bounded && furthest(true, from) - furthest(false, to) - drop
-          <= Math.max(floor * ohms, 1e-6)) return false;
+    const { id, a, b, kind } = element;
+    if (a === b || !inLoop(element, elements)) return null;
+    const { volts: drop = 0, ohms } = kind === "diode" ? lowest(element) : element;
+    const ways = (kind === "diode" ? [[a, b]] : [[a, b], [b, a]]).filter(([from, to]) =>
+      furthest(true, from) - furthest(false, to) - drop > Math.max(floor * ohms, 1e-6));
+    const found = (pins, drops) => ways.some(([from, to]) => {
       let tries = [[]];
-      for (const { at, high, ids, strong, weak } of drives) {
+      //: Tries each way, a way being the elements it takes and by how much.
+      const each = (options) => {
+        tries = tries.flatMap((taken) => options.map((more) => [...taken, ...more]));
+      };
+      for (const { at, high, ids, strong, weak } of pins) {
         const [near, far] = high ? [from, to] : [to, from];
         const helps = grouped.around(at, near, far);
         const harms = grouped.around(at, far, near);
@@ -893,17 +941,20 @@ export function analyse(bench) {
         const times = [];
         if (helps || either) times.push(strong);
         if (harms || either) times.push(weak);
-        if (!times.length) continue;
-        tries = tries.flatMap((taken) => times.map((by) =>
-          [...taken, ...ids.map((one) => [one, by])]));
+        if (times.length) each(times.map((by) => ids.map((one) => [one, by])));
         if (tries.length > MAX_TRIES) return true;
       }
+      const lower = drops.filter((diode) => diode === element || lifts(diode, from, to));
+      if (lower.some((diode) => diode !== element && lifts(diode, to, from))) return true;
+      each([lower.map((diode) => [diode.id, 1])]);
       return tries.some((taken) => {
         const again = solveWith(new Map(taken));
         return !again.ok || noMinimum(a, again) || noMinimum(b, again)
           || (floor ? Math.abs(again.amps[id]) > floor : carries(element, again));
       });
     });
+    return found(drives, []) ? "pins" : found([], diodes) ? "drops"
+      : found(drives, diodes) ? "both" : null;
   };
   //: Whether a part with no model may be what puts a voltage on a node
   //: (OH-486). One in series with an off diode carries nothing, so it is
@@ -947,11 +998,19 @@ export function analyse(bench) {
     if (least !== null) pinAmps.set(pad.name, least);
   }
 
-  //: What a part that only some allowed drive lights is told (OH-527).
-  const unless = supply.typical === true
-    ? `at the ${supply.chip}'s typical drive, but a pin stronger or weaker ` +
-      "than that may"
-    : "with every pin at its datasheet's worst case, but a stronger pin may";
+  //: What a part is told that only another pin (OH-527) or drop (OH-550)
+  //: gives a current, by what `mayCarry` found.
+  const unless = supply.typical === true ? {
+    pins: `at the ${supply.chip}'s typical drive, but a pin stronger or weaker ` +
+          "than that may",
+    both: `at the ${supply.chip}'s typical drive and every LED's highest drop, ` +
+          "but another drive and a lower drop together may",
+  } : {
+    pins: "with every pin at its datasheet's worst case, but a stronger pin may",
+    both: "with every pin at its datasheet's worst case and every LED at its " +
+          "highest drop, but a stronger pin and a lower drop together may",
+  };
+  unless.drops = "with every LED at its highest drop, but a lower drop may";
   //: How many wired parts have one leg in mid-air. See `JUNCTION_NOTE`.
   let midAir = 0;
   //: Driven pins a surviving part warning names, so the bench-level pin note
@@ -1041,12 +1100,12 @@ export function analyse(bench) {
             && [element.a, element.b].some((node) => noMinimum(node))))) {
         entry.reason = "no published electrical model for this part, so nothing " +
                        "says how well it conducts, if at all";
-      } else if (own.some((element) => mayCarry(element))) {
-        entry.reason = `no current ${unless} drive one through it`;
       } else {
-        entry.drive = "off";
-        entry.reason = "no current, whatever this part conducts: nothing here " +
-                       "drives one through it";
+        const by = firstOf(own, (element) => mayCarry(element));
+        if (!by) entry.drive = "off";
+        entry.reason = by ? `no current ${unless[by]} drive one through it`
+          : "no current, whatever this part conducts: nothing here drives one " +
+            "through it";
       }
       continue;
     }
@@ -1062,17 +1121,23 @@ export function analyse(bench) {
                      "model, whose real value could change what this one does";
       continue;
     }
-    // **Off is what no allowed drive changes** (OH-527), not what the worst
-    // one gives: it is the worst for a part's own pins, and not for a pin that
-    // holds its other end level with them.
+    // **Off is what no allowed drive changes** (OH-527), nor any drop an LED
+    // may have (OH-550), not what the worst ones give: those are the worst for
+    // a part's own pins and drop, and not for another pin or LED that holds its
+    // other end level with them.
     const flowing = amps > LEAKED_AMPS;
-    if (amps <= LIT_AMPS && elements.some((element) =>
-      (element.id === busiest.id || element.id.startsWith(`part:${index}:`))
-        && mayCarry(element, flowing ? LIT_AMPS : LEAKED_AMPS))) {
-      entry.reason = flowing
-        ? `too little current to light it ${unless} light it`
-        : `no current ${unless} drive one through it`;
-      continue;
+    if (amps <= LIT_AMPS) {
+      const own = elements.filter((element) =>
+        element.id === busiest.id || element.id.startsWith(`part:${index}:`));
+      const by = (floor) => firstOf(own, (element) => mayCarry(element, floor));
+      const lit = flowing || model.kind === "diode" ? by(LIT_AMPS) : null;
+      const why = lit ?? (flowing ? null : by(LEAKED_AMPS));
+      if (why) {
+        const lights = lit && (flowing || lit !== "pins");
+        entry.reason = `${flowing ? "too little current to light it" : "no current"} ` +
+          `${unless[why]} ${lights ? "light it" : "drive one through it"}`;
+        continue;
+      }
     }
     if (model.kind !== "diode" && amps <= LIT_AMPS) {
       // **Its own sentence rather than the diode's, and the branch earns its
```

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-515 to be done, OH-527 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
