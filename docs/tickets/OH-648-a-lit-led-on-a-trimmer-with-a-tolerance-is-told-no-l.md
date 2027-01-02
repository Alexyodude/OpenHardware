---
id: OH-648
title: A lit LED on a trimmer with a tolerance is told no least current
status: blocked
priority: P2
owner: worker/oh-648
created: '2026-12-25'
---

Found while fixing OH-625. It is not a wrong "off" or a wrong figure: a part that is lit is left without the least current it can be given.

The bench is an Uno with pin 12 high, a trimmer from 12 to GND with its wiper on an LED to GND. With a trimmer of 1000 ohm that may be off by 20% (800 to 1200), the LED is told "conducting, but another pin or part could leave it less than was solved, so no current is claimed". Solved with a trimmer of exactly 800, 1000 or 1200 ohm it is told at least 0.75, 0.70 and 0.64 mA. The same goes for 400 to 600 ohm (0.52, 0.69 and 0.75 mA) and for 450 to 550 (0.63, 0.69 and 0.73).

The cause is `leastAmps` in webui/static/circuit.js. It asks `helping` about every resistance by itself, so it takes a trimmer's two halves as if one could be at the top of the band while the other is at the bottom. A trimmer's halves are off by the same part of its value. With the upper half at the most and the lower at the least, the wiper is further down than any real trimmer puts it, and too little is left to light the LED.

What to change: ask `leastAmps` about the two halves together, as OH-625 has `mayCarry` do. One solve with the halves apart is still the quick answer where it gives a current. Only where it gives none is the band to be halved, and the least of the pieces told. The figure has to stay a lower bound, so a piece is told by its worst corner and not by a value in the middle: the last two trimmers above have their least at the bottom of the band and the first at the top.

Done when the bench above is told a least current in a test in tests/webui/test_circuit.py that fails without the fix; that figure is no more than what the LED gets at any value in the band; random benches with trimmers, held to a second solver, show no figure above the least that solver finds; and `analyse` is timed before and after. Take it after OH-625, whose `trimmer` mark on the two halves it can use. Files it needs: webui/static/circuit.js, which OH-161 claims, and tests/webui/test_circuit.py, which OH-536 claims. So touches is empty and this waits for them.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/circuit.js is still claimed by OH-161 and tests/webui/test_circuit.py by OH-536, so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-625's commit, which waits for the same files. Tickets are worked with `tools/tickets.py`; the milestones are written by hand, because it has no command for them.

## Milestones

- [x] 1. A test in tests/webui/test_circuit.py is told a least current for the LED on each of the three trimmers above, and fails without the fix.
- [x] 2. The same test finds that each figure is no more than what the LED gets with the trimmer at any of many exact values across its band.
- [x] 3. Random benches with trimmers, held to a second solver, show no figure above the least that solver finds, and the figures regained are counted.
- [x] 4. `analyse` is timed before and after on the ordinary benches and on the worst of the random ones, and the times are written here.
- [x] 5. The whole of tests/webui passes over the queued patches, or fails only where that fails without this change.
- [x] 6. An opus reviewer who did not write it approves the change.

## Where it stands, 2026-12-26

**The fix is written, tested and reviewed, and is not on master.** It is the patch below, and it goes on after OH-627's, which goes on after OH-625's. OH-161 claims webui/static/circuit.js and OH-536 claims tests/webui/test_circuit.py, so this ticket is `blocked` and claims nothing.

### What it does

- **The ticket's bench** is told a least current on all three trimmers:

  | Trimmer | Before | After | The least at any value in the band |
  |---|---|---|---|
  | 800 to 1200 ohm | none | 0.501 mA | 0.646 mA |
  | 400 to 600 ohm | none | 0.502 mA | 0.523 mA |
  | 450 to 550 ohm | none | 0.513 mA | 0.632 mA |

- **The rule:** one solve with a trimmer's halves at opposite ends of its band is still the first try, and settles most benches. Only where it leaves too little is the band halved, until every piece leaves enough. The least of the pieces is told.
- **The figure is a lower bound,** because each piece is solved with the halves as far apart as that piece lets them be.
- **Nothing is told** where the trimmer at one end of its band leaves too little, as with 9 to 11 kohm on this bench, or where the pieces run out. `MAX_PIECES` is 128.
- **Only a trimmer that moves an end of the part, and whose halves the failing solve took at different ends,** is halved. Halving another would change nothing, so one elsewhere on the board, one that only loads the same pin, or one used as two wires with its wiper on GND does not use up the pieces.
- **Shared code:** `halfOf`, `inBand` and `inTwo` are now used by both `mayCarry` and `leastAmps`. `mayCarry` answers as it did.

### What was run

- **The new test,** `test_a_least_current_is_told_past_a_trimmer_with_a_tolerance`, fails on OH-627's code and passes with the change, on all three branches below. Sixteen small changes to the new code were tried against it. It catches fifteen; the other only takes out a shortcut and changes no answer.
- **All of tests/webui** passes on `oh-648-owner`. Over OH-471, and over OH-471 and OH-520, three tests fail, and the same three fail there without this change: two in test_bench_board_change.py and one in test_bench_drive.py. Tests that need cores or sketch builds that are not on this machine skipped.
- **The checkers** for licences, deltas, banned symbols, board claims and ticket claims pass. Layering, board contract and part schemas skip here, since there is no PICSimLab source on this machine.
- **Not tried:** a browser. Nothing on the page changes but what the verdict says.

### Random benches held to a second solver

6,000 benches of each kind over OH-627 with each of two seeds, and 4,000 of each over OH-471 and OH-520. The second solver is written apart from circuit.js and searches the trimmers' bands for the least current.

| Random benches | Parts newly told a figure, over OH-627 | Over OH-471 and OH-520 |
|---|---|---|
| an LED off a wiper with loads | 175 and 193 | 145 |
| an LED between two wipers | 54 and 50 | 28 |
| trimmers, LEDs, resistors and pins anywhere | 24 and 29 | 17 |

No figure was above the least the second solver found, before or after. No part lost a figure and no other verdict changed. A regained figure is about 0.8 of the true least on average.

### Time for `analyse`

Median ms, before and after, taken in turns while other work ran on the machine.

| Bench | Before | After |
|---|---|---|
| an LED and a resistor | 0.03 | 0.03 |
| the ticket's, a trimmer with no tolerance | 0.03 | 0.03 |
| 800 to 1200 ohm | 0.05 | 0.12 |
| 400 to 600 ohm | 0.04 | 0.22 |
| 450 to 550 ohm | 0.04 | 0.09 |
| 300 to 600 ohm, where none is told | 0.03 | 0.04 |
| 12,000 random benches with trimmers, on average | 0.241 | 0.231 |
| the slowest random bench after the change | 4.1 | 4.0 |
| the random bench it adds most to | 0.5 | 2.3 |

Over OH-471 and OH-520 the three trimmers take 0.21, 0.43 and 0.16 ms, 4,000 random benches take 0.33 ms on average before and 0.32 after, and the most added to one of them is 1.5 ms (0.8 to 2.3).

### Review

An independent reviewer read it four times.

- **First, rejected:** a trimmer elsewhere on the board used up the pieces, so the LED was told nothing.
- **Second, approved,** with one finding of medium weight: a second trimmer on the LED's own pin still did that.
- **Third, rejected:** the change for that had dropped an older check, so a trimmer used as two wires with its wiper on GND did it instead.
- **Fourth, approved:** both checks now stand together, and the test holds all three benches. The reviewer's own search of about 171,000 random benches over the three branches found no figure above the least and none lost. It uses circuit.js's own solver, so it adds to the second solver above and does not replace it.

One unused default was taken out after that, and the reviewer confirmed it.

### What it does not settle

- **The figure may be well under the real least.** The halving stops as soon as every piece leaves more than 0.5 mA, so what is told is often just above that. It is true, but it is not the closest figure there is. Getting nearer would cost more solves on every such bench.
- **Two LEDs on two trimmers from the same pin** are told "too little current at its datasheet's worst case" with exact trimmers as well. That is the pin's own sag and not this defect.

### Over the other waiting patches

- **OH-471** conflicted in `leastAmps`, because it solves at both of the pull-ups' figures and has a lower floor. Both now happen for each piece. The branches below hold the result.
- **OH-627** comes first, as its worker and this one agreed. All the branches below stand on its branches. It lets a plain resistance be a range of its own in `mayCarry`, so `halfOf` takes one too.

### To land it

1. Land OH-625 and what it waits for, then OH-627, by the steps in their tickets.
2. Check that OH-161 no longer claims webui/static/circuit.js and OH-536 no longer claims tests/webui/test_circuit.py, then `python tools/tickets.py set OH-648 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
3. Cherry-pick the last commit of the local branch that fits what has landed:

   | Landed before it | Local branch | Commit |
   |---|---|---|
   | OH-625 and OH-627, without OH-471 | `oh-648-owner` | d906ced7 |
   | and OH-471 | `oh-648-over-471` | 2c461687 |
   | and OH-471 and OH-520 | `oh-648-over-520-over-471` | d77f3c95 |

   Without OH-471, `git apply --3way` of the patch below does as well.
4. Build the cores (`python tools/build_core.py`), then run the suites and `python tools/checkall.py`.

**Note 2026-12-26:** Written, tested and reviewed, and blocked. It waits for OH-625 and OH-627, and for what those wait for, to be on master; for OH-161, which claims webui/static/circuit.js; and for OH-536, which claims tests/webui/test_circuit.py. Those are the only two files it changes. Local branches: `oh-648-owner` d906ced7, `oh-648-over-471` 2c461687, `oh-648-over-520-over-471` d77f3c95.

## The patch

Against webui/static/circuit.js and tests/webui/test_circuit.py with OH-627's patch applied (local commit 9e73d34e, `oh-627-owner`).

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 4dd28b2b..edb55612 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -3235,6 +3235,89 @@ def test_a_trimmers_halves_are_off_by_the_same_part_of_its_value(tmp_path):
     assert got["inner"] == ["off", "lit", "off"]
 
 
+def test_a_least_current_is_told_past_a_trimmer_with_a_tolerance(tmp_path):
+    """**A trimmer's halves are off by the same part of its value, so an LED on
+    its wiper keeps a least current** (OH-648). From an Uno's high pin to GND
+    through a trimmer of 800 to 1,200 ohm, the LED gets 0.64 mA or more whatever
+    the value, and was told that no current is claimed: the half at the pin was
+    taken at the top of its band and the other at the bottom.
+
+    What is told is held to the LED's current at values all through the band,
+    each solved as a trimmer of no tolerance: never more than the least of them.
+    The least is at the top of 800 to 1,200 and at the bottom of the other two.
+    An LED from 5V down to the wiper is told one too (`above`).
+    With two trimmers (`two`) every pair of values is asked, and with two on both
+    sides of an LED (`own`) one trimmer's own current is.
+
+    A trimmer that cannot move the LED takes nothing from it: with others beside
+    it on the board (`beside`), one of them used as two wires with its wiper on
+    GND, it is told the same. Nor does one of 90 to 110 kohm at the pin (`loaded`)
+    leave it without a figure.
+
+    None is told where a value in the band leaves too little to light it, as 300
+    ohm does in a band of 300 to 600, though 600 lights it."""
+    got = run(tmp_path, """
+        const pot = (most, least = most) => ({...POT, model: {...POT.model, ohms: most, ohmsLow: least}});
+        const led = {...LED, model: {...LED.model,
+          forwardVolts: 2.2, forwardVoltsLow: 1.8, seriesOhms: 30, seriesOhmsLow: 10}};
+        const ask = (rows) => analyse({supply: UNO,
+          pads: [["12", "high"], ["5V"], ["GND"]].map(([name, state = "unknown"]) => ({name, state})),
+          parts: rows.map(([part]) => part),
+          wires: rows.flatMap(([part, ...ends], index) => ends.map((pad, end) => ({
+            pad, part: index, terminal: part.model.kind === "diode"
+              ? ["anode", "cathode"][end] : part.terminals[end]}))),
+        }).parts;
+        const one = (...band) => ask([[led, "w", "GND"], [pot(...band), "12", "w", "GND"]]);
+        const above = (...band) => ask([[led, "5V", "w"], [pot(...band), "5V", "w", "GND"]]);
+        const two = (first, second) => ask([[led, "w", "GND"], [pot(...first), "12", "w", "GND"],
+          [pot(...second), "5V", "w", "GND"]]);
+        const own = (first, second) => ask([[led, "w", "GND"], [pot(...first), "12", "w", "v"],
+          [pot(...second), "v", "w", "GND"], [{...RESISTOR,
+          model: {kind: "resistor", ohms: 470, ohmsLow: 470}}, "v", "GND"]]);
+        const beside = (...band) => ask([[led, "w", "GND"], [pot(...band), "12", "w", "GND"],
+          [pot(12000, 8000), "5V", "x", "GND"], [led, "y", "GND"], [pot(...band), "5V", "y", "GND"],
+          [pot(12000, 8000), "5V", "GND", "z"]]);
+        const loaded = (band, load) => ask([[led, "w", "GND"], [pot(...band), "12", "w", "GND"],
+          [pot(...load), "12", "x", "GND"]]);
+        const values = (most, least, steps) => Array.from({length: steps + 1},
+          (_, step) => least + (most - least) * step / steps);
+        const told = ({amps, reason}) => [amps, reason];
+        console.log(JSON.stringify({
+          bands: [[1200, 800], [600, 400], [550, 450]].map((band) => ({
+            told: told(one(...band)[0]), beside: told(beside(...band)[0]),
+            exact: values(...band, 100).map((ohms) => one(ohms)[0].amps)})),
+          above: [[1200, 800], [600, 400], [550, 450]].map((band) => ({
+            told: told(above(...band)[0]),
+            exact: values(...band, 20).map((ohms) => above(ohms)[0].amps)})),
+          loaded: [[1200, 800], [600, 400], [550, 450]].map((band) => ({
+            told: told(loaded(band, [110000, 90000])[0]),
+            exact: values(...band, 20).flatMap((first) => values(110000, 90000, 4)
+              .map((second) => loaded([first], [second])[0].amps))})),
+          two: {told: told(two([525, 475], [10500, 9500])[0]),
+            exact: values(525, 475, 20).flatMap((first) => values(10500, 9500, 20)
+              .map((second) => two([first], [second])[0].amps))},
+          own: {told: told(own([5500, 4500], [5500, 4500])[2]),
+            exact: values(5500, 4500, 20).flatMap((first) => values(5500, 4500, 20)
+              .map((second) => own([first], [second])[2].amps))},
+          none: {told: told(one(600, 300)[0]), exact: [300, 600].map((ohms) => one(ohms)[0].amps)},
+        }));
+    """)
+    for case in [*got["bands"], *got["above"], *got["loaded"], got["two"], got["own"]]:
+        amps, reason = case["told"]
+        assert amps is not None, reason
+        digits = 2 if amps < 1e-3 else 1
+        shown = int(amps * 1e3 * 10 ** digits) / 10 ** digits
+        assert reason == f"at least {shown:.{digits}f} mA through it"
+        # 5e-4 is `LIT_AMPS`, under which no current is told.
+        assert 5e-4 < amps <= min(case["exact"])
+    assert [round(min(case["exact"]) * 1e3, 2) for case in got["bands"]] == [0.65, 0.52, 0.63]
+    assert [case["beside"] for case in got["bands"]] == [case["told"] for case in got["bands"]]
+    assert got["none"]["told"] == [
+        None, "conducting, but another pin or part could leave it less than was solved, "
+              "so no current is claimed"]
+    assert got["none"]["exact"][0] is None and got["none"]["exact"][1] > 5e-4
+
+
 def test_an_led_is_off_only_where_no_drop_in_its_band_lights_it(tmp_path):
     """**2.1 V does not light an LED that drops 2.2, and lights one that drops
     1.8** (OH-550). 330 ohm from 5V and 240 to GND leave a node at 2.1 V, and
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index c431f0ca..dbc103d0 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -202,6 +202,11 @@ const LEAKED_AMPS = 1e-7;
 //: band (OH-625, OH-627) that is looked at on its own counts as well.
 const MAX_TRIES = 64;
 
+//: The most pieces of a trimmer's band that are solved for a least current
+//: before none is told (OH-648). More than `MAX_TRIES`: the pieces near an end
+//: that leaves little more than `LIT_AMPS` have to be small.
+const MAX_PIECES = 128;
+
 //: What may give a part the current it was not solved with, the fewest first:
 //: another drive (OH-527), another drop (OH-550), another resistance (OH-568).
 const CAUSES = [["pins"], ["drops"], ["ohms"], ["pins", "drops"], ["pins", "ohms"],
@@ -878,6 +883,29 @@ export function analyse(bench) {
     const turned = { ...lowest(part), kind: "diode", offOhms: part.ohms };
     return helps ? turned : harms ? { ...turned, a: part.b, b: part.a } : part;
   };
+  //: Adds half of a trimmer, and what it is to be solved as, to its trimmer's
+  //: halves. They share a range: the ends of its band, as shares of the top.
+  //: Any other resistance is one half with a range of its own.
+  const halfOf = (trimmers, part, as) => {
+    const key = part.trimmer ?? part.id;
+    if (!trimmers.has(key)) {
+      trimmers.set(key, { halves: [], shares: [lowest(part).ohms / part.ohms, 1] });
+    }
+    trimmers.get(key).halves.push([part, as]);
+  };
+  //: That half with its trimmer in that range alone. The half whose own current
+  //: is asked for is solved as it is, and at the top: more of it carries less.
+  const inBand = (part, as, [least, most]) => ({ ...as,
+    ohms: part.ohms * (as === part ? most : least), offOhms: part.ohms * most });
+  //: Those ranges twice, with each half of the widest one that is `open`.
+  const inTwo = (ranges, open) => {
+    const width = ({ shares: [one, two] }) => two - one;
+    const widest = open.reduce((most, range) => (width(range) > width(most) ? range : most));
+    const [one, two] = widest.shares;
+    const half = (one + two) / 2;
+    return [[one, half], [half, two]].map((shares) =>
+      ranges.map((range) => (range === widest ? { ...range, shares } : range)));
+  };
   //: **What is left from node `a` to node `b` when other pins are stronger**
   //: (OH-500), **other diodes drop less** (OH-515) **and other resistances are
   //: smaller** (OH-529). `amps` was solved with every pin at its datasheet's
@@ -898,6 +926,17 @@ export function analyse(bench) {
   //: diode lowers its anode and raises its cathode, one that is off too: it
   //: may conduct at the bottom of its bands. No node moves further than the
   //: two it joins, so one that shares an end with the part moves that end most.
+  //:
+  //: **A trimmer's two halves are off by the same part of its value** (OH-648),
+  //: and that solve takes them apart. Where it leaves too little, and no minimum
+  //: is known for that alone, the band is halved until every piece of it is left
+  //: with enough, and the least of the pieces is told. Each is solved with the
+  //: halves as far apart as that piece lets them be, so no value in it leaves
+  //: less, and what is told may be well under the least that any value leaves.
+  //: None is known where a piece still has too little when `MAX_PIECES` runs out,
+  //: nor where an end of the band has: that is a real trimmer. Only a trimmer
+  //: that moves an end of the part, and whose halves that solve took at different
+  //: ends, is halved: halving another would change nothing and use up the pieces.
   const over = new Set(elements.filter(({ kind, volts }) =>
     kind === "source" && volts > supply.volts).map(({ a }) => a));
   const beside = elements.flatMap(({ a, b }) =>
@@ -920,17 +959,45 @@ export function analyse(bench) {
       const times = less ? 1e6 : 1e-6;
       taken.set(`pin:${name}`, times).set(`drive:${name}`, times);
     }
+    const trimmers = new Map();
     for (const part of [...diodes, ...resistances]) {
-      if (part.id === own) continue;
-      const as = helping(part, b, a);
+      const as = part.id === own ? part : helping(part, b, a);
       if (!as) return null;
-      if (as !== part) better.set(part.id, as);
+      if (part.id !== own && as === part) continue;
+      if (part.trimmer !== undefined
+          && [part.a, part.b].some((at) => grouped.moves(at, a) || grouped.moves(at, b))) {
+        halfOf(trimmers, part, as);
+      } else if (part.id !== own) better.set(part.id, as);
+    }
+    if (!taken.size && !better.size && !trimmers.size) return amps;
+    //: The solve that left too little.
+    let low;
+    const leastOf = (ranges) => {
+      const again = solveWith(taken, new Map([...better, ...ranges.flatMap(({ halves, shares }) =>
+        halves.map(([part, as]) => [part.id, inBand(part, as, shares)]))]));
+      if (again.ok && !noMinimum(a, again) && !noMinimum(b, again)) {
+        const least = read(again);
+        if (least > LIT_AMPS) return least;
+      }
+      low = again;
+      return null;
+    };
+    let least = Infinity;
+    const boxes = [[...trimmers.values()]];
+    for (const ranges of boxes) {
+      const left = leastOf(ranges);
+      if (left !== null) {
+        least = Math.min(least, left);
+        continue;
+      }
+      const open = ranges.filter(({ halves }) =>
+        new Set(halves.map(([{ id }]) => Boolean(low.on?.[id]))).size > 1);
+      if (!open.length || boxes.length + 2 > MAX_PIECES) return null;
+      if (boxes.length === 1 && [0, 1].some((end) => leastOf(ranges.map((range) =>
+        ({ ...range, shares: [range.shares[end], range.shares[end]] }))) === null)) return null;
+      boxes.push(...inTwo(ranges, open));
     }
-    if (!taken.size && !better.size) return amps;
-    const again = solveWith(taken, better);
-    if (!again.ok || noMinimum(a, again) || noMinimum(b, again)) return null;
-    const least = read(again);
-    return least > LIT_AMPS ? least : null;
+    return least;
   };
   //: What `mayCarry` tries: each driven pin, and how many times stronger than
   //: what was solved the strongest and the weakest drive allowed it may be.
@@ -1123,9 +1190,8 @@ export function analyse(bench) {
       const turns = () => diodes.some((diode) => diode !== element && mayConduct(diode)
         && (lifts(diode, from, to) || lifts(diode, to, from)));
       const better = new Map();
-      //: The halves of each trimmer with what `helping` says of them, and the
-      //: ends of its band as shares of the top. A resistance between two nodes
-      //: that both move is one of these with one half.
+      //: The halves of each trimmer with what `helping` says of them. A resistance
+      //: between two nodes that both move is one of these with one half.
       const trimmers = new Map();
       for (const part of [...(causes.includes("drops") ? diodes : []),
                           ...(causes.includes("ohms") ? varying(within) : [])]) {
@@ -1142,9 +1208,7 @@ export function analyse(bench) {
           join(!sure ? part.id : part.a === rail ? part.b : part.a, volts > 0, [part.id], shares,
                (share) => 1 / share);
         } else if (part.kind !== "diode") {
-          const key = part.trimmer ?? part.id;
-          if (!trimmers.has(key)) trimmers.set(key, { halves: [], shares });
-          trimmers.get(key).halves.push([part, as]);
+          halfOf(trimmers, part, as);
         } else if (mayConduct(part)) {
           return true;
         }
@@ -1164,8 +1228,7 @@ export function analyse(bench) {
           }
           for (const [part, as] of halves) {
             if (!as) both.push(shares.map((share) => [[part.id, 1 / share]]));
-            else pieces.set(part.id, { ...as, ohms: part.ohms * shares[0],
-                                       offOhms: part.ohms * shares[1] });
+            else pieces.set(part.id, inBand(part, as, shares));
           }
         }
         left -= 2 ** both.length;
@@ -1198,12 +1261,7 @@ export function analyse(bench) {
             || most(part.a, part.b) - (better.get(part.id) ?? part).volts > 1e-6);
           if (!turns() || (!halved && (!past(most(from, to)) || !inLoop(element, lit)))) continue;
         }
-        const width = ({ shares: [one, two] }) => two - one;
-        const widest = open.reduce((most, range) => (width(range) > width(most) ? range : most));
-        const [one, two] = widest.shares;
-        const half = (one + two) / 2;
-        boxes.push(...[[one, half], [half, two]].map((shares) =>
-          [taken, ranges.map((range) => (range === widest ? { ...range, shares } : range))]));
+        boxes.push(...inTwo(ranges, open).map((half) => [taken, half]));
       }
       return false;
     });
```

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-625 to be done, OH-161 to stop claiming webui/static/circuit.js, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-625 to be done, OH-161 to stop claiming webui/static/circuit.js, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
