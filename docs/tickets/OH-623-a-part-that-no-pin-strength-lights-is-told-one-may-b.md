---
id: OH-623
title: A part that no pin strength lights is told one may, because a diode elsewhere
  turns on
status: blocked
priority: P2
owner: worker/oh-623
created: '2026-12-25'
---

Found in OH-569's review. It is not a wrong "off" but the opposite: a part that is off, and is told only that a current may be possible.

OH-569 says that a part may be lit where some pin both helps and harms its current and some diode is on at one end of that pin's strengths and off at the other. That is safe but wider than it need be, because a diode elsewhere on the bench may change state without giving this part anything. Counted on random benches solved at strengths between the ends, OH-569 takes the right "off" from 95 of 356,416 parts on benches of pins, 311 of 218,388 on dense ones, and 2,125 of 169,670 on the layout in its ticket.

What to change: in `mayCarry`, in webui/static/circuit.js, where just one pin both helps and harms, halve the range of its strength until the diode states at the two ends of each piece agree, or a limit on the number of solves is reached. A piece whose ends agree is settled by its ends, by the argument in OH-569's comment. Where the limit is reached, or more than one pin does both, answer as OH-569 does.

OH-569's reviewer tried this in about 10 lines. On its own benches the right answers lost fell from 18 to 3 on pins, from 108 to 59 on dense ones and from 740 to 96 on the ticket's layout, and none of 19,173 parts told "off" was wrong. Its time was not measured.

Done when a test in tests/webui/test_circuit.py gives a bench where a diode elsewhere changes state between the ends of one pin, no strength lights the part, and it is told "off", which fails on OH-569's code; `test_a_pin_between_its_ends_may_light_a_part_that_neither_end_does` passes; random benches give no false "off"; and the time `analyse` takes on dense benches is measured before and after. Take it after OH-569, and after OH-568, which changes the same function. Files it needs: webui/static/circuit.js, which OH-161 claims, and tests/webui/test_circuit.py, which OH-536 claims. So touches is empty and this waits for them.

**Note 2026-12-25:** Skipped by the batch-oh-622 worker on 2026-12-25, nothing changed: on origin/master at aaae7296, OH-161 (in-progress) claims webui/static/circuit.js and OH-536 (in-progress) claims tests/webui/test_circuit.py, and the two tickets this is to be taken after are not done (OH-568 in-progress, OH-569 blocked). Hand it out once all four are out of the way.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. OH-161 still claims webui/static/circuit.js and OH-536 tests/webui/test_circuit.py, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files (branch `oh-568-over-569` at 30e115de, which holds OH-568 and OH-569). OH-568 is still being worked on, so its final commit is to be checked for before this ends.

## Milestones

- [x] A test in tests/webui/test_circuit.py gives a bench where a diode elsewhere changes state between the ends of one pin and no strength lights the part, which is told "off". It fails on the code before
- [x] `test_a_pin_between_its_ends_may_light_a_part_that_neither_end_does` passes, and the dark LEDs of a matrix stay "off"
- [x] On random benches solved at strengths between the ends, no part is told it is off, or that no current flows, where one of those solves gives it one, and the right "off" answers lost are counted before and after
- [x] The time `analyse` takes on random dense benches is measured before and after
- [x] All of tests/webui passes with the change, or fails only where its base does
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while its files are claimed, the patch in this ticket applies after the patches it stands on and its tests pass from it

## Where it stands, 2026-12-25

**The fix is written, tested and reviewed, and is not on master.** It is the patch below, and it goes on after OH-568's patch. OH-161 claims webui/static/circuit.js and OH-536 claims tests/webui/test_circuit.py, so this ticket is `blocked` and claims nothing.

### What it does

- **The ticket's bench:** a part between the two legs is "off" again where no strength of the pin lights it, though the other LED turns on partway. So is a resistor in its row, and so are both beside a second pin that helps and harms.
- **The rule this ticket asked for gives back nothing by itself.** Halving until the ends agree never settles the piece in which the LED turns on: its ends differ however small it is. Tried alone, it gave back none of the lost answers on three kinds of random bench. OH-569's reviewer, whose trial did give some back, must have had something more than the ticket says.
- **What was added:** a bound on the voltage. The strength of one pin moves the voltage of each place on the bench one way all along, LEDs turning on or not. So over a piece, the voltage across a part is at most the highest its one end gets at the ends of the piece, less the lowest its other end gets. Where that does not pass what the part drops, nothing in the piece lights it.
- **LEDs in a row:** an LED which that bound says is dark all through the piece carries nothing, and neither does what is in a row with it.
- **Several such pins at once** are settled too, which this ticket did not ask for. The ends are then every pairing of theirs, and the same two arguments hold.
- **The limit is `MAX_TRIES`,** the 64 solves there were before. No new limit was added. Where it runs out, a current is said to be possible, as before.

### What was run

- **tests/webui/test_circuit.py:** 126 pass, 158 over OH-471, and 161 over OH-471 and OH-520. The new test fails on OH-568's code and is the only one that does.
- **Random benches:** no false "off" on any of 11 kinds, before or after, and no part went from "off" to "may". The table below has the counts. Each answer that differed, and 3% of the rest, was searched for strengths, drops and resistances that light the part.
- **Over the two pull-up stacks,** with some inputs pulled up: no false "off" either, in 63,364 benches over OH-471 and 45,863 over OH-471 and OH-520.
- **Mutations:** all 9 changes made to the new lines fail a test, and the unchanged code passes the same run.
- **All of tests/webui:** 1,318 passed, 25 failed, 127 skipped and 4 expected failures, with compilers, models and a site build linked in. The same 25 fail on OH-568's code. They are the compile and board tests that OH-568's ticket names. Without those links the same tests fail as without this change on all three stacks. One compile test failed once over OH-471 on a busy machine and passes alone.
- **On master:** merged with master at d4bfc283 there is no conflict, and tests/webui/test_circuit.py passes there.
- **Checkers:** the licence, delta, banned-symbol and board-claim checks pass. The layering and part-schema ones are skipped, because there is no PICSimLab source here. `checkall.py` was not run as one command.
- **Cost:** no change beyond the noise. On 1,500 random dense benches of 8 resistors, 8 LEDs and 6 pins, in three runs by turns, `analyse` took 2.10, 1.56 and 1.25 ms on average before and 2.22, 1.50 and 1.44 after. The slowest twentieth took 6.47, 4.48 and 3.35 ms before and 6.33, 4.25 and 4.08 after. A ladder of 60 LEDs took 103 to 128 ms either way.
- **Review:** an opus critic agent that did not write the change approved it. A solver of its own, sharing no code with this one, found no wrong "off" from this change among 31,861 "off" parts in 273,498 random benches, 9,089 of them newly "off", nor in 82,615 benches over the pull-up stacks. It also argued the bound through for several pins, and for a pin above the rail. It asked for two comments to be put right, one of which had the ends of `shares` the wrong way round. Both are, and that is all that changed after it looked: tests/webui/test_circuit.py passes on all three branches again.

### The right "off" answers it gives back

"Lost" is against the code before OH-569. OH-568 is in both of the last two columns, so some of what is lost there is for a resistance and not for a pin.

| Random benches | Benches | "Off" before OH-569 | Lost without this | Lost with it |
|---|---|---|---|---|
| OH-569's layout | 37,764 | 99,324 | 808 | 94 |
| the same, resistors with a 5% tolerance | 37,234 | 82,693 | 0 | 0 |
| the same, on a chip whose figures are typical | 30,247 | 73,479 | 1,723 | 269 |
| the same, resistors that may be next to nothing | 29,393 | 43,365 | 204 | 7 |
| a resistor and an LED in a row | 5,310 | 17,700 | 758 | 77 |
| with a part with no model | 16,126 | 13,382 | 376 | 35 |
| a pin near a rail above its supply | 3,530 | 8,824 | 736 | 26 |
| resistors, LEDs and pins | 10,232 | 61,974 | 116 | 15 |
| the same, with a 5% tolerance | 7,717 | 44,490 | 16 | 1 |
| the same, resistors that may be next to nothing | 4,849 | 23,792 | 40 | 6 |
| dense ones | 1,787 | 15,493 | 40 | 4 |

### What it does not settle

- **A resistance solved as a diode** may turn from one try to another. That alone is not told, as in OH-568: measured, and not proved. The comment in the code says so.
- **A resistor with a tolerance** that helps and harms brings the "may" back, where another diode may conduct. That is OH-568's rule. On the ticket's bench 0.1% on the resistor from the pin to GND is enough, and with 5% on every resistor all three benches of the test are told "may". The page's own 220 ohm resistor has such a tolerance, so this change helps few benches made on the page: in the reviewer's run on parts from the page, 143 of about 475,000 answers. OH-627 is filed for it.
- **Right answers still lost** are mostly parts close to their limit, where 64 solves do not reach a small enough piece. That is inferred.

### Over the other waiting patches

- **OH-471 and OH-520** conflicted in three places, and the branches below hold the result. A pad's pull-up is a conductor there, so what is in a row with a dark LED is asked of `everything` and not of `elements`. The two differ in 5 of about 180,000 benches made to show it, and none of the 5 was a wrong "off", so no test holds that choice.
- **OH-518** and **OH-546** merge on top with no conflict.
- **OH-521** conflicts in three places, the same as before this.

### To land it

1. Land OH-568 and what it waits for, by the steps in its ticket.
2. Check that OH-161 no longer claims webui/static/circuit.js and OH-536 no longer claims tests/webui/test_circuit.py, then `python tools/tickets.py set OH-623 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
3. Cherry-pick the last commit of the local branch that fits what has landed:

   | Landed before it | Local branch | Commit |
   |---|---|---|
   | OH-568, without OH-471 | `oh-623-owner` | a946743d |
   | and OH-471 | `oh-623-over-471` | 1c2c8b67 |
   | and OH-471 and OH-520 | `oh-623-over-520-over-471` | 43d75898 |

   Without OH-471, `git apply --3way` of the patch below does as well.
4. Build the cores (`python tools/build_core.py`), then run the suites and `python tools/checkall.py`.

**Note 2026-12-25:** Waits for OH-568 and what it waits for to land, for OH-161 to give back webui/static/circuit.js, and for OH-536 to give back tests/webui/test_circuit.py. Filed from this: OH-627. The local branches are in the table above, `oh-623-owner` at a946743d first. No other file is needed. There is no simplify step, screenshot tool or ticket sync in this repository, so none was run.

## The patch

Against webui/static/circuit.js and tests/webui/test_circuit.py with OH-568's patch applied (local commit e1135301).

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 614c6988..2126d94f 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -2954,6 +2954,71 @@ def test_a_pin_between_its_ends_may_light_a_part_that_neither_end_does(tmp_path)
     assert [part["drive"] for part in got["off"]] == ["off"] * 3, got["off"]
 
 
+def test_a_part_is_off_where_no_strength_of_a_pin_that_does_both_lights_it(tmp_path):
+    """**An LED turning on part of the way up a pin's range does not by itself
+    make a current possible** (OH-623). These are the benches of the test above
+    with other resistors: the second LED is off at one end of pin 12's range and
+    on at the other, and a part between the two legs was told that "a stronger
+    pin and a lower drop together may light it". No strength does, so it is
+    "off", and so are a resistor in its row and both with a second such pin.
+
+    The range is halved to find that out, and only so often. Where that runs out
+    nothing is claimed, which is right of an LED that 10 ohm lights and neither
+    end does (`near`), of one that 20 does (`other`), and of a resistor in the
+    row of either."""
+    got = run(tmp_path, """
+        const ohms = (value) => ({...RESISTOR, model: {kind: "resistor", ohms: value, ohmsLow: value}});
+        const low = {...LED, model: {...LED.model, forwardVolts: 1.8, seriesOhms: 10}};
+        const pads = [{name: "12", state: "high"}, {name: "13", state: "low"},
+          {name: "11", state: "high"},
+          ...["5V", "3V3", "GND"].map((name) => ({name, state: "unknown"}))];
+        const ask = (rows, supply) => analyse({supply: {...UNO, ...supply}, pads,
+          parts: rows.map(([part]) => part),
+          wires: rows.flatMap(([part, ...ends], index) => ends.map((pad, end) => ({
+            pad, part: index, terminal: part.model.kind === "diode"
+              ? ["anode", "cathode"][end] : part.terminals[end]}))),
+        }).parts;
+        const bench = (first, [pUp, pDown, qUp, qDown, ground = 47], other = LED) => [...first,
+          [other, "12", "q"], [ohms(47), "12", "p"], [ohms(ground), "12", "GND"],
+          [ohms(pUp), "5V", "p"], [ohms(pDown), "p", "GND"], [ohms(qUp), "5V", "q"],
+          [ohms(qDown), "q", "GND"]];
+        const row = (led) => [[ohms(10), "p", "x"], [led, "x", "q"]];
+        const conducts = (part) => !part.reason.startsWith("no current");
+        const other = (led) => bench(row(led), [22, 150, 330, 330, 150]);
+        const near = (led) => [[led, "x", "q"], [ohms(100), "p", "x"], [LED, "12", "q"],
+          [ohms(47), "12", "p"], [ohms(10), "12", "GND"], [ohms(330), "5V", "p"],
+          [ohms(2200), "p", "GND"], [ohms(10000), "5V", "q"], [ohms(220), "q", "GND"],
+          [ohms(100), "13", "p"]];
+        const off = [[47, 47, 150, 47], [100, 100, 150, 47], [330, 150, 1000, 150]];
+        const across = [...Array(161)].map((_, step) => step / 4 || 1e-6);
+        console.log(JSON.stringify({
+          off: [...off.map((sizes) => bench([[LED, "p", "q"]], sizes)),
+            ...off.map((sizes) => bench(row(LED), sizes)),
+            // Pin 11 does both as well, by way of pin 12.
+            [...bench([[LED, "p", "q"]], off[0]), [ohms(1000), "11", "12"]],
+          ].map((rows) => ask(rows)[0].drive),
+          typical: ask(bench([[LED, "p", "q"]], off[0]), {typical: true})[0].drive,
+          // Whether the second LED conducts at each end, and whether the first does
+          // at any strength, at the bottom of its band.
+          ends: off.map((sizes) => [40, 1e-6].map((sourceOhms) =>
+            conducts(ask(bench([[LED, "p", "q"]], sizes), {sourceOhms})[1]))),
+          any: off.map((sizes) => across.some((sourceOhms) => [LED, low].some((other) =>
+            conducts(ask(bench([[low, "p", "q"]], sizes, other), {sourceOhms})[0])))),
+          near: [near, other].map((rows) =>
+            ask(rows(LED)).slice(0, 2).map((part) => part.drive)),
+          real: [[near, 10], [other, 20]].map(([rows, between]) => [40, between, 1e-6].map(
+            (sourceOhms) => conducts(ask(rows(low), {sourceOhms})[0]))),
+        }));
+    """)
+    assert got["off"] == ["off"] * 7, got["off"]
+    assert got["typical"] == "off"
+    #: What they are told is true, and an LED does turn on between the ends.
+    assert got["ends"] == [[False, True]] * 3
+    assert got["any"] == [False] * 3
+    assert got["near"] == [["unanswerable"] * 2] * 2
+    assert got["real"] == [[False, True, False]] * 2
+
+
 def test_an_led_is_off_only_where_no_drop_in_its_band_lights_it(tmp_path):
     """**2.1 V does not light an LED that drops 2.2, and lights one that drops
     1.8** (OH-550). 330 ohm from 5V and 240 to GND leave a node at 2.1 V, and
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 97abb442..069daca0 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -198,7 +198,8 @@ const LEAKED_AMPS = 1e-7;
 //: The most ways of setting the pins and the resistances that are solved for
 //: one part before nothing is claimed of it instead (OH-527). Only one that
 //: moves both ends of a part by ways of their own doubles them, and a high pin
-//: near a rail above the supply.
+//: near a rail above the supply. Each half of a pin's range that is looked at on
+//: its own counts as well (OH-623).
 const MAX_TRIES = 64;
 
 //: What may give a part the current it was not solved with, the fewest first:
@@ -1009,39 +1010,59 @@ export function analyse(bench) {
   //: A current is said to be possible as well where that is more tries than are
   //: worth making, and where a part with no model carries current in one of them.
   //:
-  //: So it is where a pin does both and a diode is on in one try and off in
-  //: another (OH-569): a strength between them may give a current that none of
-  //: them does. Where every diode stays as it was, the bench is a linear one,
-  //: where any one strength moves a current one way all along, so what holds of
-  //: a current or of a diode at all the ends holds between them. A resistance
-  //: solved as a diode may still turn from one try to another. That alone is
-  //: not told, because no random bench had a current that it hid: measured, and
-  //: not proved. It is told as pins and drops together, asked after each alone.
+  //: Where a pin does both, a strength between its ends may give a current that
+  //: neither end does (OH-569), but not where either of these holds:
+  //:
+  //: - Every LED is on at both ends or off at both. The bench is then a linear
+  //:   one, where any one strength moves a current one way all along, so what
+  //:   holds of a current or of an LED at the ends holds between them.
+  //:   A resistance solved as a diode may still turn from one try to another.
+  //:   That alone is not told, because no random bench had a current that it hid:
+  //:   measured, and not proved.
+  //: - The end the current enters by, at the most either end gives it, is not far
+  //:   enough above the other end at its least. An LED turning on or off does not
+  //:   change which way a strength moves a voltage, so neither goes past those.
+  //:   An LED of which that is so is dark all along, and what is in a row with it
+  //:   carries nothing either. A part with no model carries nothing at the ends,
+  //:   or a current is said to be possible, so they are the same at any value of
+  //:   it, and this holds beside one too.
+  //:
+  //: Where neither does, the range is halved and each half asked again (OH-623),
+  //: until the tries run out. The half an LED turns on in never has it the same
+  //: at both ends, so it is the second that settles that one. With several such
+  //: pins the ends are every pairing of theirs, and both hold as they do for one.
+  //: Such a current is told as pins and drops together, asked after each alone.
   const mayCarry = (element, floor = 0) => {
     const { id, a, b, kind } = element;
     if (a === b || !inLoop(element, elements)) return null;
     // A held trimmer's own half is asked about as a half.
     const within = held.has(id) ? elements : middled;
     const { volts: drop, ohms } = lowest(element);
+    const past = (volts) => volts - drop > Math.max(floor * ohms, 1e-6);
     const ways = (kind === "diode" ? [[a, b]] : [[a, b], [b, a]]).filter(([from, to]) =>
-      furthest(true, from) - furthest(false, to) - drop > Math.max(floor * ohms, 1e-6));
+      past(furthest(true, from) - furthest(false, to)));
     const found = (causes) => ways.some(([from, to]) => {
       let tries = [[]];
-      let mixed = false;
+      //: The pins that both help and harm, each with the ends of its range as
+      //: shares, 0 for no resistance and 1 for no drive, so that halving reaches
+      //: every strength from a millionth to a million times.
+      const mixed = [];
       //: Tries each way, a way being the elements it takes and by how much.
-      const each = (options) => {
-        tries = tries.flatMap((taken) => options.map((more) => [...taken, ...more]));
-      };
+      const each = (options, of = tries) =>
+        of.flatMap((taken) => options.map((more) => [...taken, ...more]));
       for (const { at, high, ids, strong, weak } of causes.includes("pins") ? drives : []) {
         const [near, far] = high ? [from, to] : [to, from];
         const helps = grouped.around(at, near, far);
         const harms = grouped.around(at, far, near);
         const either = high && above(at) && (helps || harms);
-        mixed ||= helps && harms;
+        if (helps && harms) {
+          mixed.push({ ids, shares: [strong, weak].map((by) => 1 / (1 + by)) });
+          continue;
+        }
         const times = [];
         if (helps || either) times.push(strong);
         if (harms || either) times.push(weak);
-        if (times.length) each(times.map((by) => ids.map((one) => [one, by])));
+        if (times.length) tries = each(times.map((by) => ids.map((one) => [one, by])));
         if (tries.length > MAX_TRIES) return true;
       }
       const better = new Map();
@@ -1053,18 +1074,34 @@ export function analyse(bench) {
         } else if (mayConduct(part)) {
           if (diodes.some((diode) => diode !== element && mayConduct(diode)
             && (lifts(diode, from, to) || lifts(diode, to, from)))) return true;
-          each([[[part.id, part.ohms / lowest(part).ohms]], []]);
+          tries = each([[[part.id, part.ohms / lowest(part).ohms]], []]);
           if (tries.length > MAX_TRIES) return true;
         }
       }
-      const states = [];
-      return tries.some((taken) => {
-        const again = solveWith(new Map(taken), better, within);
-        states.push(again.on);
-        return !again.ok || noMinimum(a, again) || noMinimum(b, again)
-          || (floor ? Math.abs(again.amps[id]) > floor : carries(element, again));
-      }) || (mixed && causes.includes("drops") && diodes.some((diode) =>
-        states.some((on) => on[diode.id] !== states[0][diode.id])));
+      let left = MAX_TRIES;
+      //: What is left to ask: a try, and the range of each of those pins.
+      const boxes = tries.map((taken) => [taken, mixed]);
+      for (const [taken, pins] of boxes) {
+        left -= 2 ** pins.length;
+        if (left < 0) return true;
+        const corners = pins.reduce((of, { ids, shares }) =>
+          each(shares.map((share) => ids.map((one) => [one, 1 / share - 1])), of), [taken]);
+        const solves = corners.map((corner) => solveWith(new Map(corner), better, within));
+        if (solves.some((again) => !again.ok || noMinimum(a, again) || noMinimum(b, again)
+          || (floor ? Math.abs(again.amps[id]) > floor : carries(element, again)))) return true;
+        if (!causes.includes("drops") || diodes.every((diode) =>
+          solves.every(({ on }) => on[diode.id] === solves[0].on[diode.id]))) continue;
+        const most = (high, low) => Math.max(...solves.map(({ volts }) => volts[high]))
+          - Math.min(...solves.map(({ volts }) => volts[low]));
+        const lit = elements.filter((part) => !diodes.includes(part)
+          || most(part.a, part.b) - (better.get(part.id) ?? part).volts > 1e-6);
+        if (!past(most(from, to)) || !inLoop(element, lit)) continue;
+        const [{ ids, shares: [one, two] }, ...rest] = pins;
+        const half = (one + two) / 2;
+        boxes.push(...[[one, half], [half, two]].map((shares) =>
+          [taken, [...rest, { ids, shares }]]));
+      }
+      return false;
     });
     return CAUSES.find(found) ?? null;
   };
```

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-569 to be done, OH-568 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
