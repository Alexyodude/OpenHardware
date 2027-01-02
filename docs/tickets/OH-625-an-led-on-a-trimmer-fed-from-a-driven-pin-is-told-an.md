---
id: OH-625
title: An LED on a trimmer fed from a driven pin is told another trimmer value may
  light it, when none can
status: blocked
priority: P2
owner: worker/oh-625
created: '2026-12-25'
---

Found while fixing OH-568, by a search of 696,242 small random benches held to a second solver. It is not a wrong "off" but the opposite: a part that is off, and is told only that a current may be possible.

An ESP32-C3 bench: a 5 kohm trimmer (4500 to 5500 ohm) at mid travel, one outer end on D2, which is high, the other on GND, and an LED (1.8 to 2.2 V) from the wiper to GND. The wiper sits at 1.65 V at most, whatever the trimmer's value, so the LED cannot light. With the outer end on 3V3 instead it is "off". On D2 it is told "no current with every LED at its highest drop and with every resistance at the top of its tolerance, but a lower drop and another value in that tolerance together may drive one through it". OH-569's code says "off", because it asks nothing about resistances.

The cause: OH-568 asks about a trimmer as one resistance behind the voltage its wiper holds only where both its outer ends are on rails. With an end on a driven pin or on a node, its two halves are asked about as two resistances that may differ in opposite directions, which a trimmer's cannot: they are parts of one track. In that search 2,217 of the 2,268 needless answers were on benches with a trimmer, nearly all of this kind. The same halves make a trimmer's "at least" figure lower than it need be.

What to change: `mayCarry` in webui/static/circuit.js, so that both halves move by the same share of the band. Two halves that scale together do not move a part's current one way over the band when something is in series with them, so the two ends of the band are not enough by themselves. A driven pin is a voltage behind its own resistance, so one way is to add the pin's to the half beside it and to show which end is the worst; another is to bound the voltage the wiper holds over the whole band.

Done when the bench above is told "off" in a test in tests/webui/test_circuit.py, which fails on OH-568's code; a bench where a value between the band's ends lights the LED is still told that it may; random benches with trimmers on driven pins, held to a second solver, give no false "off", with the needless answers counted before and after; and `analyse` is timed before and after. Take it after OH-568, and with an eye on OH-623, which changes the same function. Files it needs: webui/static/circuit.js, which OH-161 claims, and tests/webui/test_circuit.py, which OH-536 claims. So touches is empty and this waits for them.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Handed back unstarted by a batch run: the fix needs webui/static/circuit.js, which OH-161 (in-progress) claims, and tests/webui/test_circuit.py, which OH-536 (in-progress) claims. No code or test was changed. Set to P2 as a skipped ticket; hand it out again once OH-161 and OH-536 are done, and look at OH-623, whose patch changes the same function.

**Note 2026-12-25:** Taken. OH-161 still claims webui/static/circuit.js and OH-536 tests/webui/test_circuit.py, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files (branch `oh-623-owner` at a946743d, which holds OH-568, OH-569 and OH-623). `tools/tickets/tickets.mjs` is not in this repository, so `tools/tickets.py` is used and the milestones are kept by hand.

## Milestones

- [x] A test in tests/webui/test_circuit.py has the 5 kohm trimmer on a high D2 and GND with an LED from its wiper to GND told "off". It fails on OH-623's code
- [x] A test has a bench where a value of the trimmer between the ends of its band lights the LED and neither end does, and the LED is still told that it may be lit
- [x] Random benches with trimmers on driven pins and on nodes, held to a second solver, give no false "off", with the needless answers counted before and after
- [x] The time `analyse` takes is measured before and after
- [x] All of tests/webui passes with the change, or fails only where its base does
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while its files are claimed, the patch in this ticket applies after the patches it stands on and its tests pass from it

## Where it stands, 2026-12-25

**The fix is written, tested and reviewed, and is not on master.** It is the patch below, and it goes on after OH-623's patch. OH-161 claims webui/static/circuit.js and OH-536 claims tests/webui/test_circuit.py, so this ticket is `blocked` and claims nothing.

### What it does

- **The ticket's bench** is "off". So are an LED between the wipers of two trimmers, one beside a second LED, and one on a trimmer whose two ends are on the same pin.
- **The rule:** the first try still takes a trimmer's two halves apart, since that is quick and settles most benches. Only where that try gives a current, and had to have the halves at different ends of the band to do it, is the band halved and each half asked again. The halves are then never further apart than what is left of the band, so a current that no value gives is gone after a few solves.
- **A value between the ends** that lights an LED is still told as "may", because the halving gets down to it or the tries run out.
- **A half that both helps and harms** is tried at both ends of the band. Before, it brought the "may" at once wherever another LED could turn on.
- **The limit is `MAX_TRIES`,** the 64 solves there were before. No new limit was added. Where it runs out, a current is said to be possible, as before.

### What was run

- **The new test** fails on OH-623's code and passes with the change, on all three branches below. 26 small changes to the new code were tried against it, and it catches all but one, which changes no answer. The reviewer tried more and found a gap, and a bench was added that closes it.
- **tests/webui/test_circuit.py** passes on the three branches.
- **All of tests/webui**, with the cores and the sketch builds in place: the same 25 tests fail with the change as without it, and one more passes, the new one.
- **Every suite,** without those builds: no failure, with the change or without.
- **The checkers** for licences, deltas, banned symbols, board claims and ticket claims pass. Layering, board contract and part schemas skip here, since there is no PICSimLab source on this machine.
- **`analyse`, in ms on average:** 0.27 to 0.31 for an LED off a wiper with loads, 0.45 to 0.58 between two wipers, 0.42 to 0.45 for benches with trimmers anywhere. The slowest of these went from 24 to 33. Benches with no trimmer, LED matrices among them, take what they took.
- **The slowest bench known** is a row of 12 trimmers with LEDs, which went from 5 ms to 300. Four trimmers take 4 ms, eight 24 and twenty 31. Some rare random benches went from 3 ms to between 73 and 98. Halving the number of tries would bring the row to 43 ms and lose 7% of the "off" answers this gives back, so it was left.
- **An independent reviewer** approved it with a solver of its own: over 80,000 benches and at least 264,183 parts told "off", none of them lit, and 2,786 parts set up so that they could light, none told "off". It did not fuzz the two branches over OH-471. This ticket's worker did, on 43,000 benches, with no wrong "off" either.
- **Not tried:** a browser. Nothing on the page changes but what the verdict says.

### Needless answers, before and after

Parts told "may" where a second solver, written apart from circuit.js, found no strength, drop or value that lights them. It searches at random, so some of what is left may be right.

| Random benches | Before | After |
|---|---|---|
| an LED off a wiper with loads | 2,288 | 406 |
| an LED between two wipers, or a wiper and a divider | 8,455 | 2,642 |
| trimmers, LEDs, resistors and pins anywhere | 2,926 | 1,867 |
| the same, resistors with no tolerance | 2,613 | 1,371 |

About 169,000 benches in all. No part told "off" was found lit, before or after, and no part went from "off" to "may".

### What it does not settle

- **A resistor with a tolerance** that helps and harms still brings the "may" back where another LED may turn on. That is OH-627, which is to go on after this.
- **Needless answers from an LED's drop alone** stay as OH-550 left them.
- **The least current of a lit part** is still worked out with a trimmer's halves apart, so its "at least" figure is left out on benches where every value of the trimmer gives one. OH-648 is filed for it.
- **A false reason shows more often.** A part that carries a little under 0.5 mA, and that nothing can light, is rightly "off" but is told "no current: both its leads are at the same voltage". The code did that before for fixed values. More parts are now told "off", so more get it: in the reviewer's benches, 1,154 of 4,500 newly "off" parts carried up to 0.486 mA. OH-527's ticket records the sentence and says OH-471 replaces it.

### Over the other waiting patches

- **OH-471 and OH-520** conflicted in the same two places, and the branches below hold the result.
- **OH-518, OH-546** and master merge with no conflict.
- **OH-521** conflicts in the same three files as it does with OH-623.

### To land it

1. Land OH-623 and what it waits for, by the steps in its ticket.
2. Check that OH-161 no longer claims webui/static/circuit.js and OH-536 no longer claims tests/webui/test_circuit.py, then `python tools/tickets.py set OH-625 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
3. Cherry-pick the last commit of the local branch that fits what has landed:

   | Landed before it | Local branch | Commit |
   |---|---|---|
   | OH-623, without OH-471 | `oh-625-owner` | f279a740 |
   | and OH-471 | `oh-625-over-471` | 57f03feb |
   | and OH-471 and OH-520 | `oh-625-over-520-over-471` | 4999013f |

   Without OH-471, `git apply --3way` of the patch below does as well.
4. Build the cores (`python tools/build_core.py`), then run the suites and `python tools/checkall.py`.

**Note 2026-12-25:** Written, tested and reviewed, and blocked. It waits for OH-623, and for what that waits for, to be on master; for OH-161, which claims webui/static/circuit.js; and for OH-536, which claims tests/webui/test_circuit.py. Those are the only two files it changes. Local branches: `oh-625-owner` f279a740, `oh-625-over-471` 57f03feb, `oh-625-over-520-over-471` 4999013f. OH-627 goes on top of it, and OH-648 is a follow-up.

## The patch

Against webui/static/circuit.js and tests/webui/test_circuit.py with OH-623's patch applied (local commit a946743d).

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 2126d94f..d1ac21cf 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -3019,6 +3019,67 @@ def test_a_part_is_off_where_no_strength_of_a_pin_that_does_both_lights_it(tmp_p
     assert got["real"] == [[False, True, False]] * 2
 
 
+def test_a_trimmers_halves_are_off_by_the_same_part_of_its_value(tmp_path):
+    """**A trimmer at mid travel halves what is across it, whatever its value**
+    (OH-625). Across an ESP32-C3's high pin and GND its wiper is at 1.65 V at
+    most, and an LED there that takes 1.8 was told that "a lower drop and
+    another value in that tolerance together may drive one through it": the half
+    at the pin was taken at the bottom of its band and the other at the top. So
+    was one from the wiper of one trimmer to that of another.
+
+    A value in the band still counts. With 2,200 ohm beside it an LED of 1.2 V
+    lights on a trimmer of 900 ohm and not on one of 11,000 (`least`). And one
+    of 2 V, across the lower half of a trimmer from 5V with 10 ohm below it and
+    470 beside it, lights at 100 ohm and at neither 20 nor 1,000 (`inner`).
+
+    A half that both helps and harms is asked about at both ends of its band, and
+    in between where another LED turns, as in the third bench of `off`. The last
+    is a trimmer with one pin at both its ends, which nothing drives. In `apart`
+    one half helps and the other does both, and they light the LED only where the
+    two are at different values."""
+    got = run(tmp_path, """
+        const ohms = (value) => ({...RESISTOR, model: {kind: "resistor", ohms: value, ohmsLow: value}});
+        const pot = (most, least = most) => ({...POT, model: {...POT.model, ohms: most, ohmsLow: least}});
+        const led = (volts, least = volts) => ({...LED, model: {...LED.model,
+          forwardVolts: volts, forwardVoltsLow: least, seriesOhms: 30, seriesOhmsLow: 30}});
+        const ask = (rows, supply = C3) => analyse({supply,
+          pads: [["2", "high"], ["3", "high"], ["4", "low"], ["5V"], ["3V3"], ["GND"]]
+            .map(([name, state = "unknown"]) => ({name, state})),
+          parts: rows.map(([part]) => part),
+          wires: rows.flatMap(([part, ...ends], index) => ends.map((pad, end) => ({
+            pad, part: index, terminal: part.model.kind === "diode"
+              ? ["anode", "cathode"][end] : part.terminals[end]}))),
+        }).parts[0];
+        const least = (...band) => ask([[led(1.2), "w", "GND"], [pot(...band), "2", "w", "GND"],
+          [ohms(2200), "w", "GND"]]);
+        const inner = (...band) => ask([[led(2), "p", "q"], [pot(...band), "5V", "p", "q"],
+          [ohms(470), "p", "GND"], [ohms(10), "q", "GND"]], UNO);
+        console.log(JSON.stringify({
+          off: [[[LED, "w", "GND"], [POT, "2", "w", "GND"]],
+            [[LED, "w", "v"], [pot(1100, 900), "4", "w", "3V3"], [pot(1100, 900), "4", "v", "GND"],
+              [led(3.2, 2.8), "3V3", "v"]],
+            [[LED, "w", "v"], [ohms(68), "w", "4"], [ohms(10000), "u", "v"],
+              [pot(650, 350), "w", "3", "u"], [pot(650, 350), "GND", "v", "3"]],
+            [[POT, "4", "w", "4"], [led(1.7, 1.5), "w", "GND"], [ohms(2200), "w", "3V3"]],
+          ].map((rows) => ask(rows).drive),
+          may: [least(11000, 900), inner(1000, 20),
+            ask([[led(1.7, 1.5), "2", "v"], [led(3.2, 2.8), "2", "w"],
+              [pot(1300, 700), "2", "w", "GND"], [pot(1300, 700), "u", "w", "v"]]),
+          ].map(({reason}) => reason),
+          apart: ask([[led(2.1, 1.75), "2", "p"], [led(2), "p", "q"], [pot(1500, 150), "p", "u", "q"],
+            [ohms(180), "p", "2"], [ohms(120), "q", "2"], [ohms(47), "u", "GND"]]).drive,
+          least: [11000, 900].map((value) => least(value).drive),
+          inner: [1000, 100, 20].map((value) => inner(value).drive),
+        }));
+    """)
+    assert got["off"] == ["off"] * 4
+    assert got["apart"] == "off"
+    assert got["may"] == ["no current with every resistance at the top of its tolerance, "
+                          "but another value in that tolerance may light it"] * 3
+    assert got["least"] == ["off", "lit"]
+    assert got["inner"] == ["off", "lit", "off"]
+
+
 def test_an_led_is_off_only_where_no_drop_in_its_band_lights_it(tmp_path):
     """**2.1 V does not light an LED that drops 2.2, and lights one that drops
     1.8** (OH-550). 330 ohm from 5V and 240 to GND leave a node at 2.1 V, and
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 069daca0..0b8ce3dd 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -198,8 +198,8 @@ const LEAKED_AMPS = 1e-7;
 //: The most ways of setting the pins and the resistances that are solved for
 //: one part before nothing is claimed of it instead (OH-527). Only one that
 //: moves both ends of a part by ways of their own doubles them, and a high pin
-//: near a rail above the supply. Each half of a pin's range that is looked at on
-//: its own counts as well (OH-623).
+//: near a rail above the supply. Each half of a pin's range (OH-623) or of a
+//: trimmer's band (OH-625) that is looked at on its own counts as well.
 const MAX_TRIES = 64;
 
 //: What may give a part the current it was not solved with, the fewest first:
@@ -720,11 +720,11 @@ export function analyse(bench) {
       elements.push({ kind: "resistor", id: `part:${index}:aw`,
                       a: top, b: wiper,
                       ohms: model.ohms * POT_TRAVEL,
-                      leastOhms: least * POT_TRAVEL });
+                      leastOhms: least * POT_TRAVEL, trimmer: index });
       elements.push({ kind: "resistor", id: `part:${index}:wb`,
                       a: wiper, b: bottom,
                       ohms: model.ohms * (1 - POT_TRAVEL),
-                      leastOhms: least * (1 - POT_TRAVEL) });
+                      leastOhms: least * (1 - POT_TRAVEL), trimmer: index });
       // **Two rails hold a wiper at one voltage, whatever the trimmer's value
       // is** (OH-568): its halves are off by the same part. So all that may
       // vary is one resistance behind that voltage, and halves taken apart
@@ -869,7 +869,7 @@ export function analyse(bench) {
   //: the top while it is off: no value in between helps more, whichever way the
   //: current runs. A trimmer's halves are taken apart from each other, which can
   //: only be further from what was solved than the real one, whose two are off by
-  //: the same part: but for one in `held`, where `mayCarry` asks.
+  //: the same part: `mayCarry` asks again where that is all that gives a current.
   const helping = (part, a, b) => {
     const helps = lifts(part, a, b);
     const harms = lifts(part, b, a);
@@ -1032,6 +1032,22 @@ export function analyse(bench) {
   //: at both ends, so it is the second that settles that one. With several such
   //: pins the ends are every pairing of theirs, and both hold as they do for one.
   //: Such a current is told as pins and drops together, asked after each alone.
+  //:
+  //: **A trimmer's two halves are off by the same part of its value** (OH-625),
+  //: and what gives the current may take one at the bottom of its band and the
+  //: other at the top, which no trimmer is. So where a try gives one, and only
+  //: with a trimmer's halves apart, the band is halved and each half asked again
+  //: in the same way. The halves are then never further apart than what is left
+  //: of the band, so a current that no value gives is gone after a few, and one
+  //: is said to be possible where the first try over a piece of the band that
+  //: gives it has every trimmer at one value, or when the tries run out.
+  //:
+  //: A half that both helps and harms is tried at both ends of its band, as such
+  //: a pin is. Its band is halved as a pin's range is where an LED turns, but the
+  //: second of the two above does not hold for it: neither of its ends is on a
+  //: rail, so more of it may raise one node and lower the other. What is said of
+  //: the first, that a resistance solved as a diode may turn as well, holds here
+  //: too: measured, and not proved.
   const mayCarry = (element, floor = 0) => {
     const { id, a, b, kind } = element;
     if (a === b || !inLoop(element, elements)) return null;
@@ -1065,41 +1081,83 @@ export function analyse(bench) {
         if (times.length) tries = each(times.map((by) => ids.map((one) => [one, by])));
         if (tries.length > MAX_TRIES) return true;
       }
+      //: Whether another diode that moves either end may turn on.
+      const turns = () => diodes.some((diode) => diode !== element && mayConduct(diode)
+        && (lifts(diode, from, to) || lifts(diode, to, from)));
       const better = new Map();
+      //: The halves of each trimmer with what `helping` says of them, and the
+      //: ends of its band as shares of the top.
+      const trimmers = new Map();
       for (const part of [...(causes.includes("drops") ? diodes : []),
                           ...(causes.includes("ohms") ? varying(within) : [])]) {
         const as = part === element ? lowest(part) : helping(part, from, to);
-        if (as) {
+        // It moves neither end, so its value does not matter.
+        if (as === part) continue;
+        if (part.trimmer !== undefined) {
+          if (!trimmers.has(part.trimmer)) {
+            trimmers.set(part.trimmer,
+              { halves: [], shares: [lowest(part).ohms / part.ohms, 1] });
+          }
+          trimmers.get(part.trimmer).halves.push([part, as]);
+        } else if (as) {
           better.set(part.id, as);
         } else if (mayConduct(part)) {
-          if (diodes.some((diode) => diode !== element && mayConduct(diode)
-            && (lifts(diode, from, to) || lifts(diode, to, from)))) return true;
+          if (turns()) return true;
           tries = each([[[part.id, part.ohms / lowest(part).ohms]], []]);
           if (tries.length > MAX_TRIES) return true;
         }
       }
       let left = MAX_TRIES;
-      //: What is left to ask: a try, and the range of each of those pins.
-      const boxes = tries.map((taken) => [taken, mixed]);
-      for (const [taken, pins] of boxes) {
-        left -= 2 ** pins.length;
+      //: What is left to ask: a try, and the range of each of those pins and of
+      //: each trimmer.
+      const boxes = tries.map((taken) => [taken, [...mixed, ...trimmers.values()]]);
+      for (const [taken, ranges] of boxes) {
+        const pieces = new Map(better);
+        //: What is tried at both ends of its range.
+        const both = [];
+        for (const { ids, halves = [], shares } of ranges) {
+          if (ids) both.push(shares.map((share) => ids.map((one) => [one, 1 / share - 1])));
+          for (const [part, as] of halves) {
+            if (!as) both.push(shares.map((share) => [[part.id, 1 / share]]));
+            else pieces.set(part.id, { ...as, ohms: part.ohms * shares[0],
+                                       offOhms: part.ohms * shares[1] });
+          }
+        }
+        left -= 2 ** both.length;
         if (left < 0) return true;
-        const corners = pins.reduce((of, { ids, shares }) =>
-          each(shares.map((share) => ids.map((one) => [one, 1 / share - 1])), of), [taken]);
-        const solves = corners.map((corner) => solveWith(new Map(corner), better, within));
-        if (solves.some((again) => !again.ok || noMinimum(a, again) || noMinimum(b, again)
-          || (floor ? Math.abs(again.amps[id]) > floor : carries(element, again)))) return true;
-        if (!causes.includes("drops") || diodes.every((diode) =>
-          solves.every(({ on }) => on[diode.id] === solves[0].on[diode.id]))) continue;
-        const most = (high, low) => Math.max(...solves.map(({ volts }) => volts[high]))
-          - Math.min(...solves.map(({ volts }) => volts[low]));
-        const lit = elements.filter((part) => !diodes.includes(part)
-          || most(part.a, part.b) - (better.get(part.id) ?? part).volts > 1e-6);
-        if (!past(most(from, to)) || !inLoop(element, lit)) continue;
-        const [{ ids, shares: [one, two] }, ...rest] = pins;
+        const corners = both.reduce((of, options) => each(options, of), [taken])
+          .map((corner) => new Map(corner));
+        const solves = corners.map((corner) => solveWith(corner, pieces, within));
+        if (solves.some((again) => !again.ok || noMinimum(a, again) || noMinimum(b, again))) return true;
+        const given = solves.findIndex((again) =>
+          (floor ? Math.abs(again.amps[id]) > floor : carries(element, again)));
+        //: The ranges to halve: the trimmers whose halves had to be apart to give
+        //: it, or where none did, all that was tried at both ends.
+        const open = ranges.filter(({ ids, halves = [], shares: [one, two] }) => {
+          if (given < 0) return ids || halves.some(([, as]) => !as);
+          const least = (part, as) => as.kind !== "diode" || solves[given].on[part.id];
+          return new Set(halves.map(([part, as]) => (as ? 1 / (least(part, as) ? one : two)
+            : corners[given].get(part.id)))).size > 1;
+        });
+        if (given >= 0) {
+          if (!open.length) return true;
+        } else {
+          const halved = open.some(({ halves }) => halves);
+          if ((!causes.includes("drops") && !halved) || diodes.every((diode) =>
+            solves.every(({ on }) => on[diode.id] === solves[0].on[diode.id]))) continue;
+          const most = (high, low) => Math.max(...solves.map(({ volts }) => volts[high]))
+            - Math.min(...solves.map(({ volts }) => volts[low]));
+          const lit = elements.filter((part) => !diodes.includes(part)
+            || most(part.a, part.b) - (better.get(part.id) ?? part).volts > 1e-6);
+          if (halved ? !turns()
+            : !past(most(from, to)) || !inLoop(element, lit)) continue;
+        }
+        const width = ({ shares: [one, two] }) => two - one;
+        const widest = open.reduce((most, range) => (width(range) > width(most) ? range : most));
+        const [one, two] = widest.shares;
         const half = (one + two) / 2;
         boxes.push(...[[one, half], [half, two]].map((shares) =>
-          [taken, [...rest, { ids, shares }]]));
+          [taken, ranges.map((range) => (range === widest ? { ...range, shares } : range))]));
       }
       return false;
     });
```

**Note 2026-12-26:** No blocker MOI can check, per MOI's blocked sweep: MOI cannot tell what it waits on: The ticket names no ticket, date, commit, file, or owner step it waits on. It mentions OH-568 and OH-569 only as the origin of the bug and the code it fails on. The text is cut off at "[…]" before its closing notes, and the rest is a code diff, so any later note that names a wait is not visible. The sweep rechecks it on 2027-01-02; a note naming what it waits on (a ticket, an owner decision or an outside dependency) is read before then, and if its rechecks find no change it goes to the owner to close.

**Note 2027-01-02:** No blocker MOI can check, per MOI's blocked sweep: MOI cannot tell what it waits on: The ticket names no ticket, date, commit, file, step or decision it waits on. It refers to OH-568 and OH-569 only as context, and its 'done when' is a test that fails on OH-568's code, not a wait. The text is cut off at '[…]' and its notes section is not visible, so the latest notes that would say w. The sweep rechecks it on 2027-01-09; a note naming what it waits on (a ticket, an owner decision or an outside dependency) is read before then, and if its rechecks find no change it goes to the owner to close.
