---
id: OH-520
title: A part whose current a pull-up can turn round is told at least a figure it
  can pass through zero below
status: blocked
priority: P2
owner: worker/oh-520
created: '2026-12-25'
---

Found reviewing OH-500, in OH-471's patch and not in OH-500's: it reproduces on OH-471's commit d886700f without the other. OH-471 is not on master yet, so take this after it lands.

OH-471 solves a bench twice where a pin has its pull-up on, once with the pull-up at the most ohms its datasheet allows and once at the fewest, and a part is told "at least" the smaller of the two currents. `through` in `webui/static/circuit.js` compares sizes only. Where the current runs one way at one figure and the other way at the other, it passes zero between them, so no minimum above nothing holds.

On the Uno: pad 2 an input with its pull-up on, 30 kohm from pad 2 to GND, 1 kohm and 1 kohm in series from 5V to GND, and 1 kohm from pad 2 to the middle of those two. With the pull-up at 50 kohm and 20 kohm, the ATmega328P's figures, the 1 kohm from pad 2 is told "at least 0.03 mA through it; too little to draw as lit". With the pull-up at 30 kohm the same bench is solved to "no current: both its leads are at the same voltage".

On random benches with pull-ups at those kinds of figures, 49 of 82,403 part figures were false this way, and no pin sentence, warning or destroyed part was.

What to change: claim no current for a part where the two solves give it currents of opposite sign, and say why in its `reason`. The files are `webui/static/circuit.js` and `tests/webui/test_circuit.py`, which OH-161 claims today, so they are named here and not in `touches`. The test is the bench above: it must fail on OH-471's code, with no "at least" in that part's reason afterwards, and a part whose two currents run the same way must keep its figure.

**Note 2026-12-25:** Skipped on 2026-12-25 by the batch of OH-512: the fix needs webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161, in progress, claims, and it follows OH-471, which is blocked and not on master. Left open at P2; no code was changed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over OH-471 and the patches waiting behind it.

## Milestones

- [x] A new test in tests/webui/test_circuit.py gives the bench above: the 1 kohm from pad 2 is told no "at least" figure and its reason says why, and the test fails on OH-471's code
- [x] A test gives a part whose two currents run the same way with the pull-up at its most and its fewest ohms, which keeps its "at least" figure
- [x] On random benches with pull-ups, no part figure is left that some pull-up between the two makes false by turning the current round, counted before and after
- [x] The change applies over the patches it stands on and over the others waiting for the same files, failing nothing there that they do not already fail
- [x] All of tests/webui passes with the change, or fails only where its base does
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after the patches it stands on and its tests pass from it

## Where it stands, 2026-12-25

**The change is written, tested and approved, and none of it is on master.** It is the patch below, over OH-471's, and this ticket is `blocked` while OH-161 claims `webui/static/circuit.js` and `tests/webui/test_circuit.py`.

### What it does

- A part whose current runs one way at one pull-up and the other way at another is told no "at least" figure. It says "its current depends on the ATmega328P's pull-up, which may be anywhere from 20 kohm to 50 kohm, so none is claimed".
- The bench is also solved at 29 pull-ups between the two ends, and the least of all 31 is the one told. The ticket asked for the two ends to be compared. A reviewer found a bench where both ends agree and the middle does not: an LED starts to conduct partway and turns the current round and back.
- A part at rest at only one of those pull-ups is no longer told "no current: both its leads are at the same voltage".
- Once OH-500 is in, a trimmer is told of the half whose current no pull-up turns round, where it has one.

**It is a sample and not a proof.** A turn narrower than one step, 1 kohm on an AVR, is missed. So is a dip in a current's size between two steps, which leaves some figures a little high (counted below).

### What was run

On random benches, each figure told was checked against 97 pull-ups from 20 to 50 kohm. "Turns" are the false figures where the current runs the other way at one of those. The first two rows are 10,000 random benches each. The last two are 8,000 each, shaped like the reviewer's bench, with two pulled pads and an LED.

| benches | over | false before | of them turns | false after | of them turns |
|---|---|---|---|---|---|
| any | OH-471 | 16 | 16 | 0 | 0 |
| any | the queue up to OH-523 | 10 | 10 | 0 | 0 |
| the reviewer's shape | OH-471 | 2,846 | 861 | 47 | 0 |
| the reviewer's shape | the queue up to OH-523 | 2,609 | 580 | 73 | 0 |

The figures still false in the last two rows are narrow dips. The worst leaves 0.70 of the figure told over OH-471 and 0.89 over the queue. Solving at the two ends alone, or at fewer points between, leaves more false: over OH-471 66 with none between, 9 with 9, 5 with 19 and 3 with 29, of about 37,600 figures. The solves take one `analyse` of a bench with pull-ups from about 0.14 to 0.28 ms.

- The new tests fail on the code before: two of two over OH-471, three of three over the queue. The second one also fails on a version that compares only the two ends.
- Each part of the change was broken on purpose, nine ways, and a test caught each.
- `tests/webui/test_circuit.py`: 120 passed over OH-471 (118 before) and 142 over the queue (139 before).
- All of `tests/webui` over the queue: 1,098 passed, 351 skipped, 3 failed. The same three fail without the change (1,095 passed): two in `test_bench_board_change.py` and one in `test_bench_drive.py`.
- The other suites over the queue pass, except 15 tests in `tests/avr` that fail without the change too: OH-444's waiting patch renames a function they call.
- It applies cleanly to all 53 local branches of waiting patches that hold OH-471, and `test_circuit.py` passes on each.
- Merged onto origin/master 6851b6a3, each branch leaves both files without a conflict and `test_circuit.py` passes there (120 and 142). The merge does conflict in `tests/webui/test_board3d.py` and `webui/static/board3d-panel.js`, which this change does not touch; those are the earlier patches'.
- The patches were taken back out of this ticket and applied to the branches they stand on: the same files as the commits, and the same tests passing.

### Left out

Two pads whose pull-ups differ from each other can still leave a part less than it is told. It was so before this change and is filed as OH-543.

An LED behind a resistor on a pull-up can still say "no current: nothing is driving it" though it carries about 0.03 mA at 20 kohm, while the resistor beside it now says its current depends on the pull-up. The LED's words are not changed here; OH-527 covers them.

### Review

An opus reviewer who did not write the change rejected its first version, which compared the two ends only, for the bench with the LED. It approved this one: no figure false through a turn on its own seeds, no warning, note, pin figure or LED state changed on about 470,000 benches, and one resistor that rightly went from lit at 0.54 mA to off at 0.48 mA. It did not measure how large a figure a turn narrower than 1 kohm can leave.

### To land it

1. Land OH-444, OH-459, OH-460 and OH-471 first, by the steps in their tickets.
2. Check that OH-161 is done or no longer claims the two files, then `tickets.py set OH-520 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
3. Without OH-500 on master, apply the first patch with `git apply --3way`. With OH-500 there, apply the second one.
4. If OH-500 lands after the first patch, add from the second its change to the `.sort(` that picks `busiest` and its test `test_a_trimmer_is_told_of_the_half_no_pull_up_turns_round`.
5. Run `tests/webui` and `python tools/checkall.py`.

| local branch | on | patch |
|---|---|---|
| `oh-520-owner` 7bd36268 | `oh-471-owner` a99edae8 | first |
| `oh-520-over-523-over-471` 7254c031 | `oh-523-over-471` 40d82d63 | second |

## The patch over OH-471, without OH-500

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index cddea262..e06ce9b7 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -3120,3 +3120,63 @@ def test_an_address_pin_is_low_only_where_the_strongest_pull_up_leaves_it_low(tm
     """)
     assert got["ten"]["device"] is None and "A0 is at 1.10 V" in got["ten"]["reason"], got["ten"]
     assert got["four"]["device"]["address_pins"]["A0"] == "low", got["four"]
+
+
+def test_a_part_whose_current_a_pull_up_can_turn_round_is_told_no_minimum(tmp_path):
+    """**Nothing is the least there is between two currents that run opposite
+    ways** (OH-520). Pin 2 has 30 kohm to ground, and 1 kohm runs from it to
+    the middle of two more across the supply, which is 2.5 V. The pull-up
+    leaves the pin under that at 50 kohm, over it at 20 and on it at 30, so
+    the "at least 0.03 mA" that 1 kohm was told is false at 30.
+
+    What runs one way at both ends keeps its figure: the 30 kohm here, and the
+    1 kohm itself under a pull-up of 42 to 50 kohm. The last two are the same
+    bench at a hundredth of the ohms, where only the fewest and only the most
+    are past the turn and every other solve is over what is said as no
+    current."""
+    got = run(tmp_path, PULL_BENCH + """
+        const parts = (pin, rest) => [ohms(pin), ohms(rest), ohms(rest), ohms(rest)];
+        const wires = [...across("2", "GND"), wire("5V", 1, "lead A"), wire("GND", 2, "lead B"),
+                       {from: {part: 1, terminal: "lead B"}, part: 2, terminal: "lead A"},
+                       wire("2", 3, "lead A"),
+                       {from: {part: 1, terminal: "lead B"}, part: 3, terminal: "lead B"}];
+        const at = (most, fewest, pin = 30000, rest = 1000) => analyse({
+          supply: {...UNO, pullUpOhms: most, pullUpMinOhms: fewest},
+          pads: pulled(uno, "2"), parts: parts(pin, rest), wires}).parts;
+        console.log(JSON.stringify({whole: at(50000, 20000), between: at(30000, 30000),
+                                    first: at(30000, 20000), last: at(50000, 30000),
+                                    narrow: at(50000, 42000),
+                                    fewest: at(500, 299, 302, 10),
+                                    most: at(305, 200, 303, 10)}));
+    """)
+    assert "same voltage" in got["between"][3]["reason"], got["between"]
+    turned = got["whole"][3]
+    assert "at least" not in turned["reason"] and "same voltage" not in turned["reason"], turned
+    assert "pull-up, which may be anywhere from 20 kohm to 50 kohm" in turned["reason"], turned
+    assert turned["amps"] is None and turned["warning"] is None, turned
+    # Nor is a part at rest at one end of the range told it is at rest.
+    for end in ("first", "last", "fewest", "most"):
+        assert "so none is claimed" in got[end][3]["reason"], got[end]
+    assert "at least 0.08 mA" in got["whole"][0]["reason"], got["whole"]
+    assert "at least 0.02 mA" in got["narrow"][3]["reason"], got["narrow"]
+
+
+def test_a_current_an_led_turns_round_and_back_is_told_no_minimum(tmp_path):
+    """**Both ends can run one way and the middle the other** (OH-520). Pins 2
+    and 3 are both pulled up, with 100 ohm between them. Pin 2 has 10 kohm to
+    ground and 10 kohm to 3V3; pin 3 has 22 kohm and an LED to ground. The LED
+    conducts from a pull-up of about 26 kohm down, so the 100 ohm carries 0.02
+    mA into pin 3 at 20 kohm and at 50, and the other way at 27."""
+    got = run(tmp_path, PULL_BENCH + """
+        const parts = [ohms(100), ohms(10000), ohms(10000), LED, ohms(22000)];
+        const wires = [...across("2", "3", 0), ...across("2", "GND", 1), ...across("2", "3V3", 2),
+                       wire("3", 3, "anode"), wire("GND", 3, "cathode"), ...across("3", "GND", 4)];
+        const at = (most, fewest) => analyse({
+          supply: {...UNO, pullUpOhms: most, pullUpMinOhms: fewest},
+          pads: pulled(uno, "2", "3"), parts, wires}).parts;
+        console.log(JSON.stringify({whole: at(50000, 20000), most: at(50000, 50000),
+                                    fewest: at(20000, 20000)}));
+    """)
+    for end in ("most", "fewest"):
+        assert "at least 0.0" in got[end][0]["reason"], got[end]
+    assert "so none is claimed" in got["whole"][0]["reason"], got["whole"]
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 3fdc2809..1f4668d5 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -737,11 +737,24 @@ export function analyse(bench) {
   // wired to a rail is in no group, and its pull-up moves nothing.
   const pulledGroups = new Set(pulledAt.map((where) => grouped.group(where))
     .filter((group) => group !== null));
-  // What a part carries at the pull-up that gives it less, so that "at least"
-  // holds with every pull-up at the one figure and with every one at the other.
+  // And between those two, 1 kohm apart on an AVR: an LED that starts to
+  // conduct partway can turn a part's current round and back, and neither end
+  // shows it (OH-520). It is a sample and not a proof: a turn narrower than a
+  // step is missed. A step that does not settle says nothing.
+  const range = [solved, strongest];
+  for (let step = 1; step < 30 && strongest !== solved; step++) {
+    const ohms = supply.pullUpMinOhms
+      + (supply.pullUpOhms - supply.pullUpMinOhms) * step / 30;
+    const between = solve({ nodes: count, elements: [...elements, ...pullUps(ohms)] });
+    if (between.ok) range.push(between);
+  }
+  // What a part carries at the pull-up that gives it least, so that "at least"
+  // holds with every pull-up at any one figure of those. Nothing, where two of
+  // them run it opposite ways: a pull-up between them leaves it none (OH-520).
   const through = (id) => {
-    const [one, other] = [solved, strongest].map(({ amps }) => amps[id] ?? 0);
-    return Math.abs(other) < Math.abs(one) ? other : one;
+    const amps = range.map((at) => at.amps[id] ?? 0);
+    if (Math.min(...amps) < 0 && Math.max(...amps) > 0) return 0;
+    return amps.reduce((least, one) => Math.abs(one) < Math.abs(least) ? one : least);
   };
   //: A part's current in words.
   const carrying = (amps, index, names) => {
@@ -881,8 +894,18 @@ export function analyse(bench) {
       // is `NaN`, `NaN < 0` is false, and the fallthrough printed the right
       // words by accident. A correctness resting on which way round somebody
       // wrote a comparison is not one, so the case is handled where it belongs.
+      //
+      // Not said where it carries some at one of the pull-ups' figures and has
+      // no minimum over them (OH-520).
+      const some = elements.some(({ id }) =>
+        (id === `part:${index}` || id.startsWith(`part:${index}:`))
+        && range.some((at) => Math.abs(at.amps[id]) > FLOWING_AMPS));
       entry.drive = "off";
-      entry.reason = "no current: both its leads are at the same voltage";
+      entry.reason = some
+        ? `its current depends on the ${supply.chip}'s pull-up, which may be ` +
+          `anywhere from ${kilohms(supply.pullUpMinOhms)} to ` +
+          `${kilohms(supply.pullUpOhms)}, so none is claimed`
+        : "no current: both its leads are at the same voltage";
       continue;
     }
     if (amps <= LIT_AMPS) {
```

## The patch once OH-500 is in

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 0f5dbd00..790f232f 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -4178,3 +4178,89 @@ def test_an_address_pin_is_low_only_where_the_strongest_pull_up_leaves_it_low(tm
     """)
     assert got["ten"]["device"] is None and "A0 is at 1.10 V" in got["ten"]["reason"], got["ten"]
     assert got["four"]["device"]["address_pins"]["A0"] == "low", got["four"]
+
+
+def test_a_part_whose_current_a_pull_up_can_turn_round_is_told_no_minimum(tmp_path):
+    """**Nothing is the least there is between two currents that run opposite
+    ways** (OH-520). Pin 2 has 30 kohm to ground, and 1 kohm runs from it to
+    the middle of two more across the supply, which is 2.5 V. The pull-up
+    leaves the pin under that at 50 kohm, over it at 20 and on it at 30, so
+    the "at least 0.03 mA" that 1 kohm was told is false at 30.
+
+    What runs one way at both ends keeps its figure: the 30 kohm here, and the
+    1 kohm itself under a pull-up of 42 to 50 kohm. The last two are the same
+    bench at a hundredth of the ohms, where only the fewest and only the most
+    are past the turn and every other solve is over what is said as no
+    current."""
+    got = run(tmp_path, PULL_BENCH + """
+        const parts = (pin, rest) => [ohms(pin), ohms(rest), ohms(rest), ohms(rest)];
+        const wires = [...across("2", "GND"), wire("5V", 1, "lead A"), wire("GND", 2, "lead B"),
+                       {from: {part: 1, terminal: "lead B"}, part: 2, terminal: "lead A"},
+                       wire("2", 3, "lead A"),
+                       {from: {part: 1, terminal: "lead B"}, part: 3, terminal: "lead B"}];
+        const at = (most, fewest, pin = 30000, rest = 1000) => analyse({
+          supply: {...UNO, pullUpOhms: most, pullUpMinOhms: fewest},
+          pads: pulled(uno, "2"), parts: parts(pin, rest), wires}).parts;
+        console.log(JSON.stringify({whole: at(50000, 20000), between: at(30000, 30000),
+                                    first: at(30000, 20000), last: at(50000, 30000),
+                                    narrow: at(50000, 42000),
+                                    fewest: at(500, 299, 302, 10),
+                                    most: at(305, 200, 303, 10)}));
+    """)
+    assert "same voltage" in got["between"][3]["reason"], got["between"]
+    turned = got["whole"][3]
+    assert "at least" not in turned["reason"] and "same voltage" not in turned["reason"], turned
+    assert "pull-up, which may be anywhere from 20 kohm to 50 kohm" in turned["reason"], turned
+    assert turned["amps"] is None and turned["warning"] is None, turned
+    # Nor is a part at rest at one end of the range told it is at rest.
+    for end in ("first", "last", "fewest", "most"):
+        assert "so none is claimed" in got[end][3]["reason"], got[end]
+    assert "at least 0.08 mA" in got["whole"][0]["reason"], got["whole"]
+    assert "at least 0.02 mA" in got["narrow"][3]["reason"], got["narrow"]
+
+
+def test_a_current_an_led_turns_round_and_back_is_told_no_minimum(tmp_path):
+    """**Both ends can run one way and the middle the other** (OH-520). Pins 2
+    and 3 are both pulled up, with 100 ohm between them. Pin 2 has 10 kohm to
+    ground and 10 kohm to 3V3; pin 3 has 22 kohm and an LED to ground. The LED
+    conducts from a pull-up of about 26 kohm down, so the 100 ohm carries 0.02
+    mA into pin 3 at 20 kohm and at 50, and the other way at 27."""
+    got = run(tmp_path, PULL_BENCH + """
+        const parts = [ohms(100), ohms(10000), ohms(10000), LED, ohms(22000)];
+        const wires = [...across("2", "3", 0), ...across("2", "GND", 1), ...across("2", "3V3", 2),
+                       wire("3", 3, "anode"), wire("GND", 3, "cathode"), ...across("3", "GND", 4)];
+        const at = (most, fewest) => analyse({
+          supply: {...UNO, pullUpOhms: most, pullUpMinOhms: fewest},
+          pads: pulled(uno, "2", "3"), parts, wires}).parts;
+        console.log(JSON.stringify({whole: at(50000, 20000), most: at(50000, 50000),
+                                    fewest: at(20000, 20000)}));
+    """)
+    for end in ("most", "fewest"):
+        assert "at least 0.0" in got[end][0]["reason"], got[end]
+    assert "so none is claimed" in got["whole"][0]["reason"], got["whole"]
+
+
+def test_a_trimmer_is_told_of_the_half_no_pull_up_turns_round(tmp_path):
+    """A trimmer's figure is its busiest half's, of the halves no pull-up turns
+    round (OH-520). The wiper is on a pulled-up pin, one lead at 2.5 V
+    and the other at 1.7 V: at the largest pull-up the first half carries more
+    and at the smallest it runs the other way, and the second carries some at
+    both. The ohms are a tenth of a real pull-up's, to be over what is said as
+    no current."""
+    got = run(tmp_path, PULL_BENCH + """
+        const trimmer = {...POT, model: {...POT.model, ohms: 6500}};
+        const parts = [trimmer, ohms(3000), ohms(10), ohms(10), ohms(33), ohms(17)];
+        const wires = (tops) => [wire("2", 0, "wiper"), ...across("2", "GND", 1),
+                       ...tops.flatMap(([lead, top]) => [
+                         wire("5V", top, "lead A"), wire("GND", top + 1, "lead B"),
+                         {from: {part: top, terminal: "lead B"}, part: top + 1, terminal: "lead A"},
+                         {from: {part: top, terminal: "lead B"}, part: 0, terminal: lead}])];
+        const at = (most, fewest, tops) => analyse({
+          supply: {...UNO, pullUpOhms: most, pullUpMinOhms: fewest},
+          pads: pulled(uno, "2"), parts, wires: wires(tops)}).parts[0].reason;
+        console.log(JSON.stringify([[["lead A", 2], ["lead B", 4]], [["lead B", 2], ["lead A", 4]]]
+          .map((tops) => [at(5000, 2000, tops), at(5000, 5000, tops)])));
+    """)
+    for ranged, most in got:
+        assert "at least 0.09 mA" in ranged, got
+        assert "at least 0.15 mA" in most, got
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 0fef42da..2e88c94a 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -896,11 +896,24 @@ export function analyse(bench) {
   // wired to a rail is in no group, and its pull-up moves nothing.
   const pulledGroups = new Set(pulledAt.map((where) => grouped.group(where))
     .filter((group) => group !== null));
-  // What a part carries at the pull-up that gives it less, so that "at least"
-  // holds with every pull-up at the one figure and with every one at the other.
+  // And between those two, 1 kohm apart on an AVR: an LED that starts to
+  // conduct partway can turn a part's current round and back, and neither end
+  // shows it (OH-520). It is a sample and not a proof: a turn narrower than a
+  // step is missed. A step that does not settle says nothing.
+  const range = [solved, strongest];
+  for (let step = 1; step < 30 && strongest !== solved; step++) {
+    const ohms = supply.pullUpMinOhms
+      + (supply.pullUpOhms - supply.pullUpMinOhms) * step / 30;
+    const between = solve({ nodes: count, elements: [...elements, ...pullUps(ohms)] });
+    if (between.ok) range.push(between);
+  }
+  // What a part carries at the pull-up that gives it least, so that "at least"
+  // holds with every pull-up at any one figure of those. Nothing, where two of
+  // them run it opposite ways: a pull-up between them leaves it none (OH-520).
   const through = (id) => {
-    const [one, other] = [solved, strongest].map(({ amps }) => amps[id] ?? 0);
-    return Math.abs(other) < Math.abs(one) ? other : one;
+    const amps = range.map((at) => at.amps[id] ?? 0);
+    if (Math.min(...amps) < 0 && Math.max(...amps) > 0) return 0;
+    return amps.reduce((least, one) => Math.abs(one) < Math.abs(least) ? one : least);
   };
   //: A part's current in words.
   const carrying = (amps, index, names) => {
@@ -1010,8 +1023,8 @@ export function analyse(bench) {
     // the smaller one under-reports what the part is doing.
     const [busiest] = elements
       .filter(({ id }) => id === `part:${index}` || id.startsWith(`part:${index}:`))
-      .sort((one, other) => Math.abs(solved.amps[other.id])
-                          - Math.abs(solved.amps[one.id]));
+      .sort((one, other) => Math.abs(through(other.id) && solved.amps[other.id])
+                          - Math.abs(through(one.id) && solved.amps[one.id]));
     const signed = through(busiest.id);
     // **A diode's current is signed and a resistor's is not**, and that is a
     // fact about the parts rather than a convenience. A diode has a forward
@@ -1079,8 +1092,18 @@ export function analyse(bench) {
       // is `NaN`, `NaN < 0` is false, and the fallthrough printed the right
       // words by accident. A correctness resting on which way round somebody
       // wrote a comparison is not one, so the case is handled where it belongs.
+      //
+      // Not said where it carries some at one of the pull-ups' figures and has
+      // no minimum over them (OH-520).
+      const some = elements.some(({ id }) =>
+        (id === `part:${index}` || id.startsWith(`part:${index}:`))
+        && range.some((at) => Math.abs(at.amps[id]) > FLOWING_AMPS));
       entry.drive = "off";
-      entry.reason = "no current: both its leads are at the same voltage";
+      entry.reason = some
+        ? `its current depends on the ${supply.chip}'s pull-up, which may be ` +
+          `anywhere from ${kilohms(supply.pullUpMinOhms)} to ` +
+          `${kilohms(supply.pullUpOhms)}, so none is claimed`
+        : "no current: both its leads are at the same voltage";
       continue;
     }
     if (amps <= LIT_AMPS) {
```

**Note 2026-12-25:** Waits for OH-161 to give back its files, and for OH-471 to land first. The local branches are `oh-520-owner` at 7bd36268 (on `oh-471-owner`) and `oh-520-over-523-over-471` at 7254c031 (on `oh-523-over-471`). Files: webui/static/circuit.js and tests/webui/test_circuit.py. OH-543 comes after it.

**Note 2026-12-25:** Landing came back once: the claim check refused OH-543's new file while holding OH-520. Its commit now goes first, checked under OH-543, and this ticket's after it.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-471 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
