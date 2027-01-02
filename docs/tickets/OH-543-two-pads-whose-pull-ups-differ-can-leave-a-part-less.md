---
id: OH-543
title: Two pads whose pull-ups differ can leave a part less than the least it is told
status: blocked
priority: P2
owner: worker/oh-543
created: '2026-12-25'
---

Found in OH-520, in OH-471's patch and not in OH-520's: it is so with either. OH-471 is not on master yet, so take this after OH-471 and OH-520 land.

`analyse` in `webui/static/circuit.js` solves a bench with every pull-up at one figure, the most and the fewest ohms the datasheet allows, and after OH-520 at 29 figures between. All the pads' pull-ups move together. The datasheet states the range for a pin and does not say that two pins of one chip match, so two pads may differ. What a part between two pulled pads carries then can be less than at any shared figure, or run the other way.

On the Uno: pads 2 and 3 both inputs with their pull-ups on, 1 kohm between them, 10 kohm from pad 2 to GND and 20 kohm from pad 3 to GND. The 1 kohm is told "at least 0.03 mA through it; too little to draw as lit".

| pull-up on 2 | pull-up on 3 | through the 1 kohm, from pad 2 to pad 3 |
|---|---|---|
| 50 kohm | 50 kohm | -0.0252 mA |
| 20 kohm | 20 kohm | -0.0472 mA |
| 20 kohm | 50 kohm | +0.0108 mA |
| 50 kohm | 20 kohm | -0.0862 mA |

So it carries nothing at some pair between, and no minimum holds.

On 3,000 random benches with up to four pulled pads, each solved again at every mix of the two ends: 132 of 5,144 "at least" figures were false over OH-471 with OH-520 (140 of 5,151 without it), and 113 of 4,188 over OH-471 with the queue up to OH-523. These are mixes of the two ends only, so the true counts may be higher.

What to change: first decide whether two pads of one chip may differ, from what each board's datasheet says, and write that down where the range is. If they may, a part gets "at least" only where every mix of the pulled pads leaves it that much, and otherwise the wording OH-520 added ("its current depends on the pull-up, so none is claimed"). Trying every mix of ends doubles the solves with each pulled pad, so tie it to the pads that reach the part, or find the least one pad at a time as OH-515 does for typical pins. The test is the bench above, which must fail on the code before, and one that keeps its figure: a part from one pulled pad to GND with nothing else on that pad.

The files are `webui/static/circuit.js` and `tests/webui/test_circuit.py`, which OH-161 claims today, so they are named here and not in `touches`.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over OH-520's two branches.

## Milestones

- [x] What each board's datasheet says of two pads of one chip, whether their pull-ups may differ, is quoted with its table and written down where the range is
- [x] A new test in tests/webui/test_circuit.py gives the ticket's bench: the 1 kohm between pads 2 and 3 is told no "at least" figure and its reason says why, and the test fails on OH-520's code
- [x] A test gives a part from one pulled pad to GND with nothing else on that pad, which keeps its "at least" figure
- [x] On random benches with up to four pulled pads, no "at least" figure is false at any mix of the two ends of the range, counted before and after
- [x] The change applies over both of OH-520's branches, and all of tests/webui passes with it or fails only where its base does
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies after the patches it stands on and its tests pass from it

## Where it stands, 2026-12-25

**The change is written, tested and approved, and none of it is on master.** It is the patch below, over OH-520's, and this ticket is `blocked` while OH-161 claims `webui/static/circuit.js` and `tests/webui/test_circuit.py`.

### May two pads of one chip differ

Yes. The ATmega328P's datasheet, DS40002061B, section 14.1, page 84: "All port pins have individually selectable pull-up resistors with a supply-voltage invariant resistance". Figure 14-1 draws one Rpu for each pin, and Table 30-1, page 323, gives "I/O Pin Pull-up Resistor" 20 to 50 kohm with no note that two pins match. The quotation is now beside the range in `webui/boards/atmega328p.py`.

It is the only chip here with a range. The ESP32-C3, C5 and C6 datasheets give one typical figure, 45 kohm, and no range, so nothing changes on their boards.

### What it does

- Each part's figure is now the least over every mix of the pads' pull-ups, each anywhere in its range. OH-520's 29 shared figures between the two ends are gone.
- The 1 kohm on the bench above is told "its current depends on the ATmega328P's pull-up, which may be anywhere from 20 kohm to 50 kohm, so none is claimed".
- A part from one pulled pad to GND keeps its figure.
- "No current: both its leads are at the same voltage" is said only where no mix gives the part any.

How the least is found (`solvesOf` in `circuit.js`):

1. Most pads can only push one way through a part. Each of those goes to the end that leaves the part less.
2. A pad that reaches both ends of the part by separate ways may leave least at either end, so both are tried.
3. While the same diodes conduct, the least is at one of the ends tried. That is exact and not a sample: each pull-up enters the equations linearly.
4. Where different diodes conduct at different ends and one such pad is involved, its range is halved until each piece has the same diodes at both ends or is under an ohm.
5. With two or more such pads, the figure is the most any solved mix gives, less a margin. Moving one pull-up is putting a current into its pin, and resistors and diodes pass on no more than was put in. That is 0.15 mA a pad on an Uno: 5 V over 20 kohm less 5 V over 50. With more than four such pads only one mix is solved, and one pad's range is cut into 200 pieces at most; past either, the same margin is taken off.

### Answers it no longer gives

A part whose least is under that margin is told that none is claimed, though it may have a true figure. On ordinary random benches with up to four pulled pads that is 0 to 2 parts in 5,000 benches, and more on a chip run under 5 V (18 to 61). On benches made to be hard, with two pulled pads each feeding both ends of a part and LEDs between, the figures given fall from 3,748 to 1,421 in 5,934 benches; 1,443 of the 3,748 were false. No part at or past its maximum lost its warning on any bench tried.

### What was run

Random benches with up to four pulled pads, 5,000 for each seed. Each figure was checked at every mix of the two ends and at 24 random mixes between; seed 5 also takes pins and LEDs better than their datasheets' worst. "At rest" is a part told it has no current that some mix gives some.

| over | seed | figures false before | after | "at rest" false before | after |
|---|---|---|---|---|---|
| OH-520 on OH-471 | 31 | 566 of 11,169 | 0 of 11,070 | 121 | 0 |
| OH-520 on OH-471 | 93 | 613 of 11,322 | 0 of 11,210 | 122 | 0 |
| OH-520 on OH-471, a 3.3 V chip | 98 | 476 of 11,009 | 0 of 10,885 | 105 | 0 |
| OH-520 on the queue up to OH-523 | 2 | 170 of 7,716 | 0 of 7,660 | 88 | 0 |
| OH-520 on the queue up to OH-523 | 5 | 206 of 7,906 | 0 of 7,856 | not counted | not counted |
| OH-520 on the queue up to OH-523 | 91 | 178 of 7,606 | 0 of 7,543 | 116 | 0 |
| the same, a 3.3 V chip | 92 | 124 of 7,323 | 0 of 7,243 | 81 | 0 |
| the same, a 1.8 V chip | 95 | 148 of 8,240 | 0 of 8,101 | 108 | 0 |
| the same, four to seven pulled pads, 1,500 benches | 96 | 174 of 2,297 | 0 of 2,239 | 96 | 0 |
| the hard benches, on the queue | 3 seeds | 1,443 of 3,748 | 0 of 1,421 | 43 | 0 |

- The first three rows leave out parts the catalogue has no model for. Those are still told "no current" falsely there, about half as often as before (69 against 136 in 3,000 benches when it was counted), which is OH-523's to fix.
- The table was counted before the last fix, the one for a range cut into too many pieces. On 49,609 random benches that fix changes no answer.
- Of the nine new tests, seven fail on OH-520's code. One of the other two guards a pull-up below a higher rail, which no board here with a range has; the other holds that a part past its maximum is still called destroyed.
- Thirteen versions of the change with one part broken on purpose were run. A test catches twelve. The other takes the margin off the least mix and not the greatest, which is still true and only says less.
- `tests/webui/test_circuit.py`: 129 passed over the first branch and 151 over the second.
- All of `tests/webui`: 1,079 passed over the first and 1,101 over the second, 3 failed on each. The same three fail without the change: two in `test_bench_board_change.py` and one in `test_bench_drive.py`.
- `analyse` on the largest bench tried, 18 pads and 105 parts, takes about five times as long as before (122 ms against 25 on a quiet machine). One of 8 pads and 26 parts took 9 ms against 6 on a busy one.
- Merged with OH-525's patch and with OH-524's, `test_circuit.py` passes (153 and 154) and 3,000 random benches on each leave no false figure.
- `check_licenses.py`, `check_banned_symbols.py` and `check_board_claims.py` pass on both branches. `check_part_schemas.py` was skipped, there being no PICSimLab source here, and ruff was not run, not being installed.

### Left out

- **What a pad's level is read as, on a chip run below a rail that reaches its pads.** `readInputs`, `readDevices` and `pinAmps` still take every pull-up at one end or the other together. On a chip at 1.8 V beside a 5 V rail, 457 of the random benches' pads were given a level some mix does not give, before this change and after it. No board here with a pull-up range has such a supply, so no ticket is filed.
- A part whose least is under the margin, as above.

### Review

An opus reviewer wrote a solver and benches of its own, and rejected the change three times before approving it:

1. Pads that reach both ends of a part were tried only with their pull-ups moving together.
2. Only one pad's pull-up at a time was tried between its ends, which misses a least with two of them between at once.
3. Where the least could not be found exactly nothing was said, so a part destroyed at every mix was drawn as off.

It approved the fourth version, with one small point: the same silence where one pad's range takes more than 200 pieces. That is fixed, with a test, and it approved the fix. It then asked for a test of the margin there on three of the branches, and for one comment line to be rewrapped. Both are done and were not sent back to it.

### To land it

1. Land OH-444, OH-459, OH-460, OH-471 and OH-520 first, by the steps in their tickets.
2. Check that OH-161 is done or no longer claims the two files, then `tickets.py set OH-543 --touch webui/static/circuit.js tests/webui/test_circuit.py webui/boards/atmega328p.py`.
3. Without OH-500 on master, apply the first patch with `git apply --3way`. With OH-500 there, apply the second one.
4. With OH-525 or OH-524 there, cherry-pick the last commit of the branch in the table that holds it instead: the conflicts are resolved in it.
5. Run `tests/webui` and `python tools/checkall.py`.

| local branch | on | patch |
|---|---|---|
| `oh-543-owner` 9b4f9364 | `oh-520-owner` 7bd36268 | first |
| `oh-543-over-523-over-471` ee2497c4 | `oh-520-over-523-over-471` 7254c031 | second |
| `oh-543-over-525-over-471` 904363d1 | OH-525 at 403106bc | second, merged |
| `oh-543-over-524-over-471` d86bb365 | OH-524 at 74563b91 | second, merged |

## The patch over OH-520, without OH-500

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index e06ce9b7..01fb286e 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -3180,3 +3180,267 @@ def test_a_current_an_led_turns_round_and_back_is_told_no_minimum(tmp_path):
     for end in ("most", "fewest"):
         assert "at least 0.0" in got[end][0]["reason"], got[end]
     assert "so none is claimed" in got["whole"][0]["reason"], got["whole"]
+
+
+def test_two_pads_whose_pull_ups_differ_are_each_taken_at_their_own(tmp_path):
+    """**Two pull-ups of one chip need not match** (OH-543). Section 14.1 gives
+    each pin a resistor of its own and Table 30-1 gives one range, 20 to 50
+    kohm, for any of them. Pin 2 has 10 kohm to ground, pin 3 has 20, and 1 kohm
+    joins them. It carries 0.03 mA into pin 2 with both at 50 kohm and 0.05 with
+    both at 20, and 0.01 mA the other way with pin 2's at 20 and pin 3's at 50,
+    so the "at least 0.03 mA" it was told is false.
+
+    With only one of them pulled up it keeps its figure, and so do the two to
+    ground, which every mix runs one way: their least is with both at 50. So does
+    10 kohm from pin 2 to ground alone, with pin 3 pulled up and joined to
+    nothing: 5 V over 60 kohm."""
+    got = run(tmp_path, PULL_BENCH + """
+        const parts = [ohms(1000), ohms(10000), ohms(20000)];
+        const wires = [...across("2", "3", 0), ...across("2", "GND", 1), ...across("3", "GND", 2)];
+        const at = (...names) => onUno(pulled(uno, ...names), parts, wires)
+          .parts.map(({reason}) => reason);
+        const alone = onUno(pulled(uno, "2", "3"), [ohms(10000)], across("2", "GND", 0));
+        console.log(JSON.stringify({both: at("2", "3"), two: at("2"), three: at("3"),
+                                    alone: alone.parts[0].reason}));
+    """)
+    assert "pull-up, which may be anywhere from 20 kohm to 50 kohm" in got["both"][0], got
+    assert "at least 0.10 mA" in got["both"][1] and "at least 0.05 mA" in got["both"][2], got
+    assert "at least 0.03 mA" in got["two"][0] and "at least 0.06 mA" in got["three"][0], got
+    assert "at least 0.08 mA" in got["alone"], got
+
+
+def test_a_part_between_two_pads_is_told_what_the_worst_mix_leaves_it(tmp_path):
+    """The figure is the least over the mixes of the two (OH-543). 4.7 kohm runs
+    from pin 2 to pin 3, which has 10 kohm to ground: the least is with pin 2's
+    pull-up at 50 kohm and pin 3's at 20, under what it is with both at either.
+    The ohms are a tenth of a real pull-up's, to be over what lights an LED,
+    where the bench states `amps` and not only words."""
+    got = run(tmp_path, PULL_BENCH + """
+        const [part] = analyse({supply: {...UNO, pullUpOhms: 5000, pullUpMinOhms: 2000},
+          pads: pulled(uno, "2", "3"), parts: [ohms(470), ohms(1000)],
+          wires: [...across("2", "3", 0), ...across("3", "GND", 1)]}).parts;
+        console.log(JSON.stringify(part));
+    """)
+
+    def between(two, three):
+        """What the 470 ohm carries: pin 3 held by three ways to a rail."""
+        volts = (5 / (two + 470) + 5 / three) / (1 / (two + 470) + 1 / three + 1 / 1000)
+        return (5 - volts) / (two + 470)
+
+    least = between(5000, 2000)
+    assert least < min(between(5000, 5000), between(2000, 2000)) - 1e-5
+    assert abs(got["amps"] - least) < 1e-8, (got, least)
+
+
+def test_a_part_only_a_mix_of_pull_ups_drives_is_not_told_it_is_at_rest(tmp_path):
+    """**Alike, two pull-ups may leave a part nothing, and unlike they do not**
+    (OH-543). Pins 2 and 3 with 10 kohm to ground each are at one voltage while
+    their pull-ups match, so the 10 kohm between them was told "no current". So
+    was an LED from pin 2, which has 47 kohm to ground, to pin 3, which has 10:
+    it is driven only with pin 2's pull-up at 20 kohm and pin 3's at 50."""
+    got = run(tmp_path, PULL_BENCH + """
+        const ground = (first, one, other) => [ohms(one), ohms(other)].flatMap((_, index) =>
+          across(index ? "3" : "2", "GND", first + index));
+        const at = (parts, wires) => onUno(pulled(uno, "2", "3"), parts, wires)
+          .parts.map(({reason}) => reason);
+        console.log(JSON.stringify({
+          alike: at([ohms(10000), ohms(10000), ohms(10000)],
+                    [...across("2", "3", 0), ...ground(1)]),
+          led: at([LED, ohms(47000), ohms(10000)],
+                  [wire("2", 0, "anode"), wire("3", 0, "cathode"), ...ground(1)])}));
+    """)
+    for case in ("alike", "led"):
+        assert "so none is claimed" in got[case][0], got
+
+
+def test_a_pad_that_feeds_both_ends_of_a_part_is_tried_at_both_ends(tmp_path):
+    """**Where a pad joins both of a part's nodes neither end of its pull-up is
+    the worst by the wiring alone** (OH-543), so each is tried at both, with every
+    other such pad. Pins 2 and 3 each reach the two ends of a 1 kohm, by 1 kohm
+    and by 47, crossed. Alike they leave it nothing and unlike they do not.
+
+    And between the ends, where a diode is in it: one pad through 1 kohm to each
+    end, with an LED at one of them that conducts partway, runs it one way at 50
+    kohm or 20 and the other between (OH-520's turn, by one pad). **With two such
+    pads the least may be with both between**, which no figures tried for one at a
+    time find, so where the LEDs differ from corner to corner a part is told 0.15
+    mA a pad under one of them, and nothing where that leaves nothing. So it is
+    past four such pads, because each doubles the solves."""
+    got = run(tmp_path, PULL_BENCH + """
+        const names = ["2", "3", "4", "5", "6"];
+        const pads = PADS.concat([...names, "8", "9"].map((name) => ({name, state: "input"})));
+        // The part, 8 to 9, then each pad's two ways to it, then to ground.
+        const at = (part, ways, down, led = []) => onUno(pulled(pads, ...names.slice(0, ways.length)),
+          [part, ...ways.flat(), ...down].map(ohms).concat(led.length ? [LED] : []),
+          [...across("8", "9", 0),
+           ...ways.flatMap((_, index) => [...across(names[index], "8", 1 + 2 * index),
+                                          ...across(names[index], "9", 2 + 2 * index)]),
+           ...across("8", "GND", 1 + 2 * ways.length), ...across("9", "GND", 2 + 2 * ways.length),
+           ...led.flatMap((node) => [wire(node, 3 + 2 * ways.length, "anode"),
+                                     wire("GND", 3 + 2 * ways.length, "cathode")])]).parts[0].reason;
+        console.log(JSON.stringify({
+          crossed: at(1000, [[1000, 47000], [47000, 1000]], [47000, 47000]),
+          partway: at(2200, [[1000, 1000]], [100000, 33000], ["8"]),
+          beside: at(100, [[150, 47000], [2200, 470]], [47000, 22000], ["9"]),
+          one: at(1000, [[1000, 47000]], [10000, 10000]),
+          four: at(1000, Array(4).fill([1000, 47000]), [10000, 10000]),
+          five: at(1000, Array(5).fill([1000, 47000]), [10000, 10000])}));
+    """)
+    for case in ("crossed", "partway", "beside", "five"):
+        assert "so none is claimed" in got[case], got
+    for case in ("one", "four"):
+        assert "at least 0." in got[case], got
+
+
+def test_an_led_that_turns_on_partway_through_the_pull_ups_is_reckoned_with(tmp_path):
+    """**The least a part carries may lie with every pull-up between its ends**
+    (OH-543). Each pad here has an LED to one end of the part and a resistor to
+    the other: a stronger pull-up takes from the part until its LED turns on and
+    adds to it after. By one pad 100 ohm is left 0.380 mA at 26.1 kohm and 0.392
+    at either end. By two, 100 ohm is left 0.032 at 26.7 and 26.6 kohm and 0.04 at
+    every mix with one of them at an end, and 560 ohm carries 0.017 at 32.8 and
+    32.8 but nothing worth a word at any of those: nothing is claimed of either,
+    both being under the 0.15 mA a pad that the least may be below a corner.
+    Where both LEDs are lit at every corner they are at every mix, and the least
+    is at a corner, so that much is still said."""
+    got = run(tmp_path, PULL_BENCH + """
+        const pads = PADS.concat(["2", "3", "8", "9"].map((name) => ({name, state: "input"})));
+        // The part, 8 to 9; 5V to 8; 8 and 9 to ground; and each pad to 9, with
+        // an LED from it to 8.
+        const at = (part, rail, down, other, ...ways) => {
+          const names = ["2", "3"].slice(0, ways.length);
+          return onUno(pulled(pads, ...names),
+            [...[part, rail, down, other, ...ways].map(ohms), ...names.map(() => LED)],
+            [...across("8", "9", 0), ...across("5V", "8", 1), ...across("8", "GND", 2),
+             ...across("9", "GND", 3), ...names.flatMap((name, index) => [
+               ...across(name, "9", 4 + index), wire(name, 4 + ways.length + index, "anode"),
+               wire("8", 4 + ways.length + index, "cathode")])]).parts[0].reason;
+        };
+        console.log(JSON.stringify({one: at(100, 4700, 220, 220, 22000),
+          less: at(100, 18000, 560, 560, 22000, 22000),
+          rest: at(560, 10000, 270, 1000, 27000, 27000),
+          lit: at(4700, 330, 2200, 680, 15000, 1500)}));
+    """)
+    assert got["one"].startswith(("at least 0.37 mA", "at least 0.38 mA")), got
+    for case in ("less", "rest"):
+        assert "so none is claimed" in got[case], got
+    assert "at least 0.7" in got["lit"], got
+
+
+def test_a_pull_up_a_higher_rail_pushes_back_is_taken_both_ways(tmp_path):
+    """**A pull-up lowers a node that a rail above the supply holds over it**
+    (OH-543), so there the wiring does not say which end leaves less. On an
+    ATmega328P run at 3.3 V, pin 2 has 2.2 kohm from 5 V and 10 kohm to
+    ground, at 4 V: a pull-up of 20 kohm leaves the 10 kohm less than one of
+    50."""
+    got = run(tmp_path, PULL_BENCH + """
+        const at = (most, fewest) => analyse({
+          supply: {...UNO, volts: 3.3, pullUpOhms: most, pullUpMinOhms: fewest},
+          pads: pulled(uno, "2"), parts: [ohms(10), ohms(1000)],
+          wires: [...across("5V", "2", 0), ...across("2", "GND", 1)]}).parts[1].amps;
+        console.log(JSON.stringify([at(500, 200), at(200, 200), at(500, 500)]));
+    """)
+    whole, fewest, most = got
+    assert fewest < most - 1e-5 and abs(whole - fewest) < 1e-9, got
+
+
+def test_pull_ups_that_light_other_leds_do_not_hide_a_part_past_its_maximum(tmp_path):
+    """**An LED carrying 37 mA at every mix is destroyed whatever the pull-ups
+    light beside it** (OH-543). It runs from 5 V to ground between two 22 ohm, and
+    each pad reaches both its ends, by an LED to one: which of those conduct
+    differs from corner to corner, so its least is not known exactly. It is known
+    to 0.15 mA a pad, that being all a pull-up can add or take: 5 V over 20 kohm
+    less 5 V over 50, and the mix it is measured from can be as far out again.
+    With no pad pulled up it carries (5 - 2.2) / (44 + 30) A.
+
+    So it is with five pads, whose mixes are not all solved, and on a chip run at
+    3.3 V, whose own supply the 5 V rail can hold a pad over."""
+    got = run(tmp_path, PULL_BENCH + """
+        const names = ["2", "3", "4", "5", "6"];
+        const pads = PADS.concat([...names, "8", "9"].map((name) => ({name, state: "input"})));
+        const at = (count, volts = 5, down = 22000) => {
+          const pulls = names.slice(0, count);
+          const parts = [LED, ohms(22), ohms(22)];
+          const wires = [wire("8", 0, "anode"), wire("9", 0, "cathode"),
+                         ...across("5V", "8", 1), ...across("9", "GND", 2)];
+          const put = (part, from, to) => {
+            const [a, b] = part === LED ? ["anode", "cathode"] : ["lead A", "lead B"];
+            wires.push(wire(from, parts.length, a), wire(to, parts.length, b));
+            parts.push(part);
+          };
+          for (const name of pulls) {
+            put(LED, name, "9"); put(ohms(down), name, "9"); put(ohms(47000), name, "8");
+          }
+          return analyse({supply: {...UNO, volts}, pads: pulled(pads, ...pulls),
+                          parts, wires}).parts[0];
+        };
+        console.log(JSON.stringify([[0, at(0)], [2, at(2)], [5, at(5)],
+                                    [2, at(2, 3.3, 68000)]]));
+    """)
+    alone = (5 - 2.2) / (22 + 22 + 30)
+    for pads, part in got:
+        assert part["destroyed"] and "Destroyed: at least 3" in part["reason"], got
+        least = alone - 2 * pads * 5 * (1 / 20000 - 1 / 50000)
+        assert least - 1e-6 < part["amps"] < alone + 1e-6, got
+
+
+def test_a_range_cut_into_too_many_pieces_does_not_put_out_a_lit_part(tmp_path):
+    """**The same with one pad and ten LEDs on it** (OH-543), each through 4.7
+    Mohm to a divider of its own, so that each turns on at its own place in the
+    one pull-up's range. Finding them all takes more pieces than are tried, and
+    the LED between the two 22 ohm carries 37 mA at any of them."""
+    got = run(tmp_path, PULL_BENCH + """
+        const levels = [...Array(10).keys()];
+        const names = ["2", "8", "9", ...levels.flatMap((n) => [`m${n}`, `g${n}`])];
+        const pads = pulled(PADS.concat(names.map((name) => ({name, state: "input"}))), "2");
+        const parts = [], wires = [];
+        const put = (part, from, to) => {
+          const [a, b] = part === LED ? ["anode", "cathode"] : ["lead A", "lead B"];
+          wires.push(wire(from, parts.length, a), wire(to, parts.length, b));
+          parts.push(part);
+        };
+        put(LED, "8", "9"); put(ohms(22), "5V", "8"); put(ohms(22), "9", "GND");
+        put(ohms(100000), "2", "8"); put(ohms(100000), "2", "9"); put(ohms(68000), "2", "GND");
+        for (const n of levels) {
+          const volts = 0.58 + 0.06 * (n + 0.5);
+          put(LED, "2", `m${n}`); put(ohms(4700000), `m${n}`, `g${n}`);
+          put(ohms(Math.round(1000 * (5 - volts) / volts)), "5V", `g${n}`);
+          put(ohms(1000), `g${n}`, "GND");
+        }
+        console.log(JSON.stringify(onUno(pads, parts, wires).parts[0]));
+    """)
+    assert got["destroyed"] and got["reason"].startswith("Destroyed: at least"), got
+    # Told 0.15 mA under what was solved, not all of the range having been.
+    assert 0.0375 < got["amps"] < (5 - 2.2) / 74 - 0.0001, got
+
+
+def test_the_margin_under_a_corner_counts_every_pad_at_the_highest_rail(tmp_path):
+    """**What a part is told is no more than it carries with every pull-up at one
+    end** (OH-543), where an LED on one of four pads lights at some mixes and not
+    at others. Each pad moves the part by nearly its 0.15 mA, all the same way, so
+    a margin of one pad's is too little. On a chip run at 1.8 V they take from a
+    part near 5 V, and its own supply over the two pull-ups is too little too."""
+    got = run(tmp_path, PULL_BENCH + """
+        const names = ["2", "3", "4", "5"];
+        const pads = PADS.concat([...names, "8", "9"].map((name) => ({name, state: "input"})));
+        const at = (volts, fewest) => {
+          const own = volts === 5;
+          const [near, far] = own ? ["8", "9"] : ["9", "8"];
+          const parts = [ohms(10), ohms(own ? 2200 : 47), ohms(own ? 22 : 1000)];
+          const wires = [...across("8", "9"), ...across("5V", "8", 1), ...across("9", "GND", 2)];
+          for (const name of names) {
+            const series = own ? (name === "2" ? 18000 : 12000) : (name === "2" ? 68000 : 100);
+            wires.push(...across(name, near, parts.length),
+                       wire(own ? name : far, parts.length + 1, "anode"),
+                       wire(own ? far : name, parts.length + 1, "cathode"));
+            parts.push(ohms(series), LED);
+          }
+          return analyse({supply: {...UNO, volts, pullUpMinOhms: fewest},
+                          pads: pulled(pads, ...names), parts, wires}).parts[0];
+        };
+        console.log(JSON.stringify([5, 1.8].map((volts) =>
+          [20000, 50000].map((fewest) => at(volts, fewest)))));
+    """)
+    for ranged, weakest in got:
+        assert "at least" in ranged["reason"] and "at least" in weakest["reason"], got
+        assert ranged["amps"] < weakest["amps"], got
diff --git a/webui/boards/atmega328p.py b/webui/boards/atmega328p.py
index 2711d6d1..43303883 100644
--- a/webui/boards/atmega328p.py
+++ b/webui/boards/atmega328p.py
@@ -842,7 +842,10 @@ SUPPLY: dict[str, object] = {
         "pull_up_min_ohms": (
             "Table 30-1, the same row: Rpu min 20 kohm. The strongest pull-up the part may "
             "have, which a pad has to read low against before the bench calls "
-            "it low"
+            "it low. The range is any one pin's: section 14.1, page 84, 'All port "
+            "pins have individually selectable pull-up resistors with a "
+            "supply-voltage invariant resistance', and nothing there says two "
+            "pins of one chip match, so the bench takes each at its own (OH-543)"
         ),
     },
 }
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 1f4668d5..53eb7ad6 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -90,6 +90,10 @@
 // both and a pad is "low" only where both say so. `volts` carries the first,
 // the lowest the pad can sit at. Pull-downs are not modelled.
 //
+// **Two pull-ups of one chip need not match** (OH-543): the datasheet gives
+// each pin its own and one range for all of them. What is said of a part is the
+// least over every mix of them, or a little less. See `solvesOf`.
+//
 // ## A push button is a join or nothing (OH-460)
 //
 // Held down, its two terminals are one net; up, they are two. It stamps no
@@ -162,6 +166,15 @@ export const LIT_AMPS = 5e-4;
 //: microamps, the least `milliamps` writes as anything.
 const FLOWING_AMPS = 1e-5;
 
+//: The most pulled-up nodes tried at every mix of their two ends for one part
+//: (OH-543): each doubles the solves. Past it a part is told less than its least.
+const MOST_MIXED = 4;
+
+//: The most pieces one pull-up's range is cut into to find where it turns diodes
+//: on and off (OH-543). Each such place takes about 30. Past it too a part is
+//: told less than its least.
+const MOST_HALVED = 200;
+
 //: Where the wiper stands, as a fraction of the element from lead A. **A
 //: stated constant, not a measurement**: the bench has no knob to turn yet,
 //: so the trimmer sits at the middle of its travel and this is the one line
@@ -406,18 +419,28 @@ function nets() {
 function groups(elements, on, fixed) {
   const whole = nets();
   const local = nets();
+  const links = [];
   for (const element of elements) {
     if (element.kind === "current") continue;
+    const free = !fixed.has(element.a) && !fixed.has(element.b);
+    if (free) links.push(element);
     if (element.kind === "diode" && !on[element.id]) continue;
     whole.join(String(element.a), String(element.b));
-    if (!fixed.has(element.a) && !fixed.has(element.b)) {
-      local.join(String(element.a), String(element.b));
-    }
+    if (free) local.join(String(element.a), String(element.b));
   }
   const ground = whole.find("0");
   return {
     decided: (node) => whole.find(String(node)) === ground,
     group: (node) => (fixed.has(node) ? null : local.find(String(node))),
+    //: Whether `one` can move `other`, through a diode that is off too, by a
+    //: way that does not run through `past` (OH-543).
+    around: (one, other, past) => {
+      const ways = nets();
+      for (const { a, b } of links) {
+        if (a !== past && b !== past) ways.join(String(a), String(b));
+      }
+      return ways.find(String(one)) === ways.find(String(other));
+    },
   };
 }
 
@@ -677,11 +700,15 @@ export function analyse(bench) {
     }
   }
 
-  // Every pull-up at one resistance, each stamped as a pad driven high is.
-  const pullUps = (ohms) => pulledAt.flatMap((where, index) => [
-    { kind: "resistor", id: `pull:${index}`, a: where, b: 0, ohms },
-    { kind: "current", id: `pulled:${index}`, a: 0, b: where, amps: supply.volts / ohms },
-  ]);
+  // The pull-ups, each stamped as a pad driven high is and all at one
+  // resistance, but where `mix` gives a node its own.
+  const pullUps = (most, mix) => pulledAt.flatMap((where, index) => {
+    const ohms = mix?.get(where) ?? most;
+    return [
+      { kind: "resistor", id: `pull:${index}`, a: where, b: 0, ohms },
+      { kind: "current", id: `pulled:${index}`, a: 0, b: where, amps: supply.volts / ohms },
+    ];
+  });
   const everything = [...elements, ...pullUps(supply.pullUpOhms)];
   const solved = solve({ nodes: count, elements: everything });
   // The same bench with every pull-up as strong as the datasheet lets it be.
@@ -737,24 +764,101 @@ export function analyse(bench) {
   // wired to a rail is in no group, and its pull-up moves nothing.
   const pulledGroups = new Set(pulledAt.map((where) => grouped.group(where))
     .filter((group) => group !== null));
-  // And between those two, 1 kohm apart on an AVR: an LED that starts to
-  // conduct partway can turn a part's current round and back, and neither end
-  // shows it (OH-520). It is a sample and not a proof: a turn narrower than a
-  // step is missed. A step that does not settle says nothing.
-  const range = [solved, strongest];
-  for (let step = 1; step < 30 && strongest !== solved; step++) {
-    const ohms = supply.pullUpMinOhms
-      + (supply.pullUpOhms - supply.pullUpMinOhms) * step / 30;
-    const between = solve({ nodes: count, elements: [...elements, ...pullUps(ohms)] });
-    if (between.ok) range.push(between);
-  }
-  // What a part carries at the pull-up that gives it least, so that "at least"
-  // holds with every pull-up at any one figure of those. Nothing, where two of
-  // them run it opposite ways: a pull-up between them leaves it none (OH-520).
-  const through = (id) => {
-    const amps = range.map((at) => at.amps[id] ?? 0);
-    if (Math.min(...amps) < 0 && Math.max(...amps) > 0) return 0;
-    return amps.reduce((least, one) => Math.abs(one) < Math.abs(least) ? one : least);
+  //: Whether a part joins a node to a rail above the supply.
+  const over = new Set(elements.filter(({ kind, volts }) =>
+    kind === "source" && volts > supply.volts).map(({ a }) => a));
+  const beside = elements.flatMap(({ a, b }) =>
+    (over.has(a) ? [b] : over.has(b) ? [a] : []));
+  const highest = Math.max(supply.volts, ...elements.flatMap(({ kind, volts }) =>
+    (kind === "source" ? [volts] : [])));
+  const above = (node) => beside.some((at) => grouped.around(at, node));
+  const { pullUpOhms: most, pullUpMinOhms: fewest = most } = supply;
+  //: **The mixes of pull-ups that can leave least from node `a` to node `b`**
+  //: (OH-543). Each pad has a resistor of its own, so two of one chip need not
+  //: match. A stronger one leaves less where it raises `b` by a way that does
+  //: not run through `a`, and more where it raises `a` by one that does not run
+  //: through `b`: each node a pad pulls is at whichever end leaves less.
+  //:
+  //: One that does both, or that a part joins to a rail above the supply, may
+  //: leave least at either end, and is in `both`.
+  const mixes = (a, b) => {
+    const worst = new Map();
+    const both = [];
+    for (const at of new Set(fewest === most ? [] : pulledAt)) {
+      const less = grouped.around(at, b, a);
+      const more = grouped.around(at, a, b);
+      if (above(at) ? less || more : less && more) both.push(at);
+      else if (less) worst.set(at, fewest);
+    }
+    return { worst, both };
+  };
+  //: `given` solved at the mixes one of which leaves least from `a` to `b`, or
+  //: null where one has no solution. **While the same diodes conduct, that is a
+  //: corner of the range**: a node's voltage is then one sum over another, each
+  //: linear in one over any one pull-up, and so is where a diode turns on. So the
+  //: same diodes at every corner conduct at every mix between, and nothing
+  //: between leaves less. Where they differ, one pad's range is halved until each
+  //: piece has the same at both ends or is under an ohm; an LED that turns on
+  //: partway can put the least there (OH-520).
+  //:
+  //: Two pads' cannot be, nor one's cut into too many, and `slack` is then how far
+  //: under any one of the mixes the least may be. Moving a pull-up is putting a
+  //: current into its node, at most the highest rail over it at one end less that
+  //: at the other, and resistors and diodes pass no more than was put in: 0.15 mA
+  //: a pad on an Uno.
+  const solvesOf = (given) => {
+    const done = new Map();
+    const at = (mix) => {
+      const key = JSON.stringify([...mix].sort(([one], [other]) => one - other));
+      if (!done.has(key)) {
+        done.set(key, solve({ nodes: count, elements: [...given, ...pullUps(most, mix)] }));
+      }
+      return done.get(key);
+    };
+    const alike = (found) => new Set(found.map(({ on }) => JSON.stringify(on))).size === 1;
+    return (a, b) => {
+      const { worst, both } = mixes(a, b);
+      const few = both.length <= MOST_MIXED;
+      const corners = (few ? both : []).reduce((some, node) => some.flatMap((mix) =>
+        [fewest, most].map((ohms) => new Map([...mix, [node, ohms]]))), [worst]);
+      const found = corners.map(at);
+      const margin = pulledAt.filter((node) => both.includes(node)).length
+        * highest * (1 / fewest - 1 / most);
+      let slack = 0;
+      if (!few || (both.length > 1 && !alike(found))) {
+        slack = margin;
+      } else if (!alike(found)) {
+        const pieces = [[fewest, most]];
+        for (const [low, high] of pieces) {
+          if (pieces.length > MOST_HALVED) {
+            slack = margin;
+            break;
+          }
+          const ends = [low, high].map((ohms) => at(new Map([...worst, [both[0], ohms]])));
+          found.push(...ends);
+          const middle = (low + high) / 2;
+          if (high - low > 1 && !alike(ends)) pieces.push([low, middle], [middle, high]);
+        }
+      }
+      return found.every(({ ok }) => ok) ? { found, slack } : null;
+    };
+  };
+  //: The least of what `read` takes from one over every mix, or less by the slack.
+  const leastOf = ({ found, slack }, read) => slack
+    ? Math.max(...found.map(read)) - slack : Math.min(...found.map(read));
+  const asWired = solvesOf(elements);
+  //: Whether any mix of the pull-ups may put more than `floor` through an
+  //: element, either way.
+  const carries = ({ id, a, b }, floor, among = asWired) =>
+    [among(a, b), among(b, a)].some((mixed) => !mixed
+      || mixed.found.some(({ amps }) => Math.abs(amps[id]) + mixed.slack > floor));
+  // What a part carries at the pull-ups that leave it least, so that "at least"
+  // holds whatever each of them is. Nothing, where some mix of them runs it the
+  // other way: another then leaves it none (OH-520).
+  const through = ({ id, a, b }) => {
+    const way = Math.sign(solved.amps[id]);
+    const mixed = way < 0 ? asWired(b, a) : asWired(a, b);
+    return mixed ? way * Math.max(0, leastOf(mixed, ({ amps }) => way * amps[id])) : 0;
   };
   //: A part's current in words.
   const carrying = (amps, index, names) => {
@@ -851,13 +955,14 @@ export function analyse(bench) {
         : "held down: its two terminals are joined" + (short ? `, and ${short}` : "");
       continue;
     }
+    const own = elements.filter(({ id }) =>
+      id === `part:${index}` || id.startsWith(`part:${index}:`));
     // **A three-terminal part's number is its busiest leg** (OH-126): the
     // two halves carry different currents whenever the wiper is wired, and
     // the smaller one under-reports what the part is doing.
     const signed = model?.kind === "potentiometer"
-      ? Math.max(Math.abs(through(`part:${index}:aw`)),
-                 Math.abs(through(`part:${index}:wb`)))
-      : through(`part:${index}`);
+      ? Math.max(...own.map((element) => Math.abs(through(element))))
+      : through(own[0]);
     // **A diode's current is signed and a resistor's is not**, and that is a
     // fact about the parts rather than a convenience. A diode has a forward
     // direction, so the sign of its current says whether it is being driven or
@@ -881,6 +986,16 @@ export function analyse(bench) {
       entry.reason = `${carrying(amps, index, names)}; too little to draw as lit`;
       continue;
     }
+    // **At rest is what a part is at every mix of the pull-ups** (OH-520,
+    // OH-543), and one that carries some at another is told neither that nor a
+    // figure.
+    if (amps <= LIT_AMPS && own.some((element) => carries(element, FLOWING_AMPS))) {
+      entry.drive = "off";
+      entry.reason = `its current depends on the ${supply.chip}'s pull-up, which may be ` +
+                     `anywhere from ${kilohms(supply.pullUpMinOhms)} to ` +
+                     `${kilohms(supply.pullUpOhms)}, so none is claimed`;
+      continue;
+    }
     if (model.kind !== "diode" && amps <= LIT_AMPS) {
       // **Its own sentence rather than the diode's, and the branch earns its
       // place by saying something different.** A resistor carries current
@@ -894,18 +1009,8 @@ export function analyse(bench) {
       // is `NaN`, `NaN < 0` is false, and the fallthrough printed the right
       // words by accident. A correctness resting on which way round somebody
       // wrote a comparison is not one, so the case is handled where it belongs.
-      //
-      // Not said where it carries some at one of the pull-ups' figures and has
-      // no minimum over them (OH-520).
-      const some = elements.some(({ id }) =>
-        (id === `part:${index}` || id.startsWith(`part:${index}:`))
-        && range.some((at) => Math.abs(at.amps[id]) > FLOWING_AMPS));
       entry.drive = "off";
-      entry.reason = some
-        ? `its current depends on the ${supply.chip}'s pull-up, which may be ` +
-          `anywhere from ${kilohms(supply.pullUpMinOhms)} to ` +
-          `${kilohms(supply.pullUpOhms)}, so none is claimed`
-        : "no current: both its leads are at the same voltage";
+      entry.reason = "no current: both its leads are at the same voltage";
       continue;
     }
     if (amps <= LIT_AMPS) {
```

## The patch once OH-500 is in

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 790f232f..9b1e8e1e 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -4264,3 +4264,292 @@ def test_a_trimmer_is_told_of_the_half_no_pull_up_turns_round(tmp_path):
     for ranged, most in got:
         assert "at least 0.09 mA" in ranged, got
         assert "at least 0.15 mA" in most, got
+
+
+def test_two_pads_whose_pull_ups_differ_are_each_taken_at_their_own(tmp_path):
+    """**Two pull-ups of one chip need not match** (OH-543). Section 14.1 gives
+    each pin a resistor of its own and Table 30-1 gives one range, 20 to 50
+    kohm, for any of them. Pin 2 has 10 kohm to ground, pin 3 has 20, and 1 kohm
+    joins them. It carries 0.03 mA into pin 2 with both at 50 kohm and 0.05 with
+    both at 20, and 0.01 mA the other way with pin 2's at 20 and pin 3's at 50,
+    so the "at least 0.03 mA" it was told is false.
+
+    With only one of them pulled up it keeps its figure, and so do the two to
+    ground, which every mix runs one way: their least is with both at 50. So does
+    10 kohm from pin 2 to ground alone, with pin 3 pulled up and joined to
+    nothing: 5 V over 60 kohm."""
+    got = run(tmp_path, PULL_BENCH + """
+        const parts = [ohms(1000), ohms(10000), ohms(20000)];
+        const wires = [...across("2", "3", 0), ...across("2", "GND", 1), ...across("3", "GND", 2)];
+        const at = (...names) => onUno(pulled(uno, ...names), parts, wires)
+          .parts.map(({reason}) => reason);
+        const alone = onUno(pulled(uno, "2", "3"), [ohms(10000)], across("2", "GND", 0));
+        console.log(JSON.stringify({both: at("2", "3"), two: at("2"), three: at("3"),
+                                    alone: alone.parts[0].reason}));
+    """)
+    assert "pull-up, which may be anywhere from 20 kohm to 50 kohm" in got["both"][0], got
+    assert "at least 0.10 mA" in got["both"][1] and "at least 0.05 mA" in got["both"][2], got
+    assert "at least 0.02 mA" in got["two"][0] and "at least 0.05 mA" in got["three"][0], got
+    assert "at least 0.08 mA" in got["alone"], got
+
+
+def test_a_part_between_two_pads_is_told_what_the_worst_mix_leaves_it(tmp_path):
+    """The figure is the least over the mixes of the two (OH-543). 4.7 kohm runs
+    from pin 2 to pin 3, which has 10 kohm to ground: the least is with pin 2's
+    pull-up at 50 kohm and pin 3's at 20, under what it is with both at either.
+    The ohms are a tenth of a real pull-up's, to be over what lights an LED,
+    where the bench states `amps` and not only words.
+
+    So it is with pin 8 high beside them, 10 kohm from pin 3, whose driver is
+    then taken at its strongest: that solve has the mixes too (`leastAmps`)."""
+    got = run(tmp_path, PULL_BENCH + """
+        const at = (pads, parts, wires) => analyse({
+          supply: {...UNO, pullUpOhms: 5000, pullUpMinOhms: 2000},
+          pads: pulled(pads, "2", "3"), parts: [ohms(470), ohms(1000), ...parts],
+          wires: [...across("2", "3", 0), ...across("3", "GND", 1), ...wires]}).parts[0].amps;
+        console.log(JSON.stringify([at(uno, [], []),
+          at(uno.concat([{name: "8", state: "high"}]), [ohms(10000)], across("8", "3", 2))]));
+    """)
+
+    def between(two, three, beside):
+        """What the 470 ohm carries: pin 3 held by its ways to the two rails."""
+        up = 1 / (two + 470) + 1 / three + beside
+        return (5 - 5 * up / (up + 1 / 1000)) / (two + 470)
+
+    for amps, beside in zip(got, (0, 1 / 10000)):
+        least = between(5000, 2000, beside)
+        assert least < min(between(5000, 5000, beside), between(2000, 2000, beside)) - 1e-5
+        assert abs(amps - least) < 1e-8, (got, least)
+
+
+def test_a_part_only_a_mix_of_pull_ups_drives_is_not_told_it_is_at_rest(tmp_path):
+    """**Alike, two pull-ups may leave a part nothing, and unlike they do not**
+    (OH-543). Pins 2 and 3 with 10 kohm to ground each are at one voltage while
+    their pull-ups match, so the 10 kohm between them was told "no current". So
+    was an LED from pin 2, which has 47 kohm to ground, to pin 3, which has 10:
+    it is driven only with pin 2's pull-up at 20 kohm and pin 3's at 50. The
+    third is the first with a part of no published model beside the 10 kohm,
+    which a mix drives too: what it takes nobody knows, so none is told a figure
+    or that it is at rest."""
+    got = run(tmp_path, PULL_BENCH + """
+        const none = {label: "buzzer", terminals: ["lead A", "lead B"]};
+        const ground = (first, one, other) => [ohms(one), ohms(other)].flatMap((_, index) =>
+          across(index ? "3" : "2", "GND", first + index));
+        const at = (parts, wires) => onUno(pulled(uno, "2", "3"), parts, wires)
+          .parts.map(({reason}) => reason);
+        console.log(JSON.stringify({
+          alike: at([ohms(10000), ohms(10000), ohms(10000)],
+                    [...across("2", "3", 0), ...ground(1)]),
+          led: at([LED, ohms(47000), ohms(10000)],
+                  [wire("2", 0, "anode"), wire("3", 0, "cathode"), ...ground(1)]),
+          blind: at([ohms(10000), ohms(10000), ohms(10000), none],
+                    [...across("2", "3", 0), ...ground(1), ...across("2", "3", 3)])}));
+    """)
+    for case in ("alike", "led"):
+        assert "so none is claimed" in got[case][0], got
+    for reason in got["blind"][:3]:
+        assert "real value could change what this one does" in reason, got
+
+
+def test_a_pad_that_feeds_both_ends_of_a_part_is_tried_at_both_ends(tmp_path):
+    """**Where a pad joins both of a part's nodes neither end of its pull-up is
+    the worst by the wiring alone** (OH-543), so each is tried at both, with every
+    other such pad. Pins 2 and 3 each reach the two ends of a 1 kohm, by 1 kohm
+    and by 47, crossed. Alike they leave it nothing and unlike they do not.
+
+    And between the ends, where a diode is in it: one pad through 1 kohm to each
+    end, with an LED at one of them that conducts partway, runs it one way at 50
+    kohm or 20 and the other between (OH-520's turn, by one pad). **With two such
+    pads the least may be with both between**, which no figures tried for one at a
+    time find, so where the LEDs differ from corner to corner a part is told 0.15
+    mA a pad under one of them, and nothing where that leaves nothing. So it is
+    past four such pads, because each doubles the solves."""
+    got = run(tmp_path, PULL_BENCH + """
+        const names = ["2", "3", "4", "5", "6"];
+        const pads = PADS.concat([...names, "8", "9"].map((name) => ({name, state: "input"})));
+        // The part, 8 to 9, then each pad's two ways to it, then to ground.
+        const at = (part, ways, down, led = []) => onUno(pulled(pads, ...names.slice(0, ways.length)),
+          [part, ...ways.flat(), ...down].map(ohms).concat(led.length ? [LED] : []),
+          [...across("8", "9", 0),
+           ...ways.flatMap((_, index) => [...across(names[index], "8", 1 + 2 * index),
+                                          ...across(names[index], "9", 2 + 2 * index)]),
+           ...across("8", "GND", 1 + 2 * ways.length), ...across("9", "GND", 2 + 2 * ways.length),
+           ...led.flatMap((node) => [wire(node, 3 + 2 * ways.length, "anode"),
+                                     wire("GND", 3 + 2 * ways.length, "cathode")])]).parts[0].reason;
+        console.log(JSON.stringify({
+          crossed: at(1000, [[1000, 47000], [47000, 1000]], [47000, 47000]),
+          partway: at(2200, [[1000, 1000]], [100000, 33000], ["8"]),
+          beside: at(100, [[150, 47000], [2200, 470]], [47000, 22000], ["9"]),
+          one: at(1000, [[1000, 47000]], [10000, 10000]),
+          four: at(1000, Array(4).fill([1000, 47000]), [10000, 10000]),
+          five: at(1000, Array(5).fill([1000, 47000]), [10000, 10000])}));
+    """)
+    for case in ("crossed", "partway", "beside", "five"):
+        assert "so none is claimed" in got[case], got
+    for case in ("one", "four"):
+        assert "at least 0." in got[case], got
+
+
+def test_an_led_that_turns_on_partway_through_the_pull_ups_is_reckoned_with(tmp_path):
+    """**The least a part carries may lie with every pull-up between its ends**
+    (OH-543). Each pad here has an LED to one end of the part and a resistor to
+    the other: a stronger pull-up takes from the part until its LED turns on and
+    adds to it after. By one pad 100 ohm is left 0.380 mA at 26.1 kohm and 0.392
+    at either end. By two, 100 ohm is left 0.032 at 26.7 and 26.6 kohm and 0.04 at
+    every mix with one of them at an end, and 560 ohm carries 0.017 at 32.8 and
+    32.8 but nothing worth a word at any of those: nothing is claimed of either,
+    both being under the 0.15 mA a pad that the least may be below a corner.
+    Where both LEDs are lit at every corner they are at every mix, and the least
+    is at a corner, so that much is still said."""
+    got = run(tmp_path, PULL_BENCH + """
+        const pads = PADS.concat(["2", "3", "8", "9"].map((name) => ({name, state: "input"})));
+        // The part, 8 to 9; 5V to 8; 8 and 9 to ground; and each pad to 9, with
+        // an LED from it to 8.
+        const at = (part, rail, down, other, ...ways) => {
+          const names = ["2", "3"].slice(0, ways.length);
+          return onUno(pulled(pads, ...names),
+            [...[part, rail, down, other, ...ways].map(ohms), ...names.map(() => LED)],
+            [...across("8", "9", 0), ...across("5V", "8", 1), ...across("8", "GND", 2),
+             ...across("9", "GND", 3), ...names.flatMap((name, index) => [
+               ...across(name, "9", 4 + index), wire(name, 4 + ways.length + index, "anode"),
+               wire("8", 4 + ways.length + index, "cathode")])]).parts[0].reason;
+        };
+        console.log(JSON.stringify({one: at(100, 4700, 220, 220, 22000),
+          less: at(100, 18000, 560, 560, 22000, 22000),
+          rest: at(560, 10000, 270, 1000, 27000, 27000),
+          lit: at(4700, 330, 2200, 680, 15000, 1500)}));
+    """)
+    assert got["one"].startswith(("at least 0.37 mA", "at least 0.38 mA")), got
+    for case in ("less", "rest"):
+        assert "so none is claimed" in got[case], got
+    assert "at least 0.7" in got["lit"], got
+
+
+def test_a_pull_up_a_higher_rail_pushes_back_is_taken_both_ways(tmp_path):
+    """**A pull-up lowers a node that a rail above the supply holds over it**
+    (OH-543), so there the wiring does not say which end leaves less. On an
+    ATmega328P run at 3.3 V, pin 2 has 2.2 kohm from 5 V and 10 kohm to
+    ground, at 4 V: a pull-up of 20 kohm leaves the 10 kohm less than one of
+    50."""
+    got = run(tmp_path, PULL_BENCH + """
+        const at = (most, fewest) => analyse({
+          supply: {...UNO, volts: 3.3, pullUpOhms: most, pullUpMinOhms: fewest},
+          pads: pulled(uno, "2"), parts: [ohms(10), ohms(1000)],
+          wires: [...across("5V", "2", 0), ...across("2", "GND", 1)]}).parts[1].amps;
+        console.log(JSON.stringify([at(500, 200), at(200, 200), at(500, 500)]));
+    """)
+    whole, fewest, most = got
+    assert fewest < most - 1e-5 and abs(whole - fewest) < 1e-9, got
+
+
+def test_pull_ups_that_light_other_leds_do_not_hide_a_part_past_its_maximum(tmp_path):
+    """**An LED carrying 37 mA at every mix is destroyed whatever the pull-ups
+    light beside it** (OH-543). It runs from 5 V to ground between two 22 ohm, and
+    each pad reaches both its ends, by an LED to one: which of those conduct
+    differs from corner to corner, so its least is not known exactly. It is known
+    to 0.15 mA a pad, that being all a pull-up can add or take: 5 V over 20 kohm
+    less 5 V over 50, and the mix it is measured from can be as far out again.
+    With no pad pulled up it carries (5 - 2.2) / (44 + 30) A.
+
+    So it is with five pads, whose mixes are not all solved, and on a chip run at
+    3.3 V, whose own supply the 5 V rail can hold a pad over."""
+    got = run(tmp_path, PULL_BENCH + """
+        const names = ["2", "3", "4", "5", "6"];
+        const pads = PADS.concat([...names, "8", "9"].map((name) => ({name, state: "input"})));
+        const at = (count, volts = 5, down = 22000) => {
+          const pulls = names.slice(0, count);
+          const parts = [LED, ohms(22), ohms(22)];
+          const wires = [wire("8", 0, "anode"), wire("9", 0, "cathode"),
+                         ...across("5V", "8", 1), ...across("9", "GND", 2)];
+          const put = (part, from, to) => {
+            const [a, b] = part === LED ? ["anode", "cathode"] : ["lead A", "lead B"];
+            wires.push(wire(from, parts.length, a), wire(to, parts.length, b));
+            parts.push(part);
+          };
+          for (const name of pulls) {
+            put(LED, name, "9"); put(ohms(down), name, "9"); put(ohms(47000), name, "8");
+          }
+          return analyse({supply: {...UNO, volts}, pads: pulled(pads, ...pulls),
+                          parts, wires}).parts[0];
+        };
+        console.log(JSON.stringify([[0, at(0)], [2, at(2)], [5, at(5)],
+                                    [2, at(2, 3.3, 68000)]]));
+    """)
+    alone = (5 - 2.2) / (22 + 22 + 30)
+    for pads, part in got:
+        assert part["destroyed"] and "Destroyed: at least 3" in part["reason"], got
+        least = alone - 2 * pads * 5 * (1 / 20000 - 1 / 50000)
+        assert least - 1e-6 < part["amps"] < alone + 1e-6, got
+
+
+def test_a_range_cut_into_too_many_pieces_does_not_put_out_a_lit_part(tmp_path):
+    """**The same with one pad and ten LEDs on it** (OH-543), each through 4.7
+    Mohm to a divider of its own, so that each turns on at its own place in the
+    one pull-up's range. Finding them all takes more pieces than are tried, and
+    the LED between the two 22 ohm carries 37 mA at any of them. No figure is
+    claimed for it, and none was before: it is still lit.
+
+    The 2.2 kohm of the second bench has one, less by what the pull-up can move:
+    the least of the mixes tried is 0.74 mA."""
+    got = run(tmp_path, PULL_BENCH + """
+        const between = (fixed, node, count, lowest, step) => {
+          const names = ["2", "8", "9"], parts = [], wires = [];
+          const put = (part, from, to) => {
+            const [a, b] = part === LED ? ["anode", "cathode"] : ["lead A", "lead B"];
+            wires.push(wire(from, parts.length, a), wire(to, parts.length, b));
+            parts.push(part);
+          };
+          for (const one of fixed) put(...one);
+          for (let n = 0; n < count; n++) {
+            const volts = lowest + step * (n + 0.5);
+            names.push(`m${n}`, `g${n}`);
+            put(LED, node, `m${n}`); put(ohms(4700000), `m${n}`, `g${n}`);
+            put(ohms(Math.round(1000 * (5 - volts) / volts)), "5V", `g${n}`);
+            put(ohms(1000), `g${n}`, "GND");
+          }
+          const pads = PADS.concat(names.map((name) => ({name, state: "input"})));
+          return onUno(pulled(pads, "2"), parts, wires).parts[0];
+        };
+        console.log(JSON.stringify([
+          between([[LED, "8", "9"], [ohms(22), "5V", "8"], [ohms(22), "9", "GND"],
+                   [ohms(100000), "2", "8"], [ohms(100000), "2", "9"],
+                   [ohms(68000), "2", "GND"]], "2", 10, 0.58, 0.06),
+          between([[ohms(2200), "8", "9"], [ohms(2200), "5V", "8"],
+                   [ohms(2200), "9", "GND"], [ohms(100), "2", "8"],
+                   [ohms(47000), "2", "9"]], "8", 14, 1.55, 0.005)]));
+    """)
+    lit, less = got
+    assert lit["drive"] == "lit" and "no current is claimed" in lit["reason"], lit
+    assert "at least" in less["reason"] and 0.0005 < less["amps"] < 0.0007, less
+
+
+def test_the_margin_under_a_corner_counts_every_pad_at_the_highest_rail(tmp_path):
+    """**What a part is told is no more than it carries with every pull-up at one
+    end** (OH-543), where an LED on one of four pads lights at some mixes and not
+    at others. Each pad moves the part by nearly its 0.15 mA, all the same way, so
+    a margin of one pad's is too little. On a chip run at 1.8 V they take from a
+    part near 5 V, and its own supply over the two pull-ups is too little too."""
+    got = run(tmp_path, PULL_BENCH + """
+        const names = ["2", "3", "4", "5"];
+        const pads = PADS.concat([...names, "8", "9"].map((name) => ({name, state: "input"})));
+        const at = (volts, fewest) => {
+          const own = volts === 5;
+          const [near, far] = own ? ["8", "9"] : ["9", "8"];
+          const parts = [ohms(10), ohms(own ? 2200 : 47), ohms(own ? 22 : 1000)];
+          const wires = [...across("8", "9"), ...across("5V", "8", 1), ...across("9", "GND", 2)];
+          for (const name of names) {
+            const series = own ? (name === "2" ? 18000 : 12000) : (name === "2" ? 68000 : 100);
+            wires.push(...across(name, near, parts.length),
+                       wire(own ? name : far, parts.length + 1, "anode"),
+                       wire(own ? far : name, parts.length + 1, "cathode"));
+            parts.push(ohms(series), LED);
+          }
+          return analyse({supply: {...UNO, volts, pullUpMinOhms: fewest},
+                          pads: pulled(pads, ...names), parts, wires}).parts[0];
+        };
+        console.log(JSON.stringify([5, 1.8].map((volts) =>
+          [20000, 50000].map((fewest) => at(volts, fewest)))));
+    """)
+    for ranged, weakest in got:
+        assert "at least" in ranged["reason"] and "at least" in weakest["reason"], got
+        assert ranged["amps"] < weakest["amps"], got
diff --git a/webui/boards/atmega328p.py b/webui/boards/atmega328p.py
index 2711d6d1..43303883 100644
--- a/webui/boards/atmega328p.py
+++ b/webui/boards/atmega328p.py
@@ -842,7 +842,10 @@ SUPPLY: dict[str, object] = {
         "pull_up_min_ohms": (
             "Table 30-1, the same row: Rpu min 20 kohm. The strongest pull-up the part may "
             "have, which a pad has to read low against before the bench calls "
-            "it low"
+            "it low. The range is any one pin's: section 14.1, page 84, 'All port "
+            "pins have individually selectable pull-up resistors with a "
+            "supply-voltage invariant resistance', and nothing there says two "
+            "pins of one chip match, so the bench takes each at its own (OH-543)"
         ),
     },
 }
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 2e88c94a..e3bec217 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -101,6 +101,10 @@
 // both and a pad is "low" only where both say so. `volts` carries the first,
 // the lowest the pad can sit at. Pull-downs are not modelled.
 //
+// **Two pull-ups of one chip need not match** (OH-543): the datasheet gives
+// each pin its own and one range for all of them. What is said of a part is the
+// least over every mix of them, or a little less. See `solvesOf`.
+//
 // ## A push button is a join or nothing (OH-460)
 //
 // Held down, its two terminals are one net; up, they are two. It stamps no
@@ -173,6 +177,15 @@ export const LIT_AMPS = 5e-4;
 //: microamps, the least `milliamps` writes as anything.
 const FLOWING_AMPS = 1e-5;
 
+//: The most pulled-up nodes tried at every mix of their two ends for one part
+//: (OH-543): each doubles the solves. Past it a part is told less than its least.
+const MOST_MIXED = 4;
+
+//: The most pieces one pull-up's range is cut into to find where it turns diodes
+//: on and off (OH-543). Each such place takes about 30. Past it too a part is
+//: told less than its least.
+const MOST_HALVED = 200;
+
 //: Where the wiper stands, as a fraction of the element from lead A. **A
 //: stated constant, not a measurement**: the bench has no knob to turn yet,
 //: so the trimmer sits at the middle of its travel and this is the one line
@@ -746,11 +759,15 @@ export function analyse(bench) {
     }
   }
 
-  // Every pull-up at one resistance, each stamped as a pad driven high is.
-  const pullUps = (ohms) => pulledAt.flatMap((where, index) => [
-    { kind: "resistor", id: `pull:${index}`, a: where, b: 0, ohms },
-    { kind: "current", id: `pulled:${index}`, a: 0, b: where, amps: supply.volts / ohms },
-  ]);
+  // The pull-ups, each stamped as a pad driven high is and all at one
+  // resistance, but where `mix` gives a node its own.
+  const pullUps = (most, mix) => pulledAt.flatMap((where, index) => {
+    const ohms = mix?.get(where) ?? most;
+    return [
+      { kind: "resistor", id: `pull:${index}`, a: where, b: 0, ohms },
+      { kind: "current", id: `pulled:${index}`, a: 0, b: where, amps: supply.volts / ohms },
+    ];
+  });
   const everything = [...elements, ...pullUps(supply.pullUpOhms)];
   const solved = solve({ nodes: count, elements: everything });
   // The same bench with every pull-up as strong as the datasheet lets it be.
@@ -800,13 +817,12 @@ export function analyse(bench) {
   //: part with no model only where it carries current. One that carries none
   //: has no voltage across it, so the same solution holds whatever its value.
   //: The floor is above what an off diode leaks through `OFF_OHMS`, nanoamps.
-  //: At either of the pull-ups' figures: one may light what the other does not
-  //: (OH-471), and what is stated is the least of both.
-  const noMinimum = (node, solves = [solved, strongest]) =>
+  //: At any mix of the pull-ups (OH-543): one may light what another does not.
+  const noMinimum = (node, among = asWired) =>
     blindPads.some((at) => grouped.moves(at, node))
-    || standIns.some(({ id, a, b }) =>
-      solves.some(({ amps }) => Math.abs(amps[id]) > 1e-7)
-      && (grouped.moves(a, node) || grouped.moves(b, node)));
+    || standIns.some((part) =>
+      (grouped.moves(part.a, node) || grouped.moves(part.b, node))
+      && carries(part, 1e-7, among));
   //: **What is left from node `a` to node `b` when other pins are stronger**
   //: (OH-500) **and other diodes drop less** (OH-515). `amps` was solved with
   //: every pin at its datasheet's worst and every diode at the top of its
@@ -830,7 +846,89 @@ export function analyse(bench) {
     kind === "source" && volts > supply.volts).map(({ a }) => a));
   const beside = elements.flatMap(({ a, b }) =>
     (over.has(a) ? [b] : over.has(b) ? [a] : []));
+  const highest = Math.max(supply.volts, ...elements.flatMap(({ kind, volts }) =>
+    (kind === "source" ? [volts] : [])));
   const above = (node) => beside.some((at) => grouped.moves(at, node));
+  const { pullUpOhms: most, pullUpMinOhms: fewest = most } = supply;
+  //: **The mixes of pull-ups that can leave least from node `a` to node `b`**
+  //: (OH-543). Each pad has a resistor of its own, so two of one chip need not
+  //: match. A stronger one leaves less where it raises `b` by a way that does
+  //: not run through `a`, and more where it raises `a` by one that does not run
+  //: through `b`: each node a pad pulls is at whichever end leaves less.
+  //:
+  //: One that does both, or that a part joins to a rail above the supply, may
+  //: leave least at either end, and is in `both`.
+  const mixes = (a, b) => {
+    const worst = new Map();
+    const both = [];
+    for (const at of new Set(fewest === most ? [] : pulledAt)) {
+      const less = grouped.around(at, b, a);
+      const more = grouped.around(at, a, b);
+      if (above(at) ? less || more : less && more) both.push(at);
+      else if (less) worst.set(at, fewest);
+    }
+    return { worst, both };
+  };
+  //: `given` solved at the mixes one of which leaves least from `a` to `b`, or
+  //: null where one has no solution. **While the same diodes conduct, that is a
+  //: corner of the range**: a node's voltage is then one sum over another, each
+  //: linear in one over any one pull-up, and so is where a diode turns on. So the
+  //: same diodes at every corner conduct at every mix between, and nothing
+  //: between leaves less. Where they differ, one pad's range is halved until each
+  //: piece has the same at both ends or is under an ohm; an LED that turns on
+  //: partway can put the least there (OH-520).
+  //:
+  //: Two pads' cannot be, nor one's cut into too many, and `slack` is then how far
+  //: under any one of the mixes the least may be. Moving a pull-up is putting a
+  //: current into its node, at most the highest rail over it at one end less that
+  //: at the other, and resistors and diodes pass no more than was put in: 0.15 mA
+  //: a pad on an Uno.
+  const solvesOf = (given) => {
+    const done = new Map();
+    const at = (mix) => {
+      const key = JSON.stringify([...mix].sort(([one], [other]) => one - other));
+      if (!done.has(key)) {
+        done.set(key, solve({ nodes: count, elements: [...given, ...pullUps(most, mix)] }));
+      }
+      return done.get(key);
+    };
+    const alike = (found) => new Set(found.map(({ on }) => JSON.stringify(on))).size === 1;
+    return (a, b) => {
+      const { worst, both } = mixes(a, b);
+      const few = both.length <= MOST_MIXED;
+      const corners = (few ? both : []).reduce((some, node) => some.flatMap((mix) =>
+        [fewest, most].map((ohms) => new Map([...mix, [node, ohms]]))), [worst]);
+      const found = corners.map(at);
+      const margin = pulledAt.filter((node) => both.includes(node)).length
+        * highest * (1 / fewest - 1 / most);
+      let slack = 0;
+      if (!few || (both.length > 1 && !alike(found))) {
+        slack = margin;
+      } else if (!alike(found)) {
+        const pieces = [[fewest, most]];
+        for (const [low, high] of pieces) {
+          if (pieces.length > MOST_HALVED) {
+            slack = margin;
+            break;
+          }
+          const ends = [low, high].map((ohms) => at(new Map([...worst, [both[0], ohms]])));
+          found.push(...ends);
+          const middle = (low + high) / 2;
+          if (high - low > 1 && !alike(ends)) pieces.push([low, middle], [middle, high]);
+        }
+      }
+      return found.every(({ ok }) => ok) ? { found, slack } : null;
+    };
+  };
+  //: The least of what `read` takes from one over every mix, or less by the slack.
+  const leastOf = ({ found, slack }, read) => slack
+    ? Math.max(...found.map(read)) - slack : Math.min(...found.map(read));
+  const asWired = solvesOf(elements);
+  //: Whether any mix of the pull-ups may put more than `floor` through an
+  //: element, either way.
+  const carries = ({ id, a, b }, floor, among = asWired) =>
+    [among(a, b), among(b, a)].some((mixed) => !mixed
+      || mixed.found.some(({ amps }) => Math.abs(amps[id]) + mixed.slack > floor));
   const leastAmps = (amps, a, b, read, own) => {
     //: How many times stronger each pin is taken, and the diodes taken better.
     const taken = new Map();
@@ -866,12 +964,11 @@ export function analyse(bench) {
       return element.kind === "current" ? { ...element, amps: element.amps * times }
                                         : { ...element, ohms: element.ohms / times };
     });
-    // At both of the pull-ups' figures, as `through` asks of what was solved.
-    const found = [supply.pullUpOhms, supply.pullUpMinOhms ?? supply.pullUpOhms]
-      .map((ohms) => solve({ nodes: count, elements: [...driven, ...pullUps(ohms)] }));
-    if (found.some((again) =>
-      !again.ok || noMinimum(a, [again]) || noMinimum(b, [again]))) return null;
-    const least = Math.min(...found.map(read));
+    // At the pull-ups that leave least, as `through` asks of what was solved.
+    const among = solvesOf(driven);
+    const mixed = among(a, b);
+    if (!mixed || noMinimum(a, among) || noMinimum(b, among)) return null;
+    const least = leastOf(mixed, read);
     return least > LIT_AMPS ? least : null;
   };
   //: Whether a part with no model may be what puts a voltage on a node
@@ -896,24 +993,13 @@ export function analyse(bench) {
   // wired to a rail is in no group, and its pull-up moves nothing.
   const pulledGroups = new Set(pulledAt.map((where) => grouped.group(where))
     .filter((group) => group !== null));
-  // And between those two, 1 kohm apart on an AVR: an LED that starts to
-  // conduct partway can turn a part's current round and back, and neither end
-  // shows it (OH-520). It is a sample and not a proof: a turn narrower than a
-  // step is missed. A step that does not settle says nothing.
-  const range = [solved, strongest];
-  for (let step = 1; step < 30 && strongest !== solved; step++) {
-    const ohms = supply.pullUpMinOhms
-      + (supply.pullUpOhms - supply.pullUpMinOhms) * step / 30;
-    const between = solve({ nodes: count, elements: [...elements, ...pullUps(ohms)] });
-    if (between.ok) range.push(between);
-  }
-  // What a part carries at the pull-up that gives it least, so that "at least"
-  // holds with every pull-up at any one figure of those. Nothing, where two of
-  // them run it opposite ways: a pull-up between them leaves it none (OH-520).
-  const through = (id) => {
-    const amps = range.map((at) => at.amps[id] ?? 0);
-    if (Math.min(...amps) < 0 && Math.max(...amps) > 0) return 0;
-    return amps.reduce((least, one) => Math.abs(one) < Math.abs(least) ? one : least);
+  // What a part carries at the pull-ups that leave it least, so that "at least"
+  // holds whatever each of them is. Nothing, where some mix of them runs it the
+  // other way: another then leaves it none (OH-520).
+  const through = ({ id, a, b }) => {
+    const way = Math.sign(solved.amps[id]);
+    const mixed = way < 0 ? asWired(b, a) : asWired(a, b);
+    return mixed ? way * Math.max(0, leastOf(mixed, ({ amps }) => way * amps[id])) : 0;
   };
   //: A part's current in words.
   const carrying = (amps, index, names) => {
@@ -1023,9 +1109,9 @@ export function analyse(bench) {
     // the smaller one under-reports what the part is doing.
     const [busiest] = elements
       .filter(({ id }) => id === `part:${index}` || id.startsWith(`part:${index}:`))
-      .sort((one, other) => Math.abs(through(other.id) && solved.amps[other.id])
-                          - Math.abs(through(one.id) && solved.amps[one.id]));
-    const signed = through(busiest.id);
+      .sort((one, other) => Math.abs(through(other) && solved.amps[other.id])
+                          - Math.abs(through(one) && solved.amps[one.id]));
+    const signed = through(busiest);
     // **A diode's current is signed and a resistor's is not**, and that is a
     // fact about the parts rather than a convenience. A diode has a forward
     // direction, so the sign of its current says whether it is being driven or
@@ -1079,6 +1165,18 @@ export function analyse(bench) {
       entry.reason = `${carrying(stated(), index, names)}; too little to draw as lit`;
       continue;
     }
+    // **At rest is what a part is at every mix of the pull-ups** (OH-520,
+    // OH-543), and one that carries some at another is told neither that nor a
+    // figure.
+    if (amps <= LIT_AMPS && elements.some((element) =>
+      (element.id === `part:${index}` || element.id.startsWith(`part:${index}:`))
+      && carries(element, FLOWING_AMPS))) {
+      entry.drive = "off";
+      entry.reason = `its current depends on the ${supply.chip}'s pull-up, which may be ` +
+                     `anywhere from ${kilohms(supply.pullUpMinOhms)} to ` +
+                     `${kilohms(supply.pullUpOhms)}, so none is claimed`;
+      continue;
+    }
     if (model.kind !== "diode" && amps <= LIT_AMPS) {
       // **Its own sentence rather than the diode's, and the branch earns its
       // place by saying something different.** A resistor carries current
@@ -1092,18 +1190,8 @@ export function analyse(bench) {
       // is `NaN`, `NaN < 0` is false, and the fallthrough printed the right
       // words by accident. A correctness resting on which way round somebody
       // wrote a comparison is not one, so the case is handled where it belongs.
-      //
-      // Not said where it carries some at one of the pull-ups' figures and has
-      // no minimum over them (OH-520).
-      const some = elements.some(({ id }) =>
-        (id === `part:${index}` || id.startsWith(`part:${index}:`))
-        && range.some((at) => Math.abs(at.amps[id]) > FLOWING_AMPS));
       entry.drive = "off";
-      entry.reason = some
-        ? `its current depends on the ${supply.chip}'s pull-up, which may be ` +
-          `anywhere from ${kilohms(supply.pullUpMinOhms)} to ` +
-          `${kilohms(supply.pullUpOhms)}, so none is claimed`
-        : "no current: both its leads are at the same voltage";
+      entry.reason = "no current: both its leads are at the same voltage";
       continue;
     }
     if (amps <= LIT_AMPS) {
```

**Note 2026-12-25:** Waits for OH-161 to give back its files, and for OH-471 and then OH-520 to land first. The local branches are `oh-543-owner` at 9b4f9364 (on `oh-520-owner`) and `oh-543-over-523-over-471` at ee2497c4 (on `oh-520-over-523-over-471`), and for later in the queue `oh-543-over-525-over-471` at 904363d1 and `oh-543-over-524-over-471` at d86bb365. Files: webui/static/circuit.js, tests/webui/test_circuit.py and webui/boards/atmega328p.py. OH-527 comes after it.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-471 to be done, OH-520 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, OH-465 to stop claiming webui/boards/atmega328p.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
