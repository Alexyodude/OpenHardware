---
id: OH-527
title: A part is told no current flows through it, though a stronger pin than the
  worst case gives it one
status: blocked
priority: P2
owner: worker/oh-527
created: '2026-12-25'
---

Found in OH-517 by its reviewer, and not in its code: it is so on master for every kind of part.

`analyse` in `webui/static/circuit.js` solves with each driven pin at its datasheet's worst drive, and calls a part "off" where that solve gives it no current. OH-500 checks what a stronger pin does to a current that is stated. Nothing checks what it does to one that is said not to flow.

On the Uno: pins 12 and 13 both outputs driven low, 231 ohm from 5V to each, and 5 ohm between the two pins. Both pins sink through the 45 ohm worst case, so the 5 ohm is "off", "no current: both its leads are at the same voltage". Let pin 12 sink at 25 ohm, which its datasheet allows, and the same part is "lit". An LED or a buzzer with no model between the pins is told the same kind of thing. After OH-517 the buzzer is told "no current, whatever this part conducts", which is false here.

With OH-471 it also happens with one pull-up: an LED from pad 11, an input with its pull-up on, through 5 ohm to GND, and 20 kohm from pad 11 to GND. At a 50 kohm pull-up the 5 ohm is told "no current: both its leads are at the same voltage". At 20 kohm, which the datasheet allows, it carries 0.03 mA.

What to change: say a part is off, or carries nothing, only where no allowed pin drive or pull-up gives it a current. Elsewhere say that a stronger pin could. The test is the first bench, which must fail on the code before, and one that keeps its answer: a part with both legs on one pad. The files are `webui/static/circuit.js` and `tests/webui/test_circuit.py`, which OH-161 claims. Take it after OH-500 and OH-517.

**Note 2026-12-25:** Skipped by the batch-oh-524 worker, no code changed. The fix is in analyse in webui/static/circuit.js with its test in tests/webui/test_circuit.py, and in-progress OH-161 claims both. It also goes after OH-500 and OH-517, both blocked, so it is not on master to build on. Take it once OH-161, OH-500 and OH-517 are done; touches stays empty until then.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files.

## Milestones

- [x] A test in tests/webui/test_circuit.py gives the bench above, pins 12 and 13 both low with 5 ohm between them: the 5 ohm is not told "off", and its reason says a stronger pin could drive a current through it. It fails on the code before
- [x] The same test, or one beside it, gives an LED and a part with no model between the two pins, and with OH-471 in, the pull-up bench: none is told that no current flows
- [x] A test gives benches that keep "off": both legs on one pad, one leg wired, and pins that no allowed drive makes differ
- [x] On random benches, no part is told it is off where a solve with pins at some allowed drive gives it a current
- [x] All of tests/webui passes with the change, over the patches it stands on and over the others waiting for the same files. Measured: it does over the patches it stands on. Over OH-471 there are 3 tests that fail, and the same 3 fail there without this change. OH-543, OH-491 and OH-493 were not tried
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master after the patches it stands on and its tests pass from it


## Where it stands, 2026-12-25

**The fix is written, tested and reviewed, and is not on master.** It is the patch below, and it goes on after OH-524's patch. OH-161 claims webui/static/circuit.js and tests/webui/test_circuit.py, so this ticket is `blocked` and claims nothing.

### What it does

- **The ticket's bench:** the 5 ohm between pins 12 and 13 is no longer "off". It is told "no current with every pin at its datasheet's worst case, but a stronger pin may drive one through it". So are an LED and a part with no model in its place.
- **A part that carries a little:** where a part carries too little to light it and a stronger pin could light it, it is told "too little current to light it with every pin at its datasheet's worst case, but a stronger pin may light it".
- **A chip whose drive is only typical,** as the ESP32-C3's is: the words are "at the ESP32-C3's typical drive, but a pin stronger or weaker than that may".
- **With OH-471,** the pull-up bench is no longer told that both leads are at the same voltage.
- **How:** `mayCarry` first finds how far apart any allowed drive can bring the part's two ends, from two solves that all the parts share: every high pin at its strongest with every low one at its weakest, and the other way round. Where that is not enough for a current, the part is "off". Else it solves the bench again for each direction of the current, with every pin at the strength that helps it most. A pin that helps by one way and harms by another is tried at both. A part is "off" where none of these solves gives it a current.
- **"Off" stays** for a part with both legs on one pad, one with one leg wired, an LED wired backwards to GND, a part between two high pins with no load, and the dark LEDs of a matrix up to 8 by 8.

### Answers it no longer gives

- A part whose pins would need more than 64 solves in one direction, and that the two solves above do not settle, is told that a stronger pin may drive a current, whether or not one can. So is one beside a part with no model that carries current.
- That is needless for 0 parts in 57,093 random benches, and with OH-471 for 82 in 46,831 and 59 in 40,404. No strength tried gave those a current. These counts, and the random benches below, are from the version before its solves were kept and reused; the version here gave the same answer on each of 64,121 more benches.

### What was run

- **tests/webui/test_circuit.py:** 120 pass, 151 over OH-471, and 154 over OH-471 and OH-520. Without the fix 6 of the 120 fail: 2 of the 3 new tests, and 4 older ones whose expected "off" a solve at an allowed drive shows to be false. The third new test, on LED matrices, holds an "off" that the first version of this fix lost.
- **Random benches,** each checked at other allowed drives: 57,093, and 66,439 with no part that has no model. No false "off" beyond what is listed under "Left as they are", and no false "too little current to light it". An earlier count on the code before gave 153 false in 3,000 benches, and 250 in 900 dense ones.
- **Random benches with pull-ups:** 46,831 and 51,169 over OH-471, and 40,404 and 45,733 over OH-471 and OH-520. None false. The code before gave 25 in 1,500.
- **Mutations:** 52 of 57 changes to the new lines fail a test, and 65 of 70 over OH-471, with OH-520 or without. The other 5 are the same on each. Four of them gave the same answers on every bench tried, and the fifth takes away the 1 microvolt that guards against rounding.
- **Every suite:** tests/webui gave 1,107 passed, 298 skipped and 4 expected failures. Over OH-471 it gave 1,101 passed and 3 failed, and over OH-471 and OH-520 1,104 passed and 3 failed. The same 3 fail there without this change: 2 in test_bench_board_change.py and 1 in test_bench_drive.py. They come with that stack, not with this. tests/rules gave 1,037 passed, 389 skipped and 2 expected failures.
- **Checkers:** the licence, delta, banned-symbol and board-claim checks pass. The layering, board-contract and part-schema ones are skipped, because there is no PICSimLab source here. `checkall.py` was not run as one command.
- **Review:** the first version was rejected for two faults: it lost a true "off" on larger matrices, and over OH-471 it said "no current" of currents up to 0.01 mA. Both are fixed. The commits named here were then approved by the same reviewer, a separate agent, with nothing critical or major.
- **Cost:** `analyse` takes 1.6 to 2.8 ms on LED matrices of 4 by 5 and 5 by 5, where it took 1.2 to 1.5 before. On 8 by 8 it takes 8 to 13 ms, where it took 6 to 8. These are medians of CPU time.

### Over the other waiting patches

- **OH-518** goes on top with no conflict: 121 pass.
- **OH-525:** its commits were replaced once more after the branches here were built, in one test only; circuit.js is the same. Take OH-525's own commit from the heads its ticket names, and only OH-527's from here.
- **OH-543** conflicts with this in circuit.js, and its tests merge cleanly. The order agreed with its session is OH-543 right after OH-520, and this one last. It was still in review when this was written (head 325fe17d on `oh-543-over-524-over-471`), so there is no branch over it. To resolve it: keep OH-543's `carries` and `solvesOf`, keep `solveWith` and `mayCarry` from here, and have `mayCarry` ask `solvesOf(given)(a, b)` for the pull-ups. That returns `{ found, slack }`, or null where nothing can be claimed. Take null, and any `slack` over 0, as "may", and take a least with its `leastOf`, never with `Math.min` over `found`.
- **OH-529** goes on in either order. Its commit 887bebaa, from the local branch `oh-529-over-527-at-9c221b5d`, cherry-picks onto `oh-527-owner` with no conflict, and 122 pass. That branch itself stands on an older head of this one, so take only the commit. Over OH-471 the cherry-pick conflicts, and no join was made.
- **OH-491 and OH-493:** not tried. OH-521's commit, which this one uses for `LEAKED_AMPS`, already conflicts on those branches, because they lack OH-514.

### Left as they are

- **OH-550:** an LED is told that nothing is driving it, though one with a lower drop would light. It is so on master too, and needs no pin.
- A current under 0.01 mA is told "no current: both its leads are at the same voltage", with OH-471 too. A 1 Mohm resistor from 5V to GND does this. No part on the page has such a value.
- "Too little current to light it" is said of a resistor too, where it carries a little and a stronger pin could make it more.
- Without OH-471, a part that carries under 0.5 mA with every pin at its worst can be told "no current: both its leads are at the same voltage". 20 kohm from 5V to a low pin does this, at 0.25 mA. It was so before this change, and OH-471 replaces that sentence. Until then a stronger pin can take such a part from under 0.01 mA to as much as 0.49 mA, and it is still told so.
- Two ends closer than 1 microvolt count as one voltage, against rounding. That can hide 0.01 mA in 0.1 ohm, and 0.0002 mA in 5 ohm.
- On an ESP32, some of the "may" answers need a pin thousands of times weaker than its typical drive, because its datasheet gives no worst case to stop at.
- With OH-471, a SAMD21's pad with its pull-up on, 20 kohm to GND and an LED from 3V3 is told that a stronger pull-up may drive a current through the LED. It cannot.
- Resistors and trimmers are solved at one end of their tolerance, here as before. OH-529 is about that.

### To land it

1. Land OH-524 and what it waits for, by the steps in their tickets. OH-521 goes before this one, because `LEAKED_AMPS` is from there.
2. Check that OH-161 no longer claims the files, then `python tools/tickets.py set OH-527 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
3. Cherry-pick the last commit of the local branch that fits what has landed:

   | Landed before it | Local branch | Commit |
   |---|---|---|
   | OH-524 and OH-521, without OH-471 | `oh-527-owner` | 27b6143f |
   | and OH-471 | `oh-527-over-471` | c854ed08 |
   | and OH-471 and OH-520 | `oh-527-over-520-over-471` | 49a3163a |

   Without OH-471, `git apply --3way` of the patch below does as well. Over OH-471 cherry-pick, because the pull-ups are in that version of `mayCarry` and not in the patch.
4. Run the suites and `python tools/checkall.py`.

**Note 2026-12-25:** Waits for OH-524 and OH-521, and what they wait for, to land, and for OH-161 to give back webui/static/circuit.js and tests/webui/test_circuit.py. OH-543 goes before it. The local branches are `oh-527-owner` at 27b6143f, `oh-527-over-471` at c854ed08 and `oh-527-over-520-over-471` at 49a3163a. No other file is needed. There is no simplify step, screenshot tool or ticket sync in this repository, so none was run.

## The patch

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 32a44c9e..9fc8fc60 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -1488,7 +1488,8 @@ def test_a_resistor_on_the_weakest_pin_is_still_well_clear_of_the_threshold(tmp_
     220 Ω resistor and an LED on it. 1.1 V across 330 + 231 + 30 Ω is 1.86 mA,
     nearly four times the threshold and still inside the 2 mA the part is rated
     for, so nothing is warned about either. Crossing the threshold takes eight
-    resistors in series, which nobody wires by accident.
+    resistors in series, which nobody wires by accident, and ten before no
+    stronger pin could light it either (OH-527).
     """
     got = run(tmp_path, """
         const xiao = {chip: "SAMD21", volts: 3.3, sourceOhms: 330.0,
@@ -1496,7 +1497,7 @@ def test_a_resistor_on_the_weakest_pin_is_still_well_clear_of_the_threshold(tmp_
         const pads = [{name: "D10", state: "high"},
                       {name: "D9", state: "input"},
                       {name: "GND", state: "unknown"}];
-        const chain = (count) => {
+        const chain = (count, more) => {
           const parts = Array.from({length: count}, () => RESISTOR).concat([LED]);
           const wires = [{pad: "D10", part: 0, terminal: "lead A"}];
           for (let at = 1; at < count; at++) {
@@ -1506,9 +1507,10 @@ def test_a_resistor_on_the_weakest_pin_is_still_well_clear_of_the_threshold(tmp_
           wires.push({pad: "D9", part: count - 1, terminal: "lead B"},
                      {pad: "D9", part: count, terminal: "anode"},
                      {pad: "GND", part: count, terminal: "cathode"});
-          return analyse({supply: xiao, pads, parts, wires}).parts[count];
+          return analyse({supply: {...xiao, ...more}, pads, parts, wires}).parts[count];
         };
-        console.log(JSON.stringify({one: chain(1), eight: chain(8),
+        console.log(JSON.stringify({one: chain(1), eight: chain(8), ten: chain(10),
+                                    real: chain(8, {sourceOhms: 200}),
                                     lit: LIT_AMPS, rated: xiao.ratedAmps}));
     """)
     # `rel=1e-6` rather than the `1e-9` the other cases use, because this one
@@ -1524,9 +1526,13 @@ def test_a_resistor_on_the_weakest_pin_is_still_well_clear_of_the_threshold(tmp_
     assert got["one"]["amps"] > 3.5 * got["lit"]
     assert got["one"]["amps"] < got["rated"]
     # And eight of them in series is where it finally goes dark, which is the
-    # other half of the claim: the margin is large but it is not infinite.
-    assert got["eight"]["drive"] == "off"
-    assert got["eight"]["amps"] is None
+    # other half of the claim: the margin is large but it is not infinite. It is
+    # "off" only from ten: a pin of 200 ohms lights it through eight.
+    assert got["eight"]["drive"] == "unanswerable", got["eight"]
+    assert got["eight"]["reason"].startswith("too little current to light it")
+    assert got["real"]["drive"] == "lit", got["real"]
+    assert got["ten"]["drive"] == "off", got["ten"]
+    assert got["eight"]["amps"] is None and got["ten"]["amps"] is None
 
 
 # --- two parts cannot be joined to each other, and the page says so (OH-84) --
@@ -1977,7 +1983,7 @@ def test_a_part_beside_one_with_no_model_is_not_told_why_it_is_off(tmp_path):
     # The real values that made the old answers false.
     assert got["real"]["forward"][0]["drive"] == "damaged", got["real"]
     assert "3.28 V above" in got["real"]["turned"][0]["reason"], got["real"]
-    assert got["out"]["drive"] == "off", got["out"]
+    assert got["out"]["reason"].startswith("no current with every pin"), got["out"]
     assert got["behind"]["drive"] == "lit", got["behind"]
     assert "nothing is driving it" in got["under"][0]["reason"], got["under"]
     assert "0.82 V above" in got["under"][1]["reason"], got["under"]
@@ -2049,7 +2055,7 @@ def test_a_part_with_no_model_hides_only_what_its_value_could_change(tmp_path):
         assert said["parts"][1]["amps"] is None, said
 
     real = got["real"]["parts"]
-    assert real[1]["drive"] == "off", real
+    assert real[1]["reason"].startswith("no current with every pin"), real
     for said in got["some"]:
         rails, reached, buzzer, fed, resistor = said["parts"]
         assert rails == alone, said
@@ -2524,6 +2530,224 @@ def test_a_part_with_no_model_stands_in_between_every_pair_of_its_legs(tmp_path)
     assert got["noWayBack"]["parts"][0]["drive"] == "off", got["noWayBack"]
 
 
+def test_no_part_is_told_no_current_flows_where_a_stronger_pin_gives_it_one(tmp_path):
+    """**Two pins that hold a part level need not be equally strong** (OH-527).
+    Pins 12 and 13 both low, 231 ohm from 5V to each and 5 ohm between them:
+    both sink through the 45 ohm worst case, so the 5 ohm was "off", "both its
+    leads are at the same voltage". At 25 ohm, which the datasheet allows pin
+    12, it is lit. So it was with a trimmer there, a part with no model ("no
+    current, whatever this part conducts"), an LED either way round behind
+    smaller resistors, and two high pins that each feed a load.
+
+    An ESP32's pins are stated only as typical, so there a weaker one counts
+    too: a low one lights an LED from it to GND that it holds under its drop at
+    the typical figure. And a part between two pins that each reach both of
+    its ends, by resistors of their own, is tried with each of them either way.
+
+    It is still "off" where no allowed drive gives a current: both leads on one
+    pad, one on a dead end, two high pins with no load, two rails, an LED
+    backwards, or one that not even a perfect pin lifts past its drop."""
+    got = run(tmp_path, """
+        const ohms = (value) => ({...RESISTOR, model: {kind: "resistor", ohms: value}});
+        const none = {label: "X", terminals: ["lead A", "lead B"], model: null};
+        const three = {label: "X", terminals: ["1", "2", "3"], model: null};
+        // Each row is a part and the pads its leads are on, an LED's anode first.
+        const say = (level, rows, supply = UNO, pads = PADS) => analyse({supply,
+          pads: pads.map((pad) => (["12", "13"].includes(pad.name)
+            ? {...pad, state: level} : pad)),
+          parts: rows.map(([part]) => part),
+          wires: rows.flatMap(([part, ...ends], index) => ends.map((pad, end) => ({
+            pad, part: index, terminal: part === LED ? ["anode", "cathode"][end]
+                                                     : part.terminals[end]}))),
+        }).parts[0];
+        const between = (part, load, supply) => say("low",
+          [[part, "12", "13"], [ohms(load), "5V", "12"], [ohms(load), "5V", "13"]], supply);
+        //: The Uno with one of the two pins stronger than the worst case.
+        const real = (bench, value = 25) => ["12", "13"].map((name) => bench(
+          {...UNO, pins: {[name]: {sinkOhms: value, sourceOhms: value}}}).drive);
+
+        const benches = {
+          resistor: (supply) => between(ohms(5), 231, supply),
+          led: (supply) => between(LED, 20, supply),
+          turned: (supply) => say("low", [[LED, "13", "12"], [ohms(20), "5V", "12"],
+                                          [ohms(20), "5V", "13"]], supply),
+          high: (supply) => say("high", [[ohms(5), "12", "13"], [ohms(231), "12", "GND"],
+                                         [ohms(231), "13", "GND"]], supply),
+          trimmer: (supply) => between(
+            {...POT, model: {...POT.model, ohms: 5}}, 231, supply),
+        };
+        // Pin 12 by 10 ohm to one end and 1 kohm to the other, and 13 the other way.
+        benches.both = (supply) => say("low", [[ohms(5), "j", "k"],
+          [ohms(10), "12", "j"], [ohms(1000), "12", "k"],
+          [ohms(10), "13", "k"], [ohms(1000), "13", "j"],
+          [ohms(231), "5V", "j"], [ohms(231), "5V", "k"]], supply);
+        const each = (told) => Object.fromEntries(Object.entries(benches)
+          .map(([name, bench]) => [name, told(bench, name)]));
+
+        // 1.55 V across the LED at the typical 35.4 ohm, and 2.75 at 200.
+        const c3 = (part, pull, supply) => say("low", [[part, "D9", "GND"],
+          [ohms(pull), "3V3_OUT", "D9"]], supply, XIAO);
+
+        console.log(JSON.stringify({
+          told: each((bench) => bench()),
+          real: each((bench, name) => real(bench, ["led", "turned"].includes(name) ? 5 : 25)),
+          none: between(none, 231),
+          // The leg between the other two leads nowhere.
+          three: say("low", [[three, "12", "j", "13"], [ohms(231), "5V", "12"],
+                             [ohms(231), "5V", "13"]]),
+          typical: c3(LED, 40, C3), worst: c3(LED, 40, {...C3, typical: false}),
+          weak: c3(LED, 40, {...C3, sinkOhms: 200}),
+          off: {
+            onePad: say("low", [[ohms(5), "12", "12"],
+              [ohms(231), "5V", "12"]]),
+            onePadBlind: say("low", [[none, "12", "12"], [ohms(231), "5V", "12"]]),
+            deadEnd: say("low", [[ohms(5), "12", "j"], [ohms(231), "5V", "12"]]),
+            unloaded: say("high", [[ohms(5), "12", "13"]]),
+            unloadedBlind: say("high", [[none, "12", "13"]]),
+            ground: say("low", [[ohms(5), "12", "GND"]]),
+            backwards: say("high", [[LED, "GND", "12"], [ohms(231), "12", "GND"]]),
+            under: between(LED, 231),
+          },
+        }));
+    """)
+    for name, part in {**got["told"], "none": got["none"],
+                       "three": got["three"]}.items():
+        assert part["drive"] == "unanswerable", (name, part)
+        assert part["amps"] is None and part["warning"] is None, (name, part)
+        assert part["reason"] == (
+            "no current with every pin at its datasheet's worst case, but a "
+            "stronger pin may drive one through it"), (name, part)
+    # The drives that made the old answers false.
+    for name, drives in got["real"].items():
+        assert "lit" in drives, (name, drives)
+
+    assert got["typical"]["reason"] == (
+        "no current at the ESP32-C3's typical drive, but a pin stronger or "
+        "weaker than that may drive one through it"), got["typical"]
+    assert got["weak"]["drive"] == "lit", got["weak"]
+    assert got["worst"]["drive"] == "off", got["worst"]
+
+    for name, part in got["off"].items():
+        assert part["drive"] == "off" and part["amps"] is None, (name, part)
+
+
+def test_each_strength_a_pin_may_have_is_tried_before_a_part_is_off(tmp_path):
+    """**Which pins are taken stronger, and which weaker** (OH-527). One pin
+    level with a divider is enough, and the current it can start runs one way
+    only, so a part is tried both ways round. A current too small to light
+    anything is still one. And an ESP32's high pin, held above its own supply
+    by a resistor to 5V, *lowers* its node when it is stronger: the LED there
+    lights with that pin weaker and the other stronger, and not with both of
+    them either.
+
+    A buzzer behind an LED and another buzzer carries nothing at the 1 kohm
+    stood in for the other, and would at 1 ohm, so it is not off either. Nor is
+    1 Mohm that one buzzer sets level with a divider: at 1 kohm the strongest
+    pin leaves it 0.03 uA, and at 1 ohm over 3.
+
+    Nine high pins that each reach one end of an LED held backwards are one
+    try and not 512, and it stays "off"; so does a part between two such pins
+    that each reach both of its ends, with no load to set them apart, however
+    many there are. With one, past `MAX_TRIES` of them nothing is claimed."""
+    got = run(tmp_path, """
+        const ohms = (value) => ({...RESISTOR, model: {kind: "resistor", ohms: value}});
+        const none = {label: "X", terminals: ["lead A", "lead B"], model: null};
+        const rails = ["5V", "3V3", "GND"].map((name) => ({name, state: "unknown"}));
+        // Each row is a part and the pads its leads are on, an LED's anode first.
+        const say = (states, rows, supply = UNO) => analyse({supply,
+          pads: [...Object.entries(states).map(([name, state]) => ({name, state})),
+                 ...rails],
+          parts: rows.map(([part]) => part),
+          wires: rows.flatMap(([part, ...ends], index) => ends.map((pad, end) => ({
+            pad, part: index, terminal: part === LED ? ["anode", "cathode"][end]
+                                                     : part.terminals[end]}))),
+        }).parts[0];
+
+        // A divider as strong as pin 12 is at its worst.
+        const level = [[ohms(231), "5V", "12"], [ohms(231), "5V", "j"],
+                       [ohms(45), "j", "GND"]];
+        // 1 V on pin 12 and on the divider, and `none` between them.
+        const behind = [[LED, "k", "m"], [none, "12", "k"], [ohms(200), "k", "j"],
+          [ohms(10), "12", "GND"], [ohms(40), "5V", "j"], [ohms(10), "j", "GND"]];
+        const above = (weaker = 1, stronger = 1) => say({D8: "high", D9: "low"},
+          [[LED, "D8", "b"], [ohms(40), "5V", "D8"], [ohms(100), "5V", "b"],
+           [ohms(233), "b", "GND"], [ohms(118), "b", "D9"]],
+          {...C3, pins: {D8: {...C3, sourceOhms: C3.sourceOhms * weaker},
+                         D9: {...C3, sinkOhms: C3.sinkOhms / stronger}}});
+
+        const pins = (many) => Array.from({length: many}, (_, index) => `p${index}`);
+        const high = (many) => Object.fromEntries(pins(many).map((name) => [name, "high"]));
+        const between = (value, many, ...loads) => say(high(many),
+          [[ohms(value), "j", "k"], ...loads,
+           ...pins(many).flatMap((name) => [[ohms(100), name, "j"], [ohms(100), name, "k"]])]);
+
+        console.log(JSON.stringify({
+          told: {
+            into: say({12: "low"}, [[ohms(5), "12", "j"], ...level]),
+            outOf: say({12: "low"}, [[ohms(5), "j", "12"], ...level]),
+            tiny: say({12: "low", 13: "low"}, [[ohms(1e5), "12", "13"],
+              [ohms(231), "5V", "12"], [ohms(231), "5V", "13"]]),
+            // 0.1 mA through it, and under 0.1 mV across it.
+            slight: say({12: "low", 13: "low"}, [[ohms(0.1), "12", "13"],
+              [ohms(5e4), "5V", "12"], [ohms(5e4), "5V", "13"]]),
+            behind: say({12: "high"}, [[none, "m", "GND"], ...behind]),
+            turned: say({12: "high"}, [[none, "GND", "m"], ...behind]),
+            fed: say({12: "high"}, [[ohms(1e6), "j", "k"], [none, "12", "j"],
+              ...["12", "j", "k"].map((pad) => [ohms(10), pad, "GND"]),
+              ...["j", "k"].map((pad) => [ohms(40), "5V", pad])]),
+            above: above(),
+            tooMany: between(5, 7, [ohms(231), "j", "GND"], [ohms(231), "k", "GND"]),
+          },
+          drives: [above(1e6, 1e6), above(1, 1e6), above(1e6, 1e-6)].map((part) => part.drive),
+          off: {
+            backwards: say(high(9), [[LED, "GND", "p0"], [ohms(231), "p0", "GND"],
+              ...pins(9).slice(1).map((name) => [ohms(100), name, "p0"])]),
+            across: between(5, 2), acrossMany: between(5, 7),
+            tiny: between(1e5, 7, [ohms(231), "j", "GND"]),
+            loop: say({12: "high"}, [[ohms(100), "12", "j"], [ohms(1e6), "12", "j"]]),
+            little: say({12: "high"}, [[ohms(231), "12", "j"], [ohms(231), "j", "5V"],
+              [ohms(1000), "12", "GND"]]),
+            aside: say(high(4), [[ohms(5), "j", "k"], [ohms(100), "j", "m"],
+              [ohms(100), "k", "m"], [ohms(231), "m", "GND"],
+              ...pins(4).map((name) => [ohms(100), name, "m"])]),
+          },
+        }));
+    """)
+    for name, part in got["told"].items():
+        assert part["drive"] == "unanswerable", (name, part)
+        assert part["reason"].startswith("no current "), (name, part)
+        assert part["reason"].endswith(" may drive one through it"), (name, part)
+    assert got["drives"][0] == "lit" and "lit" not in got["drives"][1:], got["drives"]
+    for name, part in got["off"].items():
+        assert part["drive"] == "off", (name, part)
+
+
+def test_a_dark_led_of_a_matrix_is_still_off(tmp_path):
+    """**Every pin of a multiplexed display reaches both ends of a dark LED**
+    (OH-527), so nine of them are more than `MAX_TRIES` tries. None is needed:
+    no strength of any pin gets the anode far enough above the cathode. Four
+    rows with 231 ohm in each and five columns, row 0 high and column 0 low:
+    the LED between those two is lit, and the other nineteen are off."""
+    got = run(tmp_path, """
+        const pins = ["2", "3", "4", "5", "6", "7", "8", "9", "10"];
+        const rows = pins.slice(0, 4), columns = pins.slice(4);
+        const leds = rows.flatMap((_, row) => columns.map((column) => [row, column]));
+        const {parts} = analyse({supply: UNO,
+          pads: pins.map((name) => ({name,
+            state: name === rows[0] || rows.indexOf(name) < 0 && name !== columns[0]
+              ? "high" : "low"})),
+          parts: [...leds.map(() => LED), ...rows.map(() => RESISTOR)],
+          wires: [...rows.map((pad, row) => ({pad, part: leds.length + row, terminal: "lead A"})),
+            ...leds.flatMap(([row, pad], part) => [
+              {pad, part, terminal: "cathode"},
+              {from: {part: leds.length + row, terminal: "lead B"}, part, terminal: "anode"}])],
+        });
+        console.log(JSON.stringify(parts.slice(0, leds.length)));
+    """)
+    assert got[0]["drive"] == "lit", got[0]
+    assert [part["drive"] for part in got[1:]] == ["off"] * 19, got
+
+
 # --- the first three-terminal part (OH-126) ----------------------------------
 
 
@@ -3019,7 +3243,7 @@ def test_a_bench_that_does_not_solve_and_a_board_that_reads_nothing_carry_no_vol
 def test_a_typical_pin_beyond_a_diode_that_is_off_leaves_no_false_minimum(tmp_path):
     """**A pin moves a part through a diode that is off at its typical drive
     and lit at another** (OH-523). At the C3's typical figures the second LED
-    is off and the first carries 26.96 mA, which was told as "at least"; with
+    is dark and the first carries 26.96 mA, which was told as "at least"; with
     D10 at next to no resistance and D9's sink at twice its own, the second
     lights and the first carries 25.25 mA. It is told at least 23 mA, what is
     left with D10 so and D9 at next to no drive. The second LED is as good as
@@ -3050,7 +3274,7 @@ def test_a_typical_pin_beyond_a_diode_that_is_off_leaves_no_false_minimum(tmp_pa
         }));
     """)
     first, second, *_, rails = got["typical"]
-    assert second["drive"] == "off", second
+    assert second["reason"].startswith("no current at the ESP32-C3's typical"), second
     assert got["real"][1]["drive"] == "lit", got["real"][1]
     assert abs(got["real"][0]["amps"] - 0.02525) < 1e-5, got["real"][0]
     assert 0 < first["amps"] <= got["real"][0]["amps"], first
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 4bd3167f..aa7379dc 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -62,6 +62,11 @@
 // 6.3. So what is said of a part, and of a pin, is what is left with every
 // other diode that could take from it at the bottom of its bands.
 //
+// **And no current at the worst corner is not no current** (OH-527). Two pins
+// alike hold a part between them level, and one stronger than the other puts
+// a current through it. So a part is "off" where no strength its pins may have
+// gives it one, and elsewhere it is told what a stronger pin may do.
+//
 // ## Except through a pin whose drive is only typical (OH-161)
 //
 // An ESP32's datasheet guarantees no output corner -- its VOH and VOL are
@@ -175,6 +180,12 @@ export const OFF_OHMS = 1e9;
 //: it when it rounds down (OH-514).
 const LEAKED_AMPS = 1e-7;
 
+//: The most ways of setting the pins that are solved for one part before
+//: nothing is claimed of it instead (OH-527). Only a pin that moves both ends
+//: of a part by ways of their own doubles them, and a high one near a rail
+//: above the supply.
+const MAX_TRIES = 64;
+
 //: How many times the diode states may flip before this gives up. A
 //: piecewise-linear network settles in about as many passes as it has diodes;
 //: forty is far past that and short of a hang.
@@ -428,13 +439,14 @@ function groups(elements, on, fixed) {
   };
 }
 
-/** Whether the rest of the circuit joins the two ends of a stood-in element to
- *  each other. Where it does not, no value of its part carries a current from
- *  one to the other: the part's own other legs are no way back (OH-524). */
+/** Whether the rest of the circuit joins an element's two ends to each other.
+ *  Where it does not, no value of its part carries a current from one to the
+ *  other: a stood-in part's own other legs are no way back (OH-524). */
 function inLoop(element, elements) {
   const rest = nets();
   for (const other of elements) {
-    if (other.assumed !== element.assumed) rest.join(String(other.a), String(other.b));
+    if (other === element || (other.assumed && other.assumed === element.assumed)) continue;
+    rest.join(String(other.a), String(other.b));
   }
   return rest.find(String(element.a)) === rest.find(String(element.b));
 }
@@ -761,6 +773,18 @@ export function analyse(bench) {
     blindPads.some((at) => grouped.moves(at, node))
     || standIns.some((part) => carries(part, by)
       && (grouped.moves(part.a, node) || grouped.moves(part.b, node)));
+  //: The bench solved again with some pins that many times stronger, and some
+  //: diodes at the bottom of their bands.
+  const solveWith = (taken) => solve({ nodes: count, elements: elements.map((element) => {
+    const times = taken.get(element.id);
+    if (times === undefined) return element;
+    if (element.kind === "diode") {
+      return { ...element, volts: element.leastVolts ?? 0,
+               ohms: element.leastOhms ?? element.ohms / times };
+    }
+    return element.kind === "current" ? { ...element, amps: element.amps * times }
+                                      : { ...element, ohms: element.ohms / times };
+  }) });
   //: **What is left from node `a` to node `b` when other pins are stronger**
   //: (OH-500) **and other diodes drop less** (OH-515). `amps` was solved with
   //: every pin at its datasheet's worst and every diode at the top of its
@@ -810,20 +834,77 @@ export function analyse(bench) {
       if (less) taken.set(id, 1e6);
     }
     if (!taken.size) return amps;
-    const again = solve({ nodes: count, elements: elements.map((element) => {
-      const times = taken.get(element.id);
-      if (times === undefined) return element;
-      if (element.kind === "diode") {
-        return { ...element, volts: element.leastVolts ?? 0,
-                 ohms: element.leastOhms ?? element.ohms / times };
-      }
-      return element.kind === "current" ? { ...element, amps: element.amps * times }
-                                        : { ...element, ohms: element.ohms / times };
-    }) });
+    const again = solveWith(taken);
     if (!again.ok || noMinimum(a, again) || noMinimum(b, again)) return null;
     const least = read(again);
     return least > LIT_AMPS ? least : null;
   };
+  //: What `mayCarry` tries: each driven pin, and how many times stronger than
+  //: what was solved the strongest and the weakest drive allowed it may be.
+  const drives = bench.pads.filter(({ state }) => state === "high" || state === "low")
+    .map(({ name, state }) => ({ at: nodeOf(`pad:${name}`), high: state === "high",
+      ids: [`pin:${name}`, `drive:${name}`], strong: 1e6,
+      weak: supply.typical === true ? 1e-6 : 1 }));
+  //: The solves `mayCarry` starts from, kept because every part asks for the same.
+  const ends = new Map();
+  //: **Whether some allowed drive puts a current, of more than `floor`,
+  //: through an element** (OH-527). `solved` has every pin at its datasheet's
+  //: worst, and two pins that hold a part's ends level there need not be
+  //: equally strong. With no floor, any current counts that `carries` counts.
+  //:
+  //: `furthest` settles most of them, by two solves that every part shares. No
+  //: drive raises a node further than every high pin at its strongest with every
+  //: low one at its weakest, nor lowers it further than the other way round. So
+  //: where the end the current enters by cannot get far enough above the other,
+  //: there is none. Nothing is known of a node that a part with no model that
+  //: carries current moves, or a high pin near a rail above the supply, which
+  //: sinks where its node is above its own.
+  //:
+  //: Else each pin is solved again where it helps the current most: at its
+  //: strongest where it raises the end the current enters by, or lowers the
+  //: other, and at its weakest where it does the opposite. One that does both
+  //: by ways of their own is tried each way, and so is a high pin near a rail
+  //: above the supply. True as well where that is more tries than are worth
+  //: making, or where a part with no model carries current in one of them.
+  const mayCarry = (element, floor = 0) => {
+    const { id, a, b, ohms } = element;
+    if (a === b || !inLoop(element, elements)) return false;
+    const furthest = (up, node) => {
+      if (!ends.has(up)) {
+        ends.set(up, solveWith(new Map(drives.flatMap(({ high, ids, strong, weak }) =>
+          ids.map((one) => [one, high === up ? strong : weak])))));
+      }
+      const again = ends.get(up);
+      return again.ok && !noMinimum(node, again) ? again.volts[node]
+        : up ? Infinity : -Infinity;
+    };
+    const bounded = !drives.some(({ at, high }) => high && above(at));
+    const drop = element.kind === "diode" ? element.volts : 0;
+    const ways = element.kind === "diode" ? [[a, b]] : [[a, b], [b, a]];
+    return ways.some(([from, to]) => {
+      if (bounded && furthest(true, from) - furthest(false, to) - drop
+          <= Math.max(floor * ohms, 1e-6)) return false;
+      let tries = [[]];
+      for (const { at, high, ids, strong, weak } of drives) {
+        const [near, far] = high ? [from, to] : [to, from];
+        const helps = grouped.around(at, near, far);
+        const harms = grouped.around(at, far, near);
+        const either = high && above(at) && (helps || harms);
+        const times = [];
+        if (helps || either) times.push(strong);
+        if (harms || either) times.push(weak);
+        if (!times.length) continue;
+        tries = tries.flatMap((taken) => times.map((by) =>
+          [...taken, ...ids.map((one) => [one, by])]));
+        if (tries.length > MAX_TRIES) return true;
+      }
+      return tries.some((taken) => {
+        const again = solveWith(new Map(taken));
+        return !again.ok || noMinimum(a, again) || noMinimum(b, again)
+          || (floor ? Math.abs(again.amps[id]) > floor : carries(element, again));
+      });
+    });
+  };
   //: Whether a part with no model may be what puts a voltage on a node
   //: (OH-486). One in series with an off diode carries nothing, so it is
   //: none of `noMinimum`'s, but the volts across that diode are there only if it
@@ -866,6 +947,11 @@ export function analyse(bench) {
     if (least !== null) pinAmps.set(pad.name, least);
   }
 
+  //: What a part that only some allowed drive lights is told (OH-527).
+  const unless = supply.typical === true
+    ? `at the ${supply.chip}'s typical drive, but a pin stronger or weaker ` +
+      "than that may"
+    : "with every pin at its datasheet's worst case, but a stronger pin may";
   //: How many wired parts have one leg in mid-air. See `JUNCTION_NOTE`.
   let midAir = 0;
   //: Driven pins a surviving part warning names, so the bench-level pin note
@@ -955,6 +1041,8 @@ export function analyse(bench) {
             && [element.a, element.b].some((node) => noMinimum(node))))) {
         entry.reason = "no published electrical model for this part, so nothing " +
                        "says how well it conducts, if at all";
+      } else if (own.some((element) => mayCarry(element))) {
+        entry.reason = `no current ${unless} drive one through it`;
       } else {
         entry.drive = "off";
         entry.reason = "no current, whatever this part conducts: nothing here " +
@@ -974,6 +1062,18 @@ export function analyse(bench) {
                      "model, whose real value could change what this one does";
       continue;
     }
+    // **Off is what no allowed drive changes** (OH-527), not what the worst
+    // one gives: it is the worst for a part's own pins, and not for a pin that
+    // holds its other end level with them.
+    const flowing = amps > LEAKED_AMPS;
+    if (amps <= LIT_AMPS && elements.some((element) =>
+      (element.id === busiest.id || element.id.startsWith(`part:${index}:`))
+        && mayCarry(element, flowing ? LIT_AMPS : LEAKED_AMPS))) {
+      entry.reason = flowing
+        ? `too little current to light it ${unless} light it`
+        : `no current ${unless} drive one through it`;
+      continue;
+    }
     if (model.kind !== "diode" && amps <= LIT_AMPS) {
       // **Its own sentence rather than the diode's, and the branch earns its
       // place by saying something different.** A resistor carries current
```

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-500 to be done, OH-517 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
