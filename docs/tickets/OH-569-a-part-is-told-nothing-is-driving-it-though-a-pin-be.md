---
id: OH-569
title: A part is told nothing is driving it, though a pin between its weakest and
  its strongest could light it
status: blocked
priority: P2
owner: worker/oh-569
created: '2026-12-25'
---

Found in OH-550, and measured on its change. It is not in that change but in OH-527's, whose patch still waits to land: on master no other pin strength is tried at all.

`mayCarry` in OH-527's `webui/static/circuit.js` solves each pin at its strongest where that helps a part's current, at its weakest where that does, and one that both helps and harms at each of the two in turn. A pin that does both can light an LED at a strength between the two and at neither end: it raises the LED's anode first, and once it is past another LED's drop it raises the cathode faster.

Measured under node, one LED with its anode on p and its cathode on q, at 1.8 V and 10 ohm. A second LED at 2.2 V and 30 ohm runs from a pin that is high to q. Resistors: 47 ohm from the pin to p, 47 ohm from the pin to GND, 100 ohm from 5V to p, 150 ohm from p to GND, 1000 ohm from 5V to q, 330 ohm from q to GND. The first LED carries nothing with the pin at 40 ohm, 0.73 mA at 20 ohm, 1.37 mA at 14 ohm, 0.19 mA at 10 ohm and nothing at next to no resistance. The page says "off", "no current: nothing is driving it". A random search over that one layout found 29 such in 29,028 LEDs called off; the random benches of OH-527 and OH-550, which draw strengths in between as well, found none in more than 100,000.

What to change: OH-550 met the same thing with another LED's drop, and claims nothing there. Doing that for a pin, `if (helps && harms) return true;` in the pin loop, was tried: it takes the answer from 700 of 228,727 LEDs that were off on random benches, and it fails `test_each_strength_a_pin_may_have_is_tried_before_a_part_is_off`, whose `aside` part must stay off. The currents of such a bench are straight lines between the strengths at which another diode turns on or off, so trying those strengths too would keep that answer; that is inferred, not tried.

Done when a test in tests/webui/test_circuit.py gives the bench above and fails on the code before; `aside` is still off; and random benches of that layout give no false "off". Take it after OH-527 and OH-550. Files it needs: webui/static/circuit.js, which OH-161 claims, and tests/webui/test_circuit.py, which OH-536 claims. So touches is empty and this waits for them.

**Note 2026-12-25:** OH-550's reviewer met this on random benches too, once in 70,075 parts told "off" or no current: a resistor told "no current: both its leads are at the same voltage" gets 0.645 mA with the pin at 12.3 ohm. It has two other points for this one. `if (helps && harms) return true;` would also take the right answer from `test_a_dark_led_of_a_matrix_is_still_off`, where every pin reaches both ends of the dark LED. That one is read from the code, not run. And the comment at the top of circuit.js, that a part is "off" where no strength its pins may have gives it a current, is not quite true until this is done.

**Note 2026-12-25:** Skipped by batch worker/batch-oh-568, no code changed. It needs webui/static/circuit.js, which OH-161 (in progress) claims, and tests/webui/test_circuit.py, which OH-536 (in progress) claims, both read with tickets owner today. It also says to go after OH-527 and OH-550, and both are still blocked.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/circuit.js is OH-161's and tests/webui/test_circuit.py is OH-536's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files.

## Milestones

- [x] A test in tests/webui/test_circuit.py gives the bench above: the first LED is not told "off", and its reason says that another pin strength and a lower drop together may light it. It fails on the code before
- [x] The dark parts that no strength lights stay "off": `aside`, and the dark LEDs of a matrix
- [x] On random benches of the ticket's layout and on general ones, solved at strengths between the two ends, no part is told it is off or carries no current where one of those solves gives it one
- [x] All of tests/webui passes with the change, or fails only where its base does, over the patches it stands on and over the others waiting for the same files
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while its files are claimed, the patch in this ticket applies after the patches it stands on and its tests pass from it

## Where it stands, 2026-12-25

**The fix is written, tested and reviewed, and is not on master.** It is the patch below, and it goes on after OH-550's patch. OH-161 claims webui/static/circuit.js and OH-536 claims tests/webui/test_circuit.py, so this ticket is `blocked` and claims nothing.

### What it does

- **The ticket's bench:** the first LED is no longer "off". It is told "no current with every pin at its datasheet's worst case and every LED at its highest drop, but a stronger pin and a lower drop together may light it". The first milestone asked for a sentence about a pin between its ends. This is OH-550's sentence for a pin and a drop together, and it is true here, so no new one was added and the milestone was reworded.
- **How:** `mayCarry` tries each pin that both helps and harms at its weakest and at its strongest. Now, where such a pin is there and a diode is on in one of those tries and off in another, a current is said to be possible.
- **Why that is enough:** where every diode has the same state in every try, the bench is linear between them, and one strength there moves a current one way all along. So the ends settle what is between.
- **It is asked last,** in the question that varies pins and drops together. A part that a pin alone or a drop alone may light is told so, as before.
- **"Off" stays** for `aside` and for the dark LEDs of a matrix. The ticket proposed two other ways. `if (helps && harms) return true;` takes the right "off" from 7 to 14 times as many parts, and trying the strengths at which a diode changes state is OH-623.

### What was run

- **tests/webui/test_circuit.py:** 122 pass, 153 over OH-471, 156 over OH-471 and OH-520, and 124 over OH-529. The new test fails on OH-550's code.
- **Random benches,** each solved at strengths between the ends as well: 177,978 parts told "off" on the final commits, over the four stacks in the table, and none of them false. An earlier run of the same code gave 171,925 and none false. OH-550's code gives 37 false in 45,041 on this ticket's layout.
- **Mutations:** all 10 changes made to the new lines fail a test, and the unchanged code passes the same run.
- **Every suite:** all of tests/webui gives 1,109 passed, 298 skipped and 4 expected failures on the final commit. The skips want compilers, vendor files or 3D models that are not here. The reviewer ran all of tests/webui over the other stacks and their bases: 1,110 passed and 1 failed over OH-529, 1,103 and 3 over OH-471, and 1,106 and 3 over OH-471 and OH-520. The same tests fail there without this change: 1 in test_artefacts.py, which wants a core that was not built in that copy, and, over OH-471, 2 in test_bench_board_change.py and 1 in test_bench_drive.py.
- **On master:** merged with master at b87abdad there is no conflict, and tests/webui/test_circuit.py passes there.
- **Checkers:** the licence, delta, banned-symbol and board-claim checks pass. The layering, board-contract and part-schema ones are skipped, because there is no PICSimLab source here. `checkall.py` was not run as one command.
- **Review:** an opus agent that did not write the change approved the four commits in the table. On its own random benches it found none of about 412,000 parts told "off" wrong in the first version, and none of about 273,000 in the final commits, where it proved 35 wrong in the code they stand on. Its benches have no pull-ups, so the pull-ups of OH-471 are not covered by them. Six of its 20 small mutations fail no test; it could prove no wrong "off" from any of them.
- **Cost:** `analyse` takes as long as before on random dense benches of 8 resistors, 8 LEDs and 6 pins: 1.2 ms on average, and 3.2 ms at the slowest twentieth against 3.4 before. A ladder of 60 LEDs took 105 ms against 125, on a busy machine.

### Answers it no longer gives

A part that no strength lights loses its "off" where a diode elsewhere on the bench changes state between a pin's ends. Counted on random benches:

| Benches | Right "off" answers | Lost |
|---|---|---|
| resistors, LEDs and pins | 356,416 | 95 |
| dense ones | 218,388 | 311 |
| this ticket's layout | 169,670 | 2,125 |

OH-623 is about getting most of them back.

### Over the other waiting patches

- **OH-518** goes on top with no conflict: 123 pass.
- **OH-568** changes `mayCarry` too and conflicts with this. Its worker was told of this one, and it goes second and makes the branch that holds both. The rule here is for a pin that both helps and harms. OH-568 has its own for a resistance that does. Two things to check there, both inferred and not tried: its resistances are solved as diodes, so one that changes state between two tries must count as a diode that does; and its question about pins and resistances with no drops may need this rule as well.
- **OH-543** conflicts with OH-527 in the same function, and its ticket says how to resolve it. It goes before OH-527, so before this.

### Filed from this

OH-623. It waits for this one, for OH-568 and for the same files.

### To land it

1. Land OH-550 and what it waits for, by the steps in their tickets.
2. Check that OH-161 no longer claims webui/static/circuit.js and OH-536 no longer claims tests/webui/test_circuit.py, then `python tools/tickets.py set OH-569 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
3. Cherry-pick the last commit of the local branch that fits what has landed:

   | Landed before it | Local branch | Commit |
   |---|---|---|
   | OH-550, without OH-471 | `oh-569-owner` | 133fc90b |
   | and OH-471 | `oh-569-over-550-over-471` | b3659348 |
   | and OH-471 and OH-520 | `oh-569-over-550-over-520-over-471` | 4f4aadc7 |
   | and OH-529, without OH-471 | `oh-569-over-550-over-529` | 9c8ccb6e |

   Without OH-471, `git apply --3way` of the patch below does as well.
4. Build the cores (`python tools/build_core.py`), then run the suites and `python tools/checkall.py`.

**Note 2026-12-25:** Waits for OH-550 and what it waits for to land, for OH-161 to give back webui/static/circuit.js, and for OH-536 to give back tests/webui/test_circuit.py. The local branches are `oh-569-owner` at 133fc90b, `oh-569-over-550-over-471` at b3659348, `oh-569-over-550-over-520-over-471` at 4f4aadc7 and `oh-569-over-550-over-529` at 9c8ccb6e. No other file is needed. There is no simplify step, screenshot tool or ticket sync in this repository, so none was run.

## The patch

It applies to 1ba77b97, the head of `oh-550-owner`.

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 5bbcc401..e2ad4f5c 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -2726,6 +2726,69 @@ def test_each_strength_a_pin_may_have_is_tried_before_a_part_is_off(tmp_path):
         assert part["drive"] == "off", (name, part)
 
 
+def test_a_pin_between_its_ends_may_light_a_part_that_neither_end_does(tmp_path):
+    """**A pin that raises both legs of an LED can light it part of the way
+    up** (OH-569). Pin 12 raises the LED's anode through 47 ohm. Past another
+    LED's drop it raises the cathode faster. So the first LED, at the bottom of
+    its band, lights with the pin at 14 ohm and not at the 40 of its datasheet
+    or at next to none, and it was told "off", "nothing is driving it". So was a
+    resistor in its row, "both its leads are at the same voltage".
+
+    It is still "off" where the other LED is on at both ends: nothing turns on
+    or off between them, so no strength there gives more than the ends do. It
+    is "off" too where the pin raises one leg only, though the other LED is on
+    at one end and off at the other: the more it raises that leg, the better."""
+    got = run(tmp_path, """
+        const ohms = (value) => ({...RESISTOR, model: {kind: "resistor", ohms: value}});
+        const low = {...LED, model: {...LED.model, forwardVolts: 1.8, seriesOhms: 10}};
+        const pads = [{name: "12", state: "high"}, {name: "13", state: "low"},
+          {name: "11", state: "high"},
+          ...["5V", "3V3", "GND"].map((name) => ({name, state: "unknown"}))];
+        // `first` is the part asked about and whatever is in a row with it.
+        const ask = (rows, supply) => analyse({supply, pads,
+          parts: rows.map(([part]) => part),
+          wires: rows.flatMap(([part, ...ends], index) => ends.map((pad, end) => ({
+            pad, part: index, terminal: part.model.kind === "diode"
+              ? ["anode", "cathode"][end] : part.terminals[end]}))),
+        }).parts[0];
+        const say = (first, [pUp, pDown, qUp, qDown], supply, ground = "GND") =>
+          ask([...first, [LED, "12", "q"], [ohms(47), "12", "p"], [ohms(47), "12", "GND"],
+            [ohms(pUp), "5V", "p"], [ohms(pDown), "p", "GND"], [ohms(qUp), "5V", "q"],
+            [ohms(qDown), "q", ground]], {...UNO, ...supply});
+        const lights = [100, 150, 1000, 330];
+        const row = (led) => [[ohms(10), "p", "x"], [led, "x", "q"]];
+        console.log(JSON.stringify({
+          led: say([[LED, "p", "q"]], lights),
+          resistor: say(row(LED), lights),
+          // Pin 13 only helps, and is asked about after the one that does both.
+          second: say([[LED, "p", "q"]], lights, {}, "13"),
+          // Pin 11 does both as well, by way of pin 12.
+          two: say([[LED, "p", "q"], [ohms(1000), "11", "12"]], lights),
+          // The same bench upside down: pin 13 lowers both legs.
+          down: ask([[LED, "q", "p"], [LED, "q", "13"], [ohms(47), "13", "p"],
+            [ohms(47), "13", "5V"], [ohms(100), "GND", "p"], [ohms(150), "p", "5V"],
+            [ohms(1000), "GND", "q"], [ohms(330), "q", "5V"]], UNO),
+          real: [40, 14, 1e-6].map((pin) => [[[low, "p", "q"]], row(low)].map(
+            (first) => /^(no|too little) current/.test(
+              say(first, lights, {sourceOhms: pin}).reason))),
+          off: [say([[LED, "p", "q"]], [470, 100, 1000, 47]),
+            // A 3.3 V pin beside 5V is tried at both ends, though it only helps.
+            ask([[LED, "12", "q"], [LED, "5V", "12"], [ohms(1000), "12", "GND"],
+              [ohms(100), "5V", "q"], [ohms(150), "q", "GND"]],
+              {...UNO, volts: 3.3, sinkOhms: 40, typical: true})],
+        }));
+    """)
+    #: What the two are told is true: only the strength between gives a current.
+    assert got["real"] == [[True, True], [False, False], [True, True]]
+    for name, does in (("led", "light it"), ("resistor", "drive one through it"),
+                       ("second", "light it"), ("two", "light it"), ("down", "light it")):
+        assert got[name]["drive"] == "unanswerable", got[name]
+        assert got[name]["reason"] == (
+            "no current with every pin at its datasheet's worst case and every LED at "
+            f"its highest drop, but a stronger pin and a lower drop together may {does}")
+    assert [part["drive"] for part in got["off"]] == ["off", "off"], got["off"]
+
+
 def test_an_led_is_off_only_where_no_drop_in_its_band_lights_it(tmp_path):
     """**2.1 V does not light an LED that drops 2.2, and lights one that drops
     1.8** (OH-550). 330 ohm from 5V and 240 to GND leave a node at 2.1 V, and
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 810885dc..afb027e0 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -903,9 +903,9 @@ export function analyse(bench) {
   };
   //: **What puts a current of more than `floor` through an element that has
   //: none**: other "pins" (OH-527), other "drops" (OH-550), or "both" together
-  //: where neither does alone. Null where nothing allowed does. `solved` has
-  //: every pin at its datasheet's worst and every diode at the top of its bands.
-  //: With no floor, any current counts that `carries` counts.
+  //: where neither is found to alone. Null where nothing allowed does. `solved`
+  //: has every pin at its datasheet's worst and every diode at the top of its
+  //: bands. With no floor, any current counts that `carries` counts.
   //:
   //: `furthest` settles most of them: there is none where the end the current
   //: enters by cannot get far enough above the other.
@@ -921,6 +921,13 @@ export function analyse(bench) {
   //: harms, as a drop inside its bands may give one that neither end of them
   //: does; where that is more tries than are worth making; and where a part with
   //: no model carries current in one of them.
+  //:
+  //: So it is where a pin does both and a diode is on in one try and off in
+  //: another (OH-569): a strength between them may give a current that none of
+  //: them does. Where every diode stays as it was, none does. The bench is then
+  //: a linear one, where any one strength moves a current one way all along, so
+  //: what holds of a current or of a diode at all the ends holds between them.
+  //: It is told as "both", the last that is asked.
   const mayCarry = (element, floor = 0) => {
     const { id, a, b, kind } = element;
     if (a === b || !inLoop(element, elements)) return null;
@@ -929,6 +936,7 @@ export function analyse(bench) {
       furthest(true, from) - furthest(false, to) - drop > Math.max(floor * ohms, 1e-6));
     const found = (pins, drops) => ways.some(([from, to]) => {
       let tries = [[]];
+      let mixed = false;
       //: Tries each way, a way being the elements it takes and by how much.
       const each = (options) => {
         tries = tries.flatMap((taken) => options.map((more) => [...taken, ...more]));
@@ -938,6 +946,7 @@ export function analyse(bench) {
         const helps = grouped.around(at, near, far);
         const harms = grouped.around(at, far, near);
         const either = high && above(at) && (helps || harms);
+        mixed ||= helps && harms;
         const times = [];
         if (helps || either) times.push(strong);
         if (harms || either) times.push(weak);
@@ -947,11 +956,14 @@ export function analyse(bench) {
       const lower = drops.filter((diode) => diode === element || lifts(diode, from, to));
       if (lower.some((diode) => diode !== element && lifts(diode, to, from))) return true;
       each([lower.map((diode) => [diode.id, 1])]);
+      const states = [];
       return tries.some((taken) => {
         const again = solveWith(new Map(taken));
+        states.push(again.on);
         return !again.ok || noMinimum(a, again) || noMinimum(b, again)
           || (floor ? Math.abs(again.amps[id]) > floor : carries(element, again));
-      });
+      }) || (mixed && drops.some((diode) =>
+        states.some((on) => on[diode.id] !== states[0][diode.id])));
     });
     return found(drives, []) ? "pins" : found([], diodes) ? "drops"
       : found(drives, diodes) ? "both" : null;
```

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-527 to be done, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
