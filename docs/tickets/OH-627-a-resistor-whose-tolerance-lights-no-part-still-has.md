---
id: OH-627
title: A resistor whose tolerance lights no part still has the part told that another
  value may
status: blocked
priority: P2
owner: worker/oh-627
created: '2026-12-25'
---

Found by OH-623's reviewer, and run again for this ticket. It is not a wrong "off" but the opposite: a part that is off is told only that a current may be possible.

The bench is the first of `test_a_part_is_off_where_no_strength_of_a_pin_that_does_both_lights_it`, on an Uno: pin 12 high, an LED from p to q and another from 12 to q, 47 ohm from 12 to p, 47 from 12 to GND, 47 from 5V to p, 47 from p to GND, 150 from 5V to q and 47 from q to GND. OH-623's code tells the LED from p to q "off". Give the 47 ohm from 12 to GND a tolerance of only 0.1% and it is told that "another value in that tolerance may light it". No value was found that does: with 5% on that resistor, none of 504 solves over its range and the pin's lit the LED, and with 5% on all six, none of 1,536 at the ends of their bands did.

The page's 220 ohm resistor has a tolerance (209 to 231), so on a real bench of this kind the "off" that OH-623 gives back is mostly not given. With 5% on every resistor, each of the three sizes in that test is told "may", with the LED alone and with a resistor in its row.

The cause is OH-568's rule in `mayCarry` in webui/static/circuit.js: where a resistance both helps and harms and another diode may conduct, a current is said to be possible at once. OH-623 settles the same question for a pin's strength, by halving its range and bounding the voltage over each piece. The voltages move one way with a resistance as well, so the same bound should hold; nobody has tried it.

What to change: ask about such a resistance as `mixed` asks about such a pin, within the same `MAX_TRIES`. A bench can have many resistances that do both, and each doubles the ends of a piece, so the tries run out sooner than for pins: measure how many answers that leaves. A trimmer's two halves do not vary by themselves, which is OH-625.

Done when the bench above, with 5% on every resistor, is told "off" in a test in tests/webui/test_circuit.py that fails on OH-623's code; a bench where a value between the band's ends lights the LED is still told that it may; random benches with a tolerance on every resistor, held to a second solver, give no false "off", with the needless answers counted before and after; and `analyse` is timed before and after. Take it after OH-623. Files it needs: webui/static/circuit.js, which OH-161 claims, and tests/webui/test_circuit.py, which OH-536 claims. So touches is empty and this waits for them.

**Note 2026-12-25:** Skipped by a batch of small tickets, unchanged: the fix is in webui/static/circuit.js, which OH-161 (in-progress) claims, with its test in tests/webui/test_circuit.py, which OH-536 (in-progress) claims. It also follows OH-623, which is blocked and not on master (mayCarry has no MAX_TRIES there yet).

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. OH-161 still claims webui/static/circuit.js and OH-536 tests/webui/test_circuit.py, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files. OH-625 changes the same function at the same time; its worker and this one agreed that OH-625's commit goes underneath and this one on top. `tools/tickets/tickets.mjs` is not in this repository, so `tools/tickets.py` is used and the milestones are kept by hand.

## Milestones

- [x] A test in tests/webui/test_circuit.py has the bench above told "off", with the LED alone and with a resistor in its row, at every size and tolerance asked where no allowed value lights the LED: 5% for the first size, 1% for the second, 0.1% for the third. Where one does, it is told that it may. It fails on OH-623's code and on OH-625's. (This milestone first asked for "off" at 5% for all three sizes. Measured, values inside 5% light the LED on the second and the third, so "may" is right there; the table is below)
- [x] A test has a bench where a value of a resistor between the ends of its band lights the LED and neither end does, and the LED is still told that another value may light it
- [x] Random benches with a tolerance on every resistor, held to a second solver, give no false "off", with the needless answers counted before and after
- [x] The time `analyse` takes is measured before and after
- [x] All of tests/webui passes with the change, or fails only where its base does
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while its files are claimed, the patch in this ticket applies after the patches it stands on and its tests pass from it

## Where it stands, 2026-12-25

**The fix is written, tested and reviewed, and is not on master.** It is the patch below, and it goes on after OH-625's patch. OH-161 claims webui/static/circuit.js and OH-536 claims tests/webui/test_circuit.py, so this ticket is `blocked` and claims nothing.

### What it does

- **The ticket's bench** is "off" with 5% on every resistor, with the LED alone and with a resistor in its row.
- **At 5% the other two sizes stay at "may", because that is right.** This ticket said all three should be "off". Values inside the band light the LED there. The most voltage any allowed values put across the open LED, which lights above 1.8 V:

  | Tolerance on every resistor | First size | Second | Third |
  |---|---|---|---|
  | 0% | 1.6023 | 1.7672 | 1.7921 |
  | 1% | 1.6341 | 1.7899 | **1.8084** |
  | 5% | 1.7507 | **1.8790** | **1.8632** |
  | 10% | **1.8965** | **2.0018** | **1.9251** |

  So the test asks for "off" at 5% for the first size, at 1% for the second and at 0.1% for the third. It also sets the exact values that light the others and sees them lit.
- **Resistors and pins at one node share one range.** What joins a node to a rail can only raise or lower that node, so all of them are tried together at the two ends: 6 resistors at 2 nodes cost 4 solves and not 64. OH-623's halving and its bound on the voltage then work as they do for a pin.
- **A resistor between two nodes that both move** is asked about as a trimmer with one half, since it may raise one node and lower the other.
- **What is in a row with the LED** carries the LED's current, so it is taken at the bottom of its band and not asked about.
- **The limit is `MAX_TRIES`,** the 64 solves there were before. Where it runs out, a current is said to be possible, as before.

### What was run

- **The new tests** fail on OH-623's code and on OH-625's, and pass with the change on all three branches below. 34 small changes to the new code were tried against them, and they catch all but one. That one gives "off" two or three times more in tens of thousands of benches, never wrongly; the code keeps the careful side.
- **tests/webui/test_circuit.py** passes on the three branches.
- **All of tests/webui**, with the cores, the built site, the board models and the compilers in place: the same 25 tests fail with the change as without it. They compare compiled firmware, and this machine's toolchains differ. The change's own tests are the only others that differ.
- **The checkers** for licences, deltas, banned symbols, board claims and ticket claims pass. Layering, board contract and part schemas skip here, since there is no PICSimLab source on this machine.
- **`analyse` on 1,500 random benches, in ms, two runs each:**

  | | Before | After |
  |---|---|---|
  | no tolerance, average | 1.53, 1.44 | 1.38, 1.40 |
  | 5% on every resistor, average | 1.47, 1.43 | 1.65, 1.65 |
  | 5%, slowest | 13.6, 10.9 | 13.8, 18.6 |
  | a ladder of 60 LEDs, 5% | 214, 214 | 204, 204 |

- **What got slower the most** is a ladder of 12 LEDs with 5% on 24 resistors, which takes 144 ms at worst; without the change the worst was 11 ms. LED matrices, charlieplexed LEDs and meshes take at most 5 ms more at the median.
- **An opus reviewer who did not write the change approved it.** It wrote its own solver and tried about 680,000 random benches over the three branches: no false "off". It checked the 5% table on its own, and broke 15 rules of the change one at a time; each broke a test. It asked for two comments to be put right, which is done. About 1 of its benches in 20,000 went from "off" back to a needless "may", where the tries run out, against more than 1,000 the other way for each of those.
- **What it did not try:** more than 16 parts or 5 LEDs on one bench, two input pins on one bench, or the new tests on the two OH-625 branches over OH-471.
- **Not tried:** a real board. The site built from these pages passes its browser tests, 11 of 13; the other two skip, since that build carries no board models.

### Needless answers, before and after

Parts told "may" on eight kinds of random benches. Each bench has one tolerance on every resistor: 0.1%, 1%, 5% or 10%. "Needless" is a sample of what is left, for which a second solver found no strength, drop or value that lights the part. It searches at random, so some may be right.

| Benches | "may" before | "may" after | Needless in a sample of what is left |
|---|---|---|---|
| parts anywhere, many | 750 | 596 | 11 of 26 |
| this ticket's bench, other values | 6,137 | 5,507 | 11 of 267 |
| the same, with a 5 V rail above the pins' 3.3 V | 1,537 | 514 | 18 of 28 |
| a row beside resistors and LEDs at random | 3,397 | 2,241 | 20 of 136 |
| a resistor in the LED's row | 1,388 | 922 | 3 of 46 |
| the same, with a buzzer that has no model | 797 | 576 | 1 of 29 |
| the same on a C3, whose strengths are typical ones | 7,672 | 7,057 | 18 of 391 |
| parts anywhere, fewer | 1,551 | 1,219 | 7 of 68 |

A solver that shares no code with circuit.js, on benches with trimmers, counted needless answers of 1,234 before and 515 after (anything), 1,935 and 1,214 (bridges), 263 and 130 (dividers), 1,001 and 566 (exact resistors). No part told "off" was found lit in any run. Six parts in the bridges went from a right "off" back to "may"; none did on the eight kinds above.

### What it does not settle

- **An LED that both helps and harms** another, and may turn on, still brings the "may" at once.
- **A resistor joining two moving nodes** has only the halving to settle it, so those are most of the needless answers left.

### Over the other waiting patches

- **OH-471 and OH-520** needed the change fitted: with them, a row also stops at a pad's pull-up, which may be stronger than what it is solved at. Without that, 282 parts were wrongly told "off" in random benches; with it, none. The branches below hold it, with a bench for it.
- **OH-518, OH-546** and master merge with no conflict.
- **OH-521** conflicts in the same three files as it does with OH-625.
- **OH-648** goes on top of this. It changes `leastAmps` and not `mayCarry`.

### To land it

1. Land OH-625 and what it waits for, by the steps in its ticket.
2. Check that OH-161 no longer claims webui/static/circuit.js and OH-536 no longer claims tests/webui/test_circuit.py, then `python tools/tickets.py set OH-627 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
3. Cherry-pick the last commit of the local branch that fits what has landed:

   | Landed before it | Local branch | Commit |
   |---|---|---|
   | OH-625, without OH-471 | `oh-627-owner` | 9e73d34e |
   | and OH-471 | `oh-627-over-471` | ce53c6f0 |
   | and OH-471 and OH-520 | `oh-627-over-520-over-471` | 512b399d |

   Without OH-471, `git apply --3way` of the patch below does as well.
4. Build the cores (`python tools/build_core.py`), then run the suites and `python tools/checkall.py`.

**Note 2026-12-25:** Written, tested and reviewed, and blocked. It waits for OH-625, and for what that waits for, to be on master; for OH-161, which claims webui/static/circuit.js; and for OH-536, which claims tests/webui/test_circuit.py. Those are the only two files it changes. Local branches: `oh-627-owner` 9e73d34e, `oh-627-over-471` ce53c6f0, `oh-627-over-520-over-471` 512b399d. OH-648 goes on top of it.

## The patch

Against webui/static/circuit.js and tests/webui/test_circuit.py with OH-625's patch applied (local commit f279a740).

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index d1ac21cf..4dd28b2b 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -3019,6 +3019,156 @@ def test_a_part_is_off_where_no_strength_of_a_pin_that_does_both_lights_it(tmp_p
     assert got["real"] == [[False, True, False]] * 2
 
 
+def test_an_led_is_off_where_no_tolerance_on_any_resistor_lights_it(tmp_path):
+    """**A resistor that both helps and harms does not by itself make a current
+    possible** (OH-627). These are the benches of the test above with a
+    tolerance on every resistor. One of 0.1% on the 47 ohm from pin 12 to GND was
+    enough for the LED between the two legs to be told that another value may
+    light it: that resistor holds both legs down, and the second LED may conduct.
+
+    No value in the band does (`off`), at 5% for the first sizes, 1% for the second
+    and 0.1% for the third. A resistor in the LED's row changes nothing, because
+    what is in a row carries one current. At 5% the second and third do light,
+    and the first at 10% (`real`), so those are still told that they may.
+
+    Nor do the ends of a band settle it. A resistor between two nodes that both
+    move lights an LED at 211 ohm and at neither end of its band (`between`):
+    from 2,000 ohm down it raises one of them, until a second LED holds that one
+    and it only lowers the other."""
+    got = run(tmp_path, """
+        const ohms = (value, part = 0) => ({...RESISTOR, model: {kind: "resistor",
+          ohms: value * (1 + part), ohmsLow: value * (1 - part)}});
+        const drop = (forwardVolts, seriesOhms) => ({...LED, model: {...LED.model,
+          forwardVolts, forwardVoltsLow: forwardVolts, seriesOhms, seriesOhmsLow: seriesOhms}});
+        const pads = [{name: "12", state: "high"},
+          ...["5V", "3V3", "GND"].map((name) => ({name, state: "unknown"}))];
+        const ask = (rows, supply) => analyse({supply: {...UNO, ...supply}, pads,
+          parts: rows.map(([part]) => part),
+          wires: rows.flatMap(([part, ...ends], index) => ends.map((pad, end) => ({
+            pad, part: index, terminal: part.model.kind === "diode"
+              ? ["anode", "cathode"][end] : part.terminals[end]}))),
+        }).parts;
+        const bench = (first, other, values) => [...first, [other, "12", "q"],
+          ...["12 p", "12 GND", "5V p", "p GND", "5V q", "q GND"].map((ends, at) =>
+            [values[at], ...ends.split(" ")])];
+        const rows = (led, part) => [[[led, "p", "q"]], [[ohms(10, part), "p", "x"], [led, "x", "q"]]];
+        const sizes = [[47, 47, 47, 47, 150, 47], [47, 47, 100, 100, 150, 47],
+          [47, 47, 330, 150, 1000, 150]];
+        const say = ([size, part]) => rows(LED, part).map((first) =>
+          ask(bench(first, LED, sizes[size].map((value) => ohms(value, part)))).slice(0, first.length));
+        // One value of each, the pin at one strength and each LED at one drop.
+        const most = ([size, part], sourceOhms) => rows(drop(1.8, 10), 0).map((first) =>
+          ask(bench(first, drop(2.2, 30), sizes[size].map((value, at) =>
+            ohms(value * (1 + [-part, part][+[1, 3, 4].includes(at)])))), {sourceOhms})[first.length - 1]);
+        const between = (one) => ask([[drop(2.1, 20), "p", "GND"], [drop(2.1, 20), "r", "GND"],
+          [one, "s", "r"], [ohms(100), "5V", "s"], [ohms(680), "r", "GND"],
+          [ohms(1500), "s", "p"], [ohms(470), "r", "p"], [ohms(2200), "p", "GND"]])[0];
+        const may = [[1, 0.05], [2, 0.05], [0, 0.1]];
+        console.log(JSON.stringify({
+          off: [[0, 0.001], [0, 0.05], [1, 0.01], [2, 0.001]].map(say).flat(2)
+            .map(({drive}) => drive),
+          may: may.map(say).flat(2).map(({drive, reason}) => [drive, / may /.test(reason)]),
+          real: may.map((which, at) => most(which, [8, 30, 16][at]).map(({drive}) => drive)),
+          between: [between({...RESISTOR, model: {kind: "resistor", ohms: 2000, ohmsLow: 100}}),
+            ...[2000, 211, 100].map((value) => between(ohms(value)))].map(({drive}) => drive),
+        }));
+    """)
+    assert got["off"] == ["off"] * 12
+    assert got["may"] == [["unanswerable", True]] * 9
+    assert got["real"] == [["lit", "lit"]] * 3
+    assert got["between"] == ["unanswerable", "off", "lit", "off"]
+
+
+def test_a_tolerance_that_lights_an_led_by_way_of_another_node_is_still_told(tmp_path):
+    """**A resistor is only said to light nothing where every value it may have was
+    counted** (OH-627). Each bench of `may` has values in its bands that light its
+    first LED (`lit` is that LED at them), and each was told "off" with one part of
+    the rule left out:
+
+    - `ways`: which end of its band raises the node a resistor is at;
+    - `between`: that a rail between GND and the highest one may pull either way;
+    - `above`: that a pin near a rail above its supply has a range of its own, and
+      is not one with a resistor at its node;
+    - `joined`: that a resistor between two nodes that both move is asked about at
+      all, and between the ends of its band where an LED turns;
+    - `apart`: that two of those are not one;
+    - `pin`: that a row stops at a pin, which may be stronger than it is stated;
+    - `top`: that pins may be above every rail the board has a pad for.
+
+    The benches of `off` have no such values, and each was told that it may. The
+    first two are about a resistor: one whose only way on is an LED back to the pin
+    that feeds it, and one in a row with an LED, whose drop is the row's too. The
+    third has 10,000 ohm from 5V to a high pin, and 5V pulls no way but up."""
+    got = run(tmp_path, """
+        const drop = (forwardVolts, seriesOhms) => ({...LED, model: {...LED.model,
+          forwardVolts, forwardVoltsLow: forwardVolts, seriesOhms, seriesOhmsLow: seriesOhms}});
+        // "LED p q" is an LED from p to q, and "25-70 p q" a resistor of 25 to 70 ohm.
+        // `real` gives each resistor one value, and each LED one drop.
+        const ask = ({volts = 5, typical, pins, rows}, real, ohms = {}) => {
+          const of = (what, at) => {
+            if (what === "LED") return !real ? LED : at ? drop(2.2, 10) : drop(1.8, 10);
+            const [least, most = least] = real ? [real[at]] : what.split("-");
+            return {...RESISTOR, model: {kind: "resistor", ohms: +most, ohmsLow: +least}};
+          };
+          const cut = rows.map((row) => row.split(" "));
+          let at = 0;
+          return analyse({supply: {...UNO, volts, typical, ...ohms},
+            pads: [...new Set(cut.flatMap(([, ...ends]) => ends))]
+              .filter((name) => pins[name] || /V|GND/.test(name))
+              .map((name) => ({name, state: pins[name] ?? "unknown"})),
+            parts: cut.map(([what], index) => of(what, what === "LED" ? index : at++)),
+            wires: cut.flatMap(([what, ...ends], index) => ends.map((pad, end) => ({
+              pad, part: index, terminal: what === "LED" ? ["anode", "cathode"][end]
+                                                         : RESISTOR.terminals[end]}))),
+          }).parts[0];
+        };
+        const pins = {12: "high", 13: "low"};
+        const may = {
+          ways: [{pins, rows: ["LED p q", "LED 12 q", "1100-3300 12 p", "110-330 12 GND",
+            "75-225 5V p", "50-150 p GND", "110-330 5V q", "110-330 q 13"]},
+            [1100, 110, 75, 150, 330, 110], {sourceOhms: 40}],
+          between: [{volts: 3.3, pins, rows: ["LED 12 q", "LED p q", "LED q GND",
+            "5-90 p 3V3", "15-285 p 5V", "22-420 12 p"]}, [90, 15, 22],
+            {sourceOhms: 40}],
+          above: [{volts: 3.3, typical: true, pins, rows: ["LED x q", "LED 12 q",
+            "100-1900 p x", "2-40 12 p", "470-9000 12 GND", "1000-19000 5V p",
+            "10-190 5V q", "100-1900 q 13"]}, [100, 40, 9000, 1000, 190, 100], {sourceOhms: 1e6}],
+          joined: [{pins, rows: ["LED 3V3 q", "LED 12 q", "22-420 p GND", "15-285 12 p",
+            "33-630 q 3V3", "100-1900 p q"]}, [22, 42, 630, 100], {sourceOhms: 40}],
+          apart: [{pins: {2: "high", 3: "low", 4: "high"}, rows: ["LED 2 u", "LED w 5V",
+            "900-1100 4 v", "20-24 w u", "900-1100 v w", "900-1100 3 v", "4200-5200 2 v"]},
+            [1100, 20, 900, 900, 5200]],
+          pin: [{typical: true, pins, rows: ["LED p 13", "45-50 12 p", "9-11 12 GND"]}, [45, 11],
+            {sourceOhms: 5}],
+          top: [{pins, rows: ["LED 12 q", "2.4-91.6 p q", "110-4290 q GND", "2.4-91.6 12 q",
+            "23.5-916.5 p 3V3", "110-4290 p GND", "0.5-19.5 12 p"]},
+            [91.6, 110, 91.6, 23.5, 110, 19.5]],
+        };
+        const five = (ohms) => `${ohms * 0.95}-${ohms * 1.05}`;
+        const off = [
+          {pins: {12: "high"}, rows: [`${five(22)} p x`, `${five(10)} 12 GND`,
+            `${five(330)} p GND`, "LED 12 p", "LED p x", "LED x 12"]},
+          {typical: true, pins: {11: "high", 12: "high"}, rows: [`${five(220)} p x`, "LED x q",
+            "LED 12 q", `${five(2200)} 12 p`, `${five(22)} p GND`, `${five(22)} q GND`,
+            `${five(330)} 11 12`]},
+          {pins: {2: "high", 3: "low", 4: "low"}, rows: ["LED w v", "LED 2 v", "LED 2 3",
+            "LED w u", `${five(10000)} 2 5V`, `${five(22)} w v`, `${five(2200)} 3 u`]},
+        ];
+        const each = (what) => Object.fromEntries(Object.entries(may).map(([name, one]) =>
+          [name, what(one)]));
+        console.log(JSON.stringify({
+          may: each(([bench]) => { const {drive, reason} = ask(bench);
+            return [drive, / may /.test(reason)]; }),
+          lit: each(([bench, real, ohms]) =>
+            ask(bench, real, {sourceOhms: 0.001, sinkOhms: 0.001, ...ohms}).drive),
+          off: off.map((bench) => ask(bench).drive),
+        }));
+    """)
+    assert got["may"] == dict.fromkeys(got["may"], ["unanswerable", True])
+    assert got["lit"] == dict.fromkeys(got["may"], "lit")
+    assert got["off"] == ["off"] * 3
+
+
 def test_a_trimmers_halves_are_off_by_the_same_part_of_its_value(tmp_path):
     """**A trimmer at mid travel halves what is across it, whatever its value**
     (OH-625). Across an ESP32-C3's high pin and GND its wiper is at 1.65 V at
@@ -3036,7 +3186,11 @@ def test_a_trimmers_halves_are_off_by_the_same_part_of_its_value(tmp_path):
     in between where another LED turns, as in the third bench of `off`. The last
     is a trimmer with one pin at both its ends, which nothing drives. In `apart`
     one half helps and the other does both, and they light the LED only where the
-    two are at different values."""
+    two are at different values.
+
+    In the third bench of `may` no value alone gives a current, and a lower drop
+    alone gives a tenth of a milliamp. It was told of a value until both
+    trimmers were halved as far as it takes (OH-627)."""
     got = run(tmp_path, """
         const ohms = (value) => ({...RESISTOR, model: {kind: "resistor", ohms: value, ohmsLow: value}});
         const pot = (most, least = most) => ({...POT, model: {...POT.model, ohms: most, ohmsLow: least}});
@@ -3075,7 +3229,8 @@ def test_a_trimmers_halves_are_off_by_the_same_part_of_its_value(tmp_path):
     assert got["off"] == ["off"] * 4
     assert got["apart"] == "off"
     assert got["may"] == ["no current with every resistance at the top of its tolerance, "
-                          "but another value in that tolerance may light it"] * 3
+                          "but another value in that tolerance may light it"] * 2 + [
+        "no current with every LED at its highest drop, but a lower drop may drive one through it"]
     assert got["least"] == ["off", "lit"]
     assert got["inner"] == ["off", "lit", "off"]
 
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 0b8ce3dd..c431f0ca 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -199,7 +199,7 @@ const LEAKED_AMPS = 1e-7;
 //: one part before nothing is claimed of it instead (OH-527). Only one that
 //: moves both ends of a part by ways of their own doubles them, and a high pin
 //: near a rail above the supply. Each half of a pin's range (OH-623) or of a
-//: trimmer's band (OH-625) that is looked at on its own counts as well.
+//: band (OH-625, OH-627) that is looked at on its own counts as well.
 const MAX_TRIES = 64;
 
 //: What may give a part the current it was not solved with, the fewest first:
@@ -984,6 +984,31 @@ export function analyse(bench) {
   //: Whether any allowed bench gets a diode past its lowest drop.
   const mayConduct = ({ kind, a, b, leastVolts = 0 }) =>
     kind !== "diode" || furthest(true, a) - furthest(false, b) > leastVolts;
+  //: **What is in a row with an element** (OH-627): the resistances and diodes
+  //: that share a node with it, or with another of them, and with nothing else.
+  //: All of them carry the same current. `ends` are the row's, on the side of the
+  //: element's `a` first, and `along` says of each diode whether it points that
+  //: way too. A row stops at a pin, which may be stronger than what it is solved
+  //: at, and at what `held` puts behind a wiper.
+  const rowOf = (element, within) => {
+    const row = new Set([element]);
+    const along = element.kind === "diode" ? [true] : [];
+    const walk = (start) => {
+      for (let at = start; ;) {
+        const here = within.filter(({ a, b }) => a === at || b === at);
+        const next = here.length === 2 ? here.find((part) => !row.has(part)) : undefined;
+        if (!next || next.id.startsWith("pin:") || !elements.includes(next)
+            || (next.kind !== "resistor" && next.kind !== "diode")) return at;
+        row.add(next);
+        if (next.kind === "diode") along.push((next.b === at) === (start === element.a));
+        at = next.a === at ? next.b : next.a;
+      }
+    };
+    return { row, along, ends: [walk(element.a), walk(element.b)] };
+  };
+  //: The voltage of ground and of each rail, and the most any node is pulled to.
+  const railVolts = new Map([[0, 0], ...railAt]);
+  const topVolts = Math.max(supply.volts, ...railVolts.values());
   //: **What puts a current of more than `floor` through an element that has
   //: none**: the first of `CAUSES` that does, or null where nothing allowed
   //: does. `solved` has every pin at its datasheet's worst and every diode and
@@ -1000,69 +1025,81 @@ export function analyse(bench) {
   //: above the supply. A diode and a resistance are what `helping` says, and the
   //: element itself is at the bottom of its own bands.
   //:
-  //: Where a part both helps and harms, a value inside its bands may give a
-  //: current that neither end of them does, so one is said to be possible. But
-  //: where no other diode that moves either end `mayConduct`, everything around
-  //: the element is linear, and there each resistance does the most at one end
-  //: or the other. So those are tried at both, and a diode that cannot conduct
-  //: is left alone.
+  //: **What is in its row carries the same current** (OH-627). So every one of
+  //: those is at the bottom of its bands, where the current is the most, none is
+  //: asked whether it helps or harms, and it is the row's ends that have to be far
+  //: enough apart. A diode in it that points the other way lets nothing through.
   //:
-  //: A current is said to be possible as well where that is more tries than are
-  //: worth making, and where a part with no model carries current in one of them.
+  //: **A pin or a resistance to a rail that both helps and harms does so by way
+  //: of one node** (OH-627), and nothing else in the bench can tell what holds
+  //: that node at its voltage. So all of them at one node are one range: from
+  //: where each raises the node the most to where each lowers it the most. That
+  //: passes every voltage they can give it between them. A resistance to a rail
+  //: between ground and the highest one may do either, so it has a range of its
+  //: own, and so has a high pin near a rail above the supply. A resistance
+  //: between two nodes that both move is a trimmer with one half.
   //:
-  //: Where a pin does both, a strength between its ends may give a current that
-  //: neither end does (OH-569), but not where either of these holds:
+  //: Each range is tried at both ends. A value between them may still give a
+  //: current that neither does, but not where either of these holds:
   //:
-  //: - Every LED is on at both ends or off at both. The bench is then a linear
-  //:   one, where any one strength moves a current one way all along, so what
-  //:   holds of a current or of an LED at the ends holds between them.
+  //: - Every LED is on in all of the tries or off in all of them. The bench is
+  //:   then a linear one, where each value moves a current one way all along, so
+  //:   what holds of a current or of an LED at the ends holds between them.
   //:   A resistance solved as a diode may still turn from one try to another.
   //:   That alone is not told, because no random bench had a current that it hid:
   //:   measured, and not proved.
-  //: - The end the current enters by, at the most either end gives it, is not far
+  //: - The end the current enters by, at the most any try gives it, is not far
   //:   enough above the other end at its least. An LED turning on or off does not
-  //:   change which way a strength moves a voltage, so neither goes past those.
-  //:   An LED of which that is so is dark all along, and what is in a row with it
-  //:   carries nothing either. A part with no model carries nothing at the ends,
-  //:   or a current is said to be possible, so they are the same at any value of
-  //:   it, and this holds beside one too.
+  //:   change which way a pin or a resistance to a rail moves a voltage, so none
+  //:   goes past those. An LED of which that is so is dark all along, and what is
+  //:   in a row with it carries nothing either. A part with no model carries
+  //:   nothing at the ends, or a current is said to be possible, so they are the
+  //:   same at any value of it, and this holds beside one too. It does not hold
+  //:   with a trimmer's half among the ranges. More of a resistance between two
+  //:   nodes that both move may raise one and lower the other, and the two halves
+  //:   of a real trimmer move together, so neither is a range to a rail.
   //:
-  //: Where neither does, the range is halved and each half asked again (OH-623),
-  //: until the tries run out. The half an LED turns on in never has it the same
-  //: at both ends, so it is the second that settles that one. With several such
-  //: pins the ends are every pairing of theirs, and both hold as they do for one.
-  //: Such a current is told as pins and drops together, asked after each alone.
+  //: Where neither does, the widest range is halved and each half asked again
+  //: (OH-623), until the tries run out. The half an LED turns on in never has it
+  //: the same at both ends, so it is the second that settles that one. A current
+  //: that needs an LED to turn part of the way along a pin's range is told as pins
+  //: and drops together, asked after each alone.
   //:
   //: **A trimmer's two halves are off by the same part of its value** (OH-625),
   //: and what gives the current may take one at the bottom of its band and the
   //: other at the top, which no trimmer is. So where a try gives one, and only
   //: with a trimmer's halves apart, the band is halved and each half asked again
   //: in the same way. The halves are then never further apart than what is left
-  //: of the band, so a current that no value gives is gone after a few, and one
-  //: is said to be possible where the first try over a piece of the band that
-  //: gives it has every trimmer at one value, or when the tries run out.
+  //: of the band, so a current that no value gives is gone after a few.
   //:
-  //: A half that both helps and harms is tried at both ends of its band, as such
-  //: a pin is. Its band is halved as a pin's range is where an LED turns, but the
-  //: second of the two above does not hold for it: neither of its ends is on a
-  //: rail, so more of it may raise one node and lower the other. What is said of
-  //: the first, that a resistance solved as a diode may turn as well, holds here
-  //: too: measured, and not proved.
+  //: **One is said to be possible** as soon as a try gives it with every trimmer
+  //: at one value, and where nothing here can tell: a part with no model carries
+  //: current in a try, that is more tries than are worth making, or a diode that
+  //: both helps and harms `mayConduct`.
   const mayCarry = (element, floor = 0) => {
-    const { id, a, b, kind } = element;
+    const { id, a, b } = element;
     if (a === b || !inLoop(element, elements)) return null;
     // A held trimmer's own half is asked about as a half.
     const within = held.has(id) ? elements : middled;
-    const { volts: drop, ohms } = lowest(element);
+    const { row, along, ends: [first, last] } = rowOf(element, within);
+    const [drop, ohms] = [...row].map(lowest).reduce(([volts, sum], part) =>
+      [volts + part.volts, sum + part.ohms], [0, 0]);
     const past = (volts) => volts - drop > Math.max(floor * ohms, 1e-6);
-    const ways = (kind === "diode" ? [[a, b]] : [[a, b], [b, a]]).filter(([from, to]) =>
-      past(furthest(true, from) - furthest(false, to)));
+    const ways = [[first, last, true], [last, first, false]].filter(([from, to, way]) =>
+      along.every((one) => one === way) && past(furthest(true, from) - furthest(false, to)));
     const found = (causes) => ways.some(([from, to]) => {
       let tries = [[]];
-      //: The pins that both help and harm, each with the ends of its range as
-      //: shares, 0 for no resistance and 1 for no drive, so that halving reaches
-      //: every strength from a millionth to a million times.
-      const mixed = [];
+      //: What both helps and harms by way of one node, by that node: each member
+      //: with what it is at a share of its range, and the ends of that range, the
+      //: one that raises the node first. A pin's shares are 0 for no resistance
+      //: and 1 for no drive, so that halving reaches every strength from a
+      //: millionth to a million times. A resistance's are of the top of its band.
+      const paths = new Map();
+      const join = (at, raises, ids, shares, times) => {
+        if (!paths.has(at)) paths.set(at, { members: [], shares: [0, 1] });
+        paths.get(at).members.push({ ids, times,
+          ends: raises ? shares : [...shares].reverse() });
+      };
       //: Tries each way, a way being the elements it takes and by how much.
       const each = (options, of = tries) =>
         of.flatMap((taken) => options.map((more) => [...taken, ...more]));
@@ -1072,7 +1109,8 @@ export function analyse(bench) {
         const harms = grouped.around(at, far, near);
         const either = high && above(at) && (helps || harms);
         if (helps && harms) {
-          mixed.push({ ids, shares: [strong, weak].map((by) => 1 / (1 + by)) });
+          join(either ? ids[0] : at, high, ids, [strong, weak].map((by) => 1 / (1 + by)),
+               (share) => 1 / share - 1);
           continue;
         }
         const times = [];
@@ -1086,37 +1124,44 @@ export function analyse(bench) {
         && (lifts(diode, from, to) || lifts(diode, to, from)));
       const better = new Map();
       //: The halves of each trimmer with what `helping` says of them, and the
-      //: ends of its band as shares of the top.
+      //: ends of its band as shares of the top. A resistance between two nodes
+      //: that both move is one of these with one half.
       const trimmers = new Map();
       for (const part of [...(causes.includes("drops") ? diodes : []),
                           ...(causes.includes("ohms") ? varying(within) : [])]) {
-        const as = part === element ? lowest(part) : helping(part, from, to);
+        const as = row.has(part) ? lowest(part) : helping(part, from, to);
         // It moves neither end, so its value does not matter.
         if (as === part) continue;
-        if (part.trimmer !== undefined) {
-          if (!trimmers.has(part.trimmer)) {
-            trimmers.set(part.trimmer,
-              { halves: [], shares: [lowest(part).ohms / part.ohms, 1] });
-          }
-          trimmers.get(part.trimmer).halves.push([part, as]);
-        } else if (as) {
+        const shares = [lowest(part).ohms / part.ohms, 1];
+        const rail = [part.a, part.b].find((node) => railVolts.has(node));
+        if (as && part.trimmer === undefined) {
           better.set(part.id, as);
+        } else if (part.kind !== "diode" && part.trimmer === undefined && rail !== undefined) {
+          const volts = railVolts.get(rail);
+          const sure = volts <= 0 || volts >= topVolts;
+          join(!sure ? part.id : part.a === rail ? part.b : part.a, volts > 0, [part.id], shares,
+               (share) => 1 / share);
+        } else if (part.kind !== "diode") {
+          const key = part.trimmer ?? part.id;
+          if (!trimmers.has(key)) trimmers.set(key, { halves: [], shares });
+          trimmers.get(key).halves.push([part, as]);
         } else if (mayConduct(part)) {
-          if (turns()) return true;
-          tries = each([[[part.id, part.ohms / lowest(part).ohms]], []]);
-          if (tries.length > MAX_TRIES) return true;
+          return true;
         }
       }
       let left = MAX_TRIES;
-      //: What is left to ask: a try, and the range of each of those pins and of
+      //: What is left to ask: a try, and the range of each of those nodes and of
       //: each trimmer.
-      const boxes = tries.map((taken) => [taken, [...mixed, ...trimmers.values()]]);
+      const boxes = tries.map((taken) => [taken, [...paths.values(), ...trimmers.values()]]);
       for (const [taken, ranges] of boxes) {
         const pieces = new Map(better);
         //: What is tried at both ends of its range.
         const both = [];
-        for (const { ids, halves = [], shares } of ranges) {
-          if (ids) both.push(shares.map((share) => ids.map((one) => [one, 1 / share - 1])));
+        for (const { members, halves = [], shares } of ranges) {
+          if (members) {
+            both.push(shares.map((share) => members.flatMap(({ ids, ends: [one, two], times }) =>
+              ids.map((each) => [each, times(one + (two - one) * share)]))));
+          }
           for (const [part, as] of halves) {
             if (!as) both.push(shares.map((share) => [[part.id, 1 / share]]));
             else pieces.set(part.id, { ...as, ohms: part.ohms * shares[0],
@@ -1133,8 +1178,8 @@ export function analyse(bench) {
           (floor ? Math.abs(again.amps[id]) > floor : carries(element, again)));
         //: The ranges to halve: the trimmers whose halves had to be apart to give
         //: it, or where none did, all that was tried at both ends.
-        const open = ranges.filter(({ ids, halves = [], shares: [one, two] }) => {
-          if (given < 0) return ids || halves.some(([, as]) => !as);
+        const open = ranges.filter(({ members, halves = [], shares: [one, two] }) => {
+          if (given < 0) return members || halves.some(([, as]) => !as);
           const least = (part, as) => as.kind !== "diode" || solves[given].on[part.id];
           return new Set(halves.map(([part, as]) => (as ? 1 / (least(part, as) ? one : two)
             : corners[given].get(part.id)))).size > 1;
@@ -1143,14 +1188,15 @@ export function analyse(bench) {
           if (!open.length) return true;
         } else {
           const halved = open.some(({ halves }) => halves);
-          if ((!causes.includes("drops") && !halved) || diodes.every((diode) =>
+          const banded = open.some(({ halves, members = [] }) =>
+            halves || members.some(({ ids: { length } }) => length === 1));
+          if ((!banded && !causes.includes("drops")) || diodes.every((diode) =>
             solves.every(({ on }) => on[diode.id] === solves[0].on[diode.id]))) continue;
           const most = (high, low) => Math.max(...solves.map(({ volts }) => volts[high]))
             - Math.min(...solves.map(({ volts }) => volts[low]));
           const lit = elements.filter((part) => !diodes.includes(part)
             || most(part.a, part.b) - (better.get(part.id) ?? part).volts > 1e-6);
-          if (halved ? !turns()
-            : !past(most(from, to)) || !inLoop(element, lit)) continue;
+          if (!turns() || (!halved && (!past(most(from, to)) || !inLoop(element, lit)))) continue;
         }
         const width = ({ shares: [one, two] }) => two - one;
         const widest = open.reduce((most, range) => (width(range) > width(most) ? range : most));
```

**Note 2026-12-26:** No blocker MOI can check, per MOI's blocked sweep: MOI cannot tell what it waits on: OH-627 names no ticket, date, commit or file it waits on. It cites OH-623 as the code its test must fail on and OH-625 only to say trimmer halves are out of scope, not a blocker. The Done text is cut off mid-sentence, and the embedded diff does not say whether it is applied. The sweep rechecks it on 2027-01-02; a note naming what it waits on (a ticket, an owner decision or an outside dependency) is read before then, and if its rechecks find no change it goes to the owner to close.

**Note 2027-01-02:** No blocker MOI can check, per MOI's blocked sweep: MOI cannot tell what it waits on: The ticket names no date, commit, file, or decision it waits on. It builds on OH-623's code, which the text treats as existing, and mentions OH-625 only as a caveat about trimmer halves, not as a blocker. The sweep rechecks it on 2027-01-09; a note naming what it waits on (a ticket, an owner decision or an outside dependency) is read before then, and if its rechecks find no change it goes to the owner to close.
