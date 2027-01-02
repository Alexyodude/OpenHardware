---
id: OH-568
title: An LED is told nothing is driving it, though its resistors' tolerance could
  light it
status: blocked
priority: P2
owner: worker/oh-568
created: '2026-12-25'
---

Found in OH-550, which does the same for the drop of an LED, and measured on its change. `analyse` in webui/static/circuit.js solves each resistor and each half of a trimmer at the top of its tolerance band (`RESISTOR_ELECTRICAL` and `POT_ELECTRICAL` in tools/import_3d_model.py: 220 ohm +-5% as 231, 5 kohm +-10% as 5500), and `mayCarry` there varies the pins and the LEDs only. Across a divider the most voltage is with one resistor at its bottom and the other at its top, so an LED can be told "off" that those resistors can light.

Measured under node on the Uno supply the tests use: an LED (1.8 to 2.2 V) from a node to GND, 330 ohm +-5% from 5V to the node and 180 ohm +-5% from the node to GND. As the page solves it, 346.5 and 189 ohm, the node is at 1.76 V and the LED is told "no current: nothing is driving it". With the upper one at 313.5 ohm the node is at 1.88 V, over the 1.8 V the LED may need, and OH-550's own answer there is "a lower drop may light it". The page has only 220 ohm resistors and 5 kohm trimmers, so it is inferred that it takes several in series or side by side to get near the edge.

OH-529 is the same tolerance for the "at least" figures. Its patch brings the bottom of each band to circuit.js (`leastOhms`) and solves a resistance as a diode of no drop, which may serve here too.

Done when a test in tests/webui/test_circuit.py gives the 330 and 180 ohm bench and fails on the code before; one gives an LED that no value in the bands can light, which stays "off"; and random benches over the bands give no false "off". Take it after OH-529 and OH-550. Files it needs: webui/static/circuit.js, which OH-161 claims, and tests/webui/test_circuit.py, which OH-536 claims. So touches is empty and this waits for them.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by batch worker/batch-oh-568, no code changed. It needs webui/static/circuit.js, which OH-161 (in progress) claims, and tests/webui/test_circuit.py, which OH-536 (in progress) claims, both read with tickets owner today. It also says to go after OH-529 and OH-550, and both are still blocked.

**Note 2026-12-25:** Taken. webui/static/circuit.js is still OH-161's and tests/webui/test_circuit.py OH-536's, so nothing is claimed. The change is built and tested in a copy outside the repository, over the patches waiting for those files (OH-529 and OH-550 last).

## Milestones

- [x] A test in tests/webui/test_circuit.py gives the 330 and 180 ohm bench: the LED is not told "off", and its reason says a resistor at another value in its tolerance may light it. It fails on the code before
- [x] A test gives an LED that no value in the bands can light, which stays "off", and dark LEDs of a matrix with real resistors stay "off" too
- [x] On random benches solved at the ends of every resistor's, trimmer half's and LED's band and at points between, no LED is told it is off where one of those solves lights it, and no resistor or trimmer where one takes it from no current to some, with the count from before the change beside it
- [x] All of tests/webui passes with the change, or fails only where its base does, and tests/webui/test_circuit.py passes over the other branches waiting for the same files
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while its files are claimed, the patch in this ticket applies after the patches it stands on and its tests pass from it

## Where it stands, 2026-12-25

**The fix is written, tested and reviewed, and is not on master.** It is the patch below, and it goes on after OH-569's patch, over OH-529's. OH-161 claims webui/static/circuit.js and OH-536 claims tests/webui/test_circuit.py, so this ticket is `blocked` and claims nothing.

### What it does

- **The ticket's bench:** the LED is no longer "off". It is told "no current with every LED at its highest drop and with every resistance at the top of its tolerance, but a lower drop and another value in that tolerance together may light it". With an upper resistor whose band alone is enough, only the tolerance is named.
- **How:** `mayCarry` tried other pins and other drops, and now tries other resistances too: alone, with pins, with drops, and with both. The shortest list of causes that may light the part is the one it is told.
- **Which value is tried:** one that only helps the part's current is taken at the bottom of its band, one that only harms it stays at the top. That is `helping`, which OH-529 brought for the "at least" figures. One that does both is tried at each end.
- **Why the ends are enough:** in a linear network a current moves one way all along one resistance. So the ends settle it where no other diode that moves either end of the part can conduct. Where one can, a current is said to be possible.
- **A trimmer across two rails** is asked about as one resistance behind the voltage its wiper holds, because that voltage is the same at any value in its band. Its two halves taken apart gave a needless "may" to the plainest bench there is with a trimmer in it.
- **Found on the way:** a resistance is solved as a diode of no drop, and one with no current in it could be turned on and off by rounding until the solve gave up. The check that turns it now has a margin of 1e-9 V.
- **"Off" stays** for an LED no value in the bands can light, and for the dark LEDs of a matrix, with resistors in the rows and columns too.

### What was run

- **tests/webui/test_circuit.py:** 125 pass, 157 over OH-471, and 160 over OH-471 and OH-520. The new test fails on OH-569's code.
- **Random benches,** each part told "off" searched for values in its bands that give it a current:

  | Benches | Told "off" by OH-550's code | of those false | Told "off" now | of those false |
  |---|---|---|---|---|
  | any resistor values, 3,000 benches | 13,137 | 12 | 12,889 | 0 |
  | only 220 ohm and 5 kohm, 3,000 benches | 11,980 | 17 | 11,858 | 0 |

  696,242 different small benches, held to a second solver that shares no code with this one, gave no false "off" either. **What that count leaves out:** an LED counts as driven from the 0.5 mA that lights it, and a resistor or trimmer that already has a small current as the page solves it is counted apart. Such a part, under 0.5 mA, is still told "no current: both its leads are at the same voltage". In the architect's run of 12,000 benches that was 2,576 answers, and 3,200 before the change. OH-527's ticket names this fault as older than its own change and says OH-471 replaces the sentence. The third milestone above first said that no part at all is told so, which was more than was measured, and it is now worded as what was.

  The same first two searches over the two pull-up stacks, 1,400 benches each, gave 10 false before and none now. None of these benches has a pull-up.
- **Mutations:** all 44 changes made to the new lines fail a test, and the unchanged code passes the same run.
- **All of tests/webui:** 1,317 passed, 25 failed, 127 skipped and 4 expected failures, with compilers, models and a site build linked in. The same 25 fail on OH-569's code: they compare images with ones made by a compiler version that is not here. Without those links, over OH-471 1,112 passed and 3 failed, and over OH-471 and OH-520 1,115 and 3. The same 3 fail on both bases, and OH-569's ticket names them.
- **The whole suite:** passes. A first run had 4 failures, because the cores were still being built while it ran, and those files pass on a second run.
- **On master:** merged with master at 58864f4e there is no conflict, and tests/webui/test_circuit.py passes there.
- **Cost:** `analyse` takes longer, on a busy machine: 76 ms against 66 on average for random benches of 40 parts, and 294 against 215 at worst. A 4 by 4 matrix takes 27 ms against 6.
- **Review:** an opus critic agent approved the change, and then each commit made after it. By its own runs, two random searches of 9,479 and 8,062 benches had 305 and 416 false "off" before and none now, and no answer that a part is lit or damaged changed in 113,567 benches. It found the lost pull-up figure named below, a comment that claimed more than was measured, and that no test held which rule OH-569's question uses. All three are put right. The last commit changes two docstrings only, as it asked. A sonnet architect agent then checked the final commit by itself: 19 and 28 false "off" before and none now on seeds of its own, and the 44 changes caught.

### Answers it no longer gives

Some parts that no value lights lose their "off" for a "may". On the benches in the table above they went from 35 to 60 and from 20 to 32. On the small benches, 51 were without a trimmer and 2,217 with one. Most are a trimmer that is not across two rails, which is OH-625. The rest have another diode that may conduct, and are left as they are. The smallest of those: on a C3 with pin 12 high, an LED from a to b, another from b to 12, 220 ohm from GND to 12 and 220 from 12 to a.

### OH-569's two questions

- **Must a resistance solved as a diode count as a diode that changes state?** No. Counting them loses 0.27% more of the right "off" answers, and a search of about 1,470 parts where the two rules differ found none that is really driven. The review found none in 5,606 more. That is measured and not proved, and the comment in the code says so. One bench in the tests holds the choice.
- **Does the question about pins and resistances with no drops need its rule?** No. The rule is asked in the last question, which holds all three causes, so no part is told "off" without it.

### Over the other waiting patches

- **OH-471 and OH-520** needed resolving, and the branches below hold the result. They bring in OH-529's change as well, which had not been joined to OH-527 over those two before. In OH-520's code a part is now said to depend on a pull-up only where it was solved with next to no current, since a bench with no pull-up was told it depended on one.
- **A pull-up's small current is still told, over those two.** OH-529 asks about resistances for the "at least" figure, and `leastAmps` gave none that is under what lights an LED. So an LED and a 5% resistor on an Uno's pull-up lost its "at least 0.05 mA". A part that is not drawn as lit is now told any figure that is a current. Whoever joins OH-529 to OH-471 without this needs that line too.
- **OH-518** and **OH-546** go on top with no conflict: 126 and 125 pass.
- **OH-521** conflicts with OH-527's lines and OH-550's as it did before this. Both sides are kept.
- **OH-543** conflicts with OH-527 in the same function, before this as well. It goes before OH-527, by its ticket.
- **If this lands first, other tickets' tests need `ohmsLow`,** as OH-529's ticket says: a resistance in a test that states none may be next to nothing.
- **OH-623** goes on top of this one.

### Filed from this

OH-625: a trimmer that is not across two rails, with an LED no value of it can light, is told that one may.

Not filed, as the page cannot make one: a trimmer whose model says 0 ohm is told "at least NaN mA", before this change too.

### To land it

1. Land OH-529 and OH-569, and what they wait for, by the steps in their tickets.
2. Check that OH-161 no longer claims webui/static/circuit.js and OH-536 no longer claims tests/webui/test_circuit.py, then `python tools/tickets.py set OH-568 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
3. Cherry-pick the last three commits of the local branch that fits what has landed. The table names the latest of them:

   | Landed before it | Local branch | Commit |
   |---|---|---|
   | OH-529 and OH-569, without OH-471 | `oh-568-over-569-over-529` | e1135301 |
   | and OH-471 | `oh-568-over-569-over-529-over-471` | f393065a |
   | and OH-471 and OH-520 | `oh-568-over-569-over-529-over-520-over-471` | ddfbe948 |

   The lower two branches hold OH-529's change and this one in one commit, on the branches of OH-569. Where OH-529 has landed by itself over OH-471, take webui/static/circuit.js and the tests from there and keep what master has besides. Without OH-471, `git apply --3way` of the patch below does as well. `oh-568-owner` and `oh-568-over-569` are early versions: do not land them.
4. Build the cores (`python tools/build_core.py`), then run the suites and `python tools/checkall.py`.

**Note 2026-12-25:** Waits for OH-529 and OH-569 and what they wait for to land, for OH-161 to give back webui/static/circuit.js, and for OH-536 to give back tests/webui/test_circuit.py. The local branches are in the table above, `oh-568-over-569-over-529` at e1135301 first. No other file is needed. There is no simplify step, screenshot tool or ticket sync in this repository, so none was run.

## The patch

Against webui/static/circuit.js and tests/webui/test_circuit.py with OH-569's patch applied (local commit 9c8ccb6e).

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 69a8fe9e..614c6988 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -1514,7 +1514,7 @@ def test_a_resistor_on_the_weakest_pin_is_still_well_clear_of_the_threshold(tmp_
           return analyse({supply: {...xiao, ...more}, pads, parts, wires}).parts[count];
         };
         console.log(JSON.stringify({one: chain(1), eight: chain(8), ten: chain(10),
-                                    thirteen: chain(13),
+                                    fifteen: chain(15),
                                     real: chain(8, {sourceOhms: 200}),
                                     lit: LIT_AMPS, rated: xiao.ratedAmps}));
     """)
@@ -1532,15 +1532,17 @@ def test_a_resistor_on_the_weakest_pin_is_still_well_clear_of_the_threshold(tmp_
     assert got["one"]["amps"] < got["rated"]
     # And eight of them in series is where it finally goes dark, which is the
     # other half of the claim: the margin is large but it is not infinite. It is
-    # "off" only from thirteen: a pin of 200 ohms lights it through eight, and a
-    # 1.8 V LED lights through ten (OH-550), 1.5 V over 2,650 ohm being 0.57 mA.
+    # "off" only from fifteen: a pin of 200 ohms lights it through eight, a 1.8 V
+    # LED lights through ten (OH-550), 1.5 V over 2,650 ohm being 0.57 mA, and
+    # with no pin resistance and 209 ohm resistors one lights through fourteen
+    # (OH-568), 1.5 V over 2,926 ohm being 0.51 mA.
     assert got["eight"]["drive"] == "unanswerable", got["eight"]
     assert got["eight"]["reason"].startswith("too little current to light it")
     assert got["real"]["drive"] == "lit", got["real"]
     assert got["ten"]["drive"] == "unanswerable", got["ten"]
     assert got["ten"]["reason"].endswith("but a lower drop may light it")
-    assert got["thirteen"]["drive"] == "off", got["thirteen"]
-    assert all(got[one]["amps"] is None for one in ("eight", "ten", "thirteen"))
+    assert got["fifteen"]["drive"] == "off", got["fifteen"]
+    assert all(got[one]["amps"] is None for one in ("eight", "ten", "fifteen"))
 
 
 # --- two parts cannot be joined to each other, and the page says so (OH-84) --
@@ -2429,7 +2431,8 @@ def test_a_minimum_holds_when_another_pin_is_stronger_than_its_worst(tmp_path):
         const at = (part, terminal, pad) => ({pad, part, terminal});
         const link = (part, terminal, other, end) =>
           ({pad: null, part, terminal, from: {part: other, terminal: end}});
-        const ohms = (value) => ({...RESISTOR, model: {kind: "resistor", ohms: value, ohmsLow: value}});
+        const ohms = (value) =>
+          ({...RESISTOR, model: {kind: "resistor", ohms: value, ohmsLow: value}});
         const high = {13: "high", 12: "high"}, low = {13: "low", 12: "low"};
         const pair = [at(0, "anode", "13"), at(0, "cathode", "GND"),
                       at(1, "anode", "13"), at(1, "cathode", "GND"),
@@ -2569,7 +2572,7 @@ def test_a_part_with_no_model_is_not_told_whether_it_is_on(tmp_path):
                         terminals: ["negative", "positive"], model: null};
         const blank = {...buzzer, model: {kind: "buzzer"}};
         const ohms = (value) => ({label: "R", terminals: buzzer.terminals,
-                                  model: {kind: "resistor", ohms: value}});
+                                  model: {kind: "resistor", ohms: value, ohmsLow: value}});
         // Each row is a part and the pads its positive and negative are on.
         const say = (...rows) => analyse({supply: UNO, pads: PADS,
           parts: rows.map(([part]) => part),
@@ -2637,7 +2640,7 @@ def test_a_part_with_no_model_stands_in_between_every_pair_of_its_legs(tmp_path)
         const blank = (kind) => ({label: "3-leg part", terminals: ["1", "2", "3"],
                                   model: kind && {kind}});
         const ohms = (value) => ({label: "R", terminals: ["1", "2"],
-                                  model: {kind: "resistor", ohms: value}});
+                                  model: {kind: "resistor", ohms: value, ohmsLow: value}});
         // Each row is a part and the pads its terminals are on, in their order.
         const on = (supply) => (...rows) => analyse({supply, pads: PADS,
           parts: rows.map(([part]) => part),
@@ -2710,7 +2713,8 @@ def test_no_part_is_told_no_current_flows_where_a_stronger_pin_gives_it_one(tmp_
     pad, one on a dead end, two high pins with no load, two rails, an LED
     backwards, or one that not even a perfect pin lifts past its drop."""
     got = run(tmp_path, """
-        const ohms = (value) => ({...RESISTOR, model: {kind: "resistor", ohms: value}});
+        const ohms = (value) =>
+          ({...RESISTOR, model: {kind: "resistor", ohms: value, ohmsLow: value}});
         const none = {label: "X", terminals: ["lead A", "lead B"], model: null};
         const three = {label: "X", terminals: ["1", "2", "3"], model: null};
         // Each row is a part and the pads its leads are on, an LED's anode first.
@@ -2812,7 +2816,8 @@ def test_each_strength_a_pin_may_have_is_tried_before_a_part_is_off(tmp_path):
     that each reach both of its ends, with no load to set them apart, however
     many there are. With one, past `MAX_TRIES` of them nothing is claimed."""
     got = run(tmp_path, """
-        const ohms = (value) => ({...RESISTOR, model: {kind: "resistor", ohms: value}});
+        const ohms = (value) =>
+          ({...RESISTOR, model: {kind: "resistor", ohms: value, ohmsLow: value}});
         const none = {label: "X", terminals: ["lead A", "lead B"], model: null};
         const rails = ["5V", "3V3", "GND"].map((name) => ({name, state: "unknown"}));
         // Each row is a part and the pads its leads are on, an LED's anode first.
@@ -2892,9 +2897,12 @@ def test_a_pin_between_its_ends_may_light_a_part_that_neither_end_does(tmp_path)
     It is still "off" where the other LED is on at both ends: nothing turns on
     or off between them, so no strength there gives more than the ends do. It
     is "off" too where the pin raises one leg only, though the other LED is on
-    at one end and off at the other: the more it raises that leg, the better."""
+    at one end and off at the other: the more it raises that leg, the better.
+    And it is where only a resistance that is solved as a diode changes state
+    between the two ends, which is no LED turning on (OH-568)."""
     got = run(tmp_path, """
-        const ohms = (value) => ({...RESISTOR, model: {kind: "resistor", ohms: value}});
+        const ohms = (value, low = value) => ({...RESISTOR,
+          model: {kind: "resistor", ohms: value, ohmsLow: low}});
         const low = {...LED, model: {...LED.model, forwardVolts: 1.8, seriesOhms: 10}};
         const pads = [{name: "12", state: "high"}, {name: "13", state: "low"},
           {name: "11", state: "high"},
@@ -2930,7 +2938,9 @@ def test_a_pin_between_its_ends_may_light_a_part_that_neither_end_does(tmp_path)
             // A 3.3 V pin beside 5V is tried at both ends, though it only helps.
             ask([[LED, "12", "q"], [LED, "5V", "12"], [ohms(1000), "12", "GND"],
               [ohms(100), "5V", "q"], [ohms(150), "q", "GND"]],
-              {...UNO, volts: 3.3, sinkOhms: 40, typical: true})],
+              {...UNO, volts: 3.3, sinkOhms: 40, typical: true}),
+            ask([[LED, "p", "q"], [LED, "q", "5V"], [ohms(47, 42.5), "5V", "13"],
+              [ohms(470, 425), "q", "13"], [ohms(470, 425), "p", "13"]], UNO)],
         }));
     """)
     #: What the two are told is true: only the strength between gives a current.
@@ -2939,9 +2949,9 @@ def test_a_pin_between_its_ends_may_light_a_part_that_neither_end_does(tmp_path)
                        ("second", "light it"), ("two", "light it"), ("down", "light it")):
         assert got[name]["drive"] == "unanswerable", got[name]
         assert got[name]["reason"] == (
-            "no current with every pin at its datasheet's worst case and every LED at "
+            "no current with every pin at its datasheet's worst case and with every LED at "
             f"its highest drop, but a stronger pin and a lower drop together may {does}")
-    assert [part["drive"] for part in got["off"]] == ["off", "off"], got["off"]
+    assert [part["drive"] for part in got["off"]] == ["off"] * 3, got["off"]
 
 
 def test_an_led_is_off_only_where_no_drop_in_its_band_lights_it(tmp_path):
@@ -3028,10 +3038,11 @@ def test_an_led_is_off_only_where_no_drop_in_its_band_lights_it(tmp_path):
         }));
     """)
     assert [part["reason"] for part in got["both"]] == [
-        "no current with every pin at its datasheet's worst case and every LED at "
-        "its highest drop, but a stronger pin and a lower drop together may light it",
-        "no current at the ESP32-C3's typical drive and every LED's highest drop, "
-        "but another drive and a lower drop together may light it"], got["both"]
+        "no current with every pin at its datasheet's worst case and with every LED "
+        "at its highest drop, but a stronger pin and a lower drop together may light it",
+        "no current at the ESP32-C3's typical drive and with every LED at its "
+        "highest drop, but a pin stronger or weaker than that and a lower drop "
+        "together may light it"], got["both"]
     assert got["real"]["both"]["drive"] == "lit", got["real"]["both"]
     for name, part in got["told"].items():
         assert part["drive"] == "unanswerable", (name, part)
@@ -3057,6 +3068,166 @@ def test_an_led_is_off_only_where_no_drop_in_its_band_lights_it(tmp_path):
         assert part["drive"] == "off" and part["amps"] is None, (name, part)
 
 
+def test_an_led_is_off_only_where_no_resistance_in_its_band_lights_it(tmp_path):
+    """**A resistor is not at the top of its tolerance because the solve is**
+    (OH-568). 330 ohm from 5V and 180 to GND hold an LED at 1.76 V there, and it
+    was "off", "nothing is driving it". With the 330 at the bottom of its 5% they
+    hold it at 1.88 V, which lights one that drops 1.8 (`page`).
+
+    A value may do it alone, or only with a stronger pin, a lower drop or both.
+    It need not be a lower one: `top` is lit only with the 390 ohm at the top of
+    its band, which feeds both legs of the LED. Nor is it at an end: `middle` is
+    dark at both ends of a 20% resistor and lit at 86 ohm, as another LED starts
+    to conduct there. A model that states no bottom may be next to nothing.
+    Each value that both helps and harms doubles what is tried, and past
+    `MAX_TRIES` nothing is claimed.
+
+    It is still "off" where no value in the bands gives a current: a node that
+    never reaches 1.8 V, one of three 231 ohm in a row from 5V, and one across a
+    bridge whose first resistor feeds both of its legs. An LED beside that one
+    changes nothing where it cannot conduct (`beside`, `under` its drop), nor one
+    that is lit where it moves neither leg (`apart`).
+
+    A trimmer across two rails holds its wiper at one voltage whatever its value
+    is, because its halves are off together: 1.65 V lights nothing (`pot`), nor
+    does 0.85 (`upper`), and two such wipers are level (`level`). What does vary
+    is how much it gives at that voltage (`wiper`), and what its own halves carry
+    (`half`). One with an end off the rails is not held (`fed`).
+
+    A resistor among others that all hang on one rail, or on nothing, has
+    nothing across it at any value (`rail`, `float`)."""
+    got = run(tmp_path, """
+        const R = (ohms, ohmsLow) =>
+          ({...RESISTOR, model: {kind: "resistor", ohms, ohmsLow}});
+        // A 5% resistor, one of exactly so many ohms, and an LED of exactly one drop.
+        const r5 = (value) => R(value * 1.05, value * 0.95);
+        const is = (value) => R(value, value);
+        const drop = (forwardVolts, seriesOhms) => ({...LED, model: {...LED.model,
+          forwardVolts, forwardVoltsLow: forwardVolts, seriesOhms,
+          seriesOhmsLow: seriesOhms}});
+        const exact = drop(2.1, 20), low = drop(1.8, 10);
+        const none = {label: "X", terminals: ["lead A", "lead B"], model: null};
+        const pads = [{name: "12", state: "high"}, ...["5V", "3V3", "GND"].map(
+          (name) => ({name, state: "unknown"}))];
+        const perfect = {...UNO, sourceOhms: 0.001};
+        const say = (rows, supply = UNO) => analyse({supply, pads,
+          parts: rows.map(([part]) => part),
+          wires: rows.flatMap(([part, ...ends], index) => ends.map((pad, end) => ({
+            pad, part: index, terminal: part.model?.kind === "diode"
+              ? ["anode", "cathode"][end] : part.terminals[end]}))),
+        }).parts[0];
+        const node = (led, top, bottom, from = "5V", supply = UNO) =>
+          say([[led, "j", "GND"], [top, from, "j"], [bottom, "j", "GND"]], supply);
+        const bridge = (led, all, ...more) => say([[led, "a", "b"], ...["5V j", "j a",
+          "a GND", "j b", "b GND", "3V3 a"].slice(0, all.length).map((ends, at) =>
+            [all[at], ...ends.split(" ")]), ...more]);
+        const middle = (one) => say([[exact, "p", "q"], [exact, "s", "q"], [one, "5V", "s"],
+          [is(1500), "s", "p"], [is(150), "p", "GND"], [is(220), "q", "GND"],
+          [is(180), "5V", "p"], [is(68), "s", "GND"]]);
+        const dimmed = (pot) => say([[exact, "w", "GND"], [pot, "3V3", "w"]]);
+        const held = (pot) => say([[drop(3.5, 20), "w", "GND"], [pot, "5V", "w", "3V3"]]);
+        const fed = (pot) => say([[drop(1.85, 20), "w", "GND"], [is(50), "5V", "a"],
+                                  [pot, "a", "w", "GND"]]);
+        const half = (pot) => say([[pot, "5V", "w", "3V3"], [is(10760), "w", "GND"]]);
+        const least = {...POT, model: {...POT.model, ohms: 4500}};
+        const top = [390, 1500, 1000, 470, 150, 150];
+        const most = [390 * 1.05, 1500 * 0.95, 1050, 470 * 1.05, 150 * 0.95, 150 * 0.95];
+        const dark = [330, 68, 330, 1000, 220].map(r5);
+        const feeders = (many) => say([[LED, "a", "b"], [is(100), "a", "GND"],
+          [is(100), "b", "GND"], ...Array.from({length: many}, (_, at) => [
+            [R(10000, 10), "5V", `f${at}`], [is(100), `f${at}`, "a"],
+            [is(100), `f${at}`, "b"]]).flat()]);
+
+        console.log(JSON.stringify({
+          told: {
+            page: node(LED, r5(330), r5(180)), alone: node(exact, r5(47), r5(33)),
+            pin: node(exact, r5(47), r5(33), "12"), all: node(LED, r5(47), r5(26), "12"),
+            typical: node(exact, r5(47), r5(80), "12", C3),
+            trimmer: dimmed(POT), wiper: held(POT), fed: fed(POT),
+            half: half(POT), top: bridge(exact, top.map(r5)), middle: middle(R(120, 80)),
+            bottom: bridge(LED, [100, 68, 2200, 180, 180].map(r5)),
+            close: node(LED, is(27.6), is(15.7)), many: feeders(7),
+            unstated: node(LED, R(330), is(180)), slight: node(exact, r5(4700), r5(3300)),
+            blind: say([[none, "k", "GND"], [LED, "j", "k"], [r5(330), "5V", "j"],
+                        [r5(180), "j", "GND"]]),
+          },
+          real: {
+            page: node(low, is(313.5), is(189)), alone: node(exact, is(44.65), is(34.65)),
+            pin: node(exact, is(44.65), is(34.65), "12", perfect),
+            all: node(low, is(44.65), is(27.3), "12", perfect),
+            typical: node(exact, is(44.65), is(84), "12", {...C3, sourceOhms: 0.001}),
+            trimmer: dimmed(least), wiper: held(least), fed: fed(least),
+            half: half(least),
+            top: bridge(exact, most.map(is)), middle: middle(is(86)),
+            bottom: bridge(low, [95, 64.6, 2310, 189, 171].map(is)),
+            close: node(low, is(27.6), is(15.7)),
+            unstated: node(low, is(100), is(180)),
+          },
+          ends: [middle(is(80)), middle(is(120)),
+                 bridge(exact, [390 * 0.95, ...most.slice(1)].map(is))],
+          off: {
+            node: node(LED, r5(330), r5(160)),
+            row: say([[LED, "k", "GND"], [RESISTOR, "5V", "j"], [RESISTOR, "j", "k"],
+                      [RESISTOR, "k", "GND"]]),
+            bridge: bridge(LED, dark), beside: bridge(LED, dark, [LED, "b", "j"]),
+            under: bridge(LED, [470, 1500, 4700, 1000, 100].map(r5), [LED, "j", "a"]),
+            apart: bridge(LED, dark, [LED, "5V", "k"], [is(231), "k", "GND"]),
+            idle: bridge(LED, [100, 270, 1000, 4700, 470].map(is), [LED, "GND", "j"],
+                         [LED, "j", "b"]),
+            few: feeders(6), pot: say([[LED, "w", "GND"], [POT, "3V3", "w", "GND"]]),
+            upper: say([[LED, "5V", "w"], [POT, "5V", "w", "3V3"]]),
+            level: say([[r5(220), "w", "v"], [POT, "5V", "w", "GND"], [POT, "5V", "v", "GND"]]),
+            rail: say([[r5(220), "a", "5V"], [r5(220), "b", "5V"], [r5(220), "a", "b"],
+                       [LED, "5V", "GND"]]),
+            float: say([[LED, "a", "3V3"], [LED, "b", "3V3"], [r5(220), "a", "b"],
+                        [r5(220), "a", "b"]], C3),
+          },
+        }));
+    """)
+    ohms = ("every resistance at the top of its tolerance", "another value in that tolerance")
+    drop = ("every LED at its highest drop", "a lower drop")
+    worst = "every pin at its datasheet's worst case"
+    light, one = "light it", "drive one through it"
+    none, little = "no current", "too little current to light it"
+    want = {
+        "page": f"{none} with {drop[0]} and with {ohms[0]}, but {drop[1]} and {ohms[1]} "
+                f"together may {light}",
+        "alone": f"{none} with {ohms[0]}, but {ohms[1]} may {light}",
+        "pin": f"{none} with {worst} and with {ohms[0]}, but a stronger pin and {ohms[1]} "
+               f"together may {light}",
+        "all": f"{none} with {worst}, with {drop[0]} and with {ohms[0]}, but a stronger "
+               f"pin, {drop[1]} and {ohms[1]} together may {light}",
+        "typical": f"{none} at the ESP32-C3's typical drive and with {ohms[0]}, but a pin "
+                   f"stronger or weaker than that and {ohms[1]} together may {light}",
+        "trimmer": f"{little} with {ohms[0]}, but {ohms[1]} may {light}",
+        "wiper": f"{little} with {ohms[0]}, but {ohms[1]} may {light}",
+        "fed": f"{little} with {ohms[0]}, but {ohms[1]} may {light}",
+        "half": f"{little} with {ohms[0]}, but {ohms[1]} may {light}",
+        "top": f"{little} with {ohms[0]}, but {ohms[1]} may {light}",
+        "middle": f"{little} with {ohms[0]}, but {ohms[1]} may {light}",
+        "bottom": f"{none} with {drop[0]} and with {ohms[0]}, but {drop[1]} and {ohms[1]} "
+                  f"together may {light}",
+        "close": f"{none} with {drop[0]}, but {drop[1]} may {light}",
+        "many": f"{none} with {ohms[0]}, but {ohms[1]} may {light}",
+        "unstated": f"{none} with {ohms[0]}, but {ohms[1]} may {light}",
+        "slight": f"{none} with {ohms[0]}, but {ohms[1]} may {one}",
+        "blind": f"{none} with {drop[0]} and with {ohms[0]}, but {drop[1]} and {ohms[1]} "
+                 f"together may {one}",
+    }
+    assert {name: part["reason"] for name, part in got["told"].items()} == want
+    for name, part in got["told"].items():
+        assert part["drive"] == "unanswerable", (name, part)
+        assert part["amps"] is None and part["warning"] is None, (name, part)
+    for name, part in got["real"].items():
+        assert part["drive"] == "lit", (name, part)
+    # 5 V over 313.5 and 189 ohm is 1.88 V behind 117.9.
+    assert got["real"]["page"]["amps"] == pytest.approx(
+        (5 * 189 / 502.5 - 1.8) / (313.5 * 189 / 502.5 + 10), rel=1e-3)
+    assert all(part["drive"] != "lit" for part in got["ends"]), got["ends"]
+    for name, part in got["off"].items():
+        assert part["drive"] == "off" and part["amps"] is None, (name, part)
+
+
 def test_a_dark_led_of_a_matrix_is_still_off(tmp_path):
     """**Every pin of a multiplexed display reaches both ends of a dark LED**
     (OH-527), so nine of them are more than `MAX_TRIES` tries. None is needed:
@@ -3587,7 +3758,8 @@ def test_a_typical_pin_beyond_a_diode_that_is_off_leaves_no_false_minimum(tmp_pa
     same bench is out of every pin's reach and keeps its minimum, and the first
     LED keeps its 26.96 mA on a board whose figures are the datasheet's worst."""
     got = run(tmp_path, """
-        const ohms = (value) => ({...RESISTOR, model: {kind: "resistor", ohms: value, ohmsLow: value}});
+        const ohms = (value) =>
+          ({...RESISTOR, model: {kind: "resistor", ohms: value, ohmsLow: value}});
         const best = {...LED, model: {...LED.model, forwardVoltsLow: LED.model.forwardVolts,
                                       seriesOhmsLow: LED.model.seriesOhms}};
         const on = (more) => analyse({supply: {...C3, ...more}, pads: XIAO,
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index bacb48cc..97abb442 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -77,6 +77,11 @@
 // what no drop in its bands changes, nor any in the bands of the other LEDs,
 // and elsewhere a part is told what a lower drop may do.
 //
+// **Nor is no current at the top of every resistance's band** (OH-568). 330 ohm
+// from 5 V and 180 to ground hold an LED at 1.76 V, and with the 330 at the
+// bottom of its 5% they hold it at 1.88, which lights one that drops 1.8. So
+// "off" is what no value in those bands changes either.
+//
 // ## Except through a pin whose drive is only typical (OH-161)
 //
 // An ESP32's datasheet guarantees no output corner -- its VOH and VOL are
@@ -190,12 +195,17 @@ export const OFF_OHMS = 1e9;
 //: it when it rounds down (OH-514).
 const LEAKED_AMPS = 1e-7;
 
-//: The most ways of setting the pins that are solved for one part before
-//: nothing is claimed of it instead (OH-527). Only a pin that moves both ends
-//: of a part by ways of their own doubles them, and a high one near a rail
-//: above the supply.
+//: The most ways of setting the pins and the resistances that are solved for
+//: one part before nothing is claimed of it instead (OH-527). Only one that
+//: moves both ends of a part by ways of their own doubles them, and a high pin
+//: near a rail above the supply.
 const MAX_TRIES = 64;
 
+//: What may give a part the current it was not solved with, the fewest first:
+//: another drive (OH-527), another drop (OH-550), another resistance (OH-568).
+const CAUSES = [["pins"], ["drops"], ["ohms"], ["pins", "drops"], ["pins", "ohms"],
+                ["drops", "ohms"], ["pins", "drops", "ohms"]];
+
 //: How many times the diode states may flip before this gives up. A
 //: piecewise-linear network settles in about as many passes as it has diodes;
 //: forty is far past that and short of a hang.
@@ -337,13 +347,16 @@ export function solve(net) {
     // Consistency: a conducting diode that has ended up carrying current
     // backwards is not conducting, and a blocking one whose anode has risen
     // past its forward drop is.
+    //
+    // The allowance is for rounding: a resistance solved as a diode has no
+    // drop, so with nothing across it a bare zero flips it for ever (OH-568).
     let flipped = false;
     for (const element of net.elements) {
       if (element.kind !== "diode") continue;
       const across = nodeVolts(volts, element.a, net.nodes)
                    - nodeVolts(volts, element.b, net.nodes);
       const on = conducting.get(element.id);
-      const wants = on ? across - element.volts >= 0 : across > element.volts;
+      const wants = on ? across - element.volts >= -1e-9 : across > element.volts;
       if (wants !== on) { conducting.set(element.id, wants); flipped = true; }
     }
     if (!flipped) break;
@@ -644,6 +657,8 @@ export function analyse(bench) {
   const elements = [];
   const shorted = [];
   const railAt = new Map();
+  //: Half of a trimmer across two rails -> what `mayCarry` solves instead.
+  const held = new Map();
   for (const pad of bench.pads) {
     const where = nodeOf(`pad:${pad.name}`);
     const rail = RAILS[pad.name];
@@ -699,16 +714,30 @@ export function analyse(bench) {
       // resistors sharing the wiper node -- names[1], the middle pin by
       // Bourns' own pinout. `POT_TRAVEL` places the wiper; either half at
       // zero would be a short the solver handles like any other resistor.
-      const wiper = nodeOf(terminalKey(index, names[1]));
+      const [top, wiper, bottom] = names.map((name) => nodeOf(terminalKey(index, name)));
       const least = model.ohmsLow ?? 0;
       elements.push({ kind: "resistor", id: `part:${index}:aw`,
-                      a: nodeOf(terminalKey(index, names[0])), b: wiper,
+                      a: top, b: wiper,
                       ohms: model.ohms * POT_TRAVEL,
                       leastOhms: least * POT_TRAVEL });
       elements.push({ kind: "resistor", id: `part:${index}:wb`,
-                      a: wiper, b: nodeOf(terminalKey(index, names[2])),
+                      a: wiper, b: bottom,
                       ohms: model.ohms * (1 - POT_TRAVEL),
                       leastOhms: least * (1 - POT_TRAVEL) });
+      // **Two rails hold a wiper at one voltage, whatever the trimmer's value
+      // is** (OH-568): its halves are off by the same part. So all that may
+      // vary is one resistance behind that voltage, and halves taken apart
+      // would light what no trimmer can.
+      if (railAt.has(top) && railAt.has(bottom)) {
+        const middle = count++;
+        const behind = POT_TRAVEL * (1 - POT_TRAVEL);
+        held.set(`part:${index}:aw`, [
+          { kind: "source", id: `part:${index}:middle`, a: middle, b: 0,
+            volts: railAt.get(top) * (1 - POT_TRAVEL) + railAt.get(bottom) * POT_TRAVEL },
+          { kind: "resistor", id: `part:${index}:behind`, a: middle, b: wiper,
+            ohms: model.ohms * behind, leastOhms: least * behind },
+        ]).set(`part:${index}:wb`, []);
+      }
       continue;
     }
     // **An I2C device stamps nothing** (OH-161 step 5): its pins are high
@@ -792,15 +821,13 @@ export function analyse(bench) {
   //: out, because what they leak is no current: all that is left then is what
   //: `GMIN` takes, at under 20 V a node. No floor on what was solved with them
   //: will do: across 1 ohm a part with no model carries less than they may leak,
-  //: of a current it could take all of (OH-525). Only `solved`'s own diodes are
-  //: left out: `leastAmps` solves resistances as diodes too, and what one of
-  //: those carries while it is "off" is a current (OH-529).
+  //: of a current it could take all of (OH-525). A resistance that is solved as
+  //: a diode is not left out: what it carries while "off" is a current (OH-529).
   const unleaked = new Map();
   const carries = ({ id }, at = solved) => {
     if (!unleaked.has(at)) {
       unleaked.set(at, solve({ ...at.net, elements: at.net.elements.filter((element) =>
-        element.kind !== "diode" || at.on[element.id]
-        || !(element.id in solved.on)) }));
+        element.kind !== "diode" || at.on[element.id] || element.offOhms) }));
     }
     const { ok, amps } = unleaked.get(at);
     return !ok || Math.abs(amps[id]) > 20 * GMIN * count;
@@ -810,24 +837,46 @@ export function analyse(bench) {
     || standIns.some((part) => carries(part, by)
       && (grouped.moves(part.a, node) || grouped.moves(part.b, node)));
   const diodes = elements.filter(({ kind, a, b }) => kind === "diode" && a !== b);
+  const varying = (list) => list.filter(({ kind, ohms, leastOhms }) =>
+    kind !== "diode" && leastOhms < ohms);
+  const resistances = varying(elements);
+  const middled = elements.flatMap((element) => held.get(element.id) ?? element);
   //: A part at the bottom of its bands, or at nothing where its model states
   //: no bottom.
   const lowest = (part) => ({ ...part, volts: part.leastVolts ?? 0,
                               ohms: part.leastOhms || part.ohms / 1e6 });
   //: The bench with some pins that many times stronger, and some parts solved as
   //: something else instead.
-  const elementsWith = (taken, better = new Map()) => elements.map((element) => {
+  const elementsWith = (taken, better = new Map(), from = elements) => from.map((element) => {
     const times = taken.get(element.id);
     if (times === undefined) return better.get(element.id) ?? element;
-    if (element.kind === "diode") return lowest(element);
     return element.kind === "current" ? { ...element, amps: element.amps * times }
                                       : { ...element, ohms: element.ohms / times };
   });
-  const solveWith = (taken, better) =>
-    solve({ nodes: count, elements: elementsWith(taken, better) });
+  const solveWith = (taken, better, from) =>
+    solve({ nodes: count, elements: elementsWith(taken, better, from) });
   //: Whether less resistance or drop in a part raises node `a` against node `b`.
   const lifts = ({ id, a: one, b: two }, a, b) => one !== a && two !== b
     && (grouped.around(two, a, b, id, one) || grouped.around(one, b, a, id, two));
+  //: What a part is solved as to raise node `a` against node `b` the most: null
+  //: where it does both. An LED is at the bottom of its bands where that helps,
+  //: and as it is where it does not.
+  //:
+  //: A resistance does what a diode does, the way its current runs, and that
+  //: way may turn as the others move. So it is solved as a diode of no drop that
+  //: points the way which helps, at the bottom of its band while it is on and at
+  //: the top while it is off: no value in between helps more, whichever way the
+  //: current runs. A trimmer's halves are taken apart from each other, which can
+  //: only be further from what was solved than the real one, whose two are off by
+  //: the same part: but for one in `held`, where `mayCarry` asks.
+  const helping = (part, a, b) => {
+    const helps = lifts(part, a, b);
+    const harms = lifts(part, b, a);
+    if (helps && harms) return null;
+    if (part.kind === "diode") return helps ? lowest(part) : part;
+    const turned = { ...lowest(part), kind: "diode", offOhms: part.ohms };
+    return helps ? turned : harms ? { ...turned, a: part.b, b: part.a } : part;
+  };
   //: **What is left from node `a` to node `b` when other pins are stronger**
   //: (OH-500), **other diodes drop less** (OH-515) **and other resistances are
   //: smaller** (OH-529). `amps` was solved with every pin at its datasheet's
@@ -848,14 +897,6 @@ export function analyse(bench) {
   //: diode lowers its anode and raises its cathode, one that is off too: it
   //: may conduct at the bottom of its bands. No node moves further than the
   //: two it joins, so one that shares an end with the part moves that end most.
-  //:
-  //: A resistance does what a diode does, the way its current runs, and that
-  //: way may turn as the others move. So it is solved as a diode of no drop
-  //: that points the way which leaves less, at the bottom of its band while it
-  //: is on and at the top while it is off: no value in between leaves less,
-  //: whichever way the current runs. A trimmer's halves are taken apart from
-  //: each other, which can only leave less than the real one, whose two are off
-  //: by the same part.
   const over = new Set(elements.filter(({ kind, volts }) =>
     kind === "source" && volts > supply.volts).map(({ a }) => a));
   const beside = elements.flatMap(({ a, b }) =>
@@ -878,17 +919,11 @@ export function analyse(bench) {
       const times = less ? 1e6 : 1e-6;
       taken.set(`pin:${name}`, times).set(`drive:${name}`, times);
     }
-    for (const element of elements) {
-      const { id, a: one, b: two, ohms, leastOhms } = element;
-      const diode = element.kind === "diode";
-      if ((!diode && !(leastOhms < ohms)) || id === own || one === two) continue;
-      const less = lifts(element, b, a);
-      const more = lifts(element, a, b);
-      if (less && more) return null;
-      const best = { ...lowest(element), kind: "diode" };
-      if (diode) { if (less) better.set(id, best); continue; }
-      if (less) better.set(id, { ...best, offOhms: ohms });
-      if (more) better.set(id, { ...best, offOhms: ohms, a: two, b: one });
+    for (const part of [...diodes, ...resistances]) {
+      if (part.id === own) continue;
+      const as = helping(part, b, a);
+      if (!as) return null;
+      if (as !== part) better.set(part.id, as);
     }
     if (!taken.size && !better.size) return amps;
     const again = solveWith(taken, better);
@@ -903,17 +938,21 @@ export function analyse(bench) {
       ids: [`pin:${name}`, `drive:${name}`], strong: 1e6,
       weak: supply.typical === true ? 1e-6 : 1 }));
   //: **How far any allowed bench can raise a node, or lower it** (OH-527,
-  //: OH-550), by one solve each way that every part shares. Every high pin is at
-  //: its strongest and every low one at its weakest, or the other way round.
+  //: OH-550, OH-568), by one solve each way that every part shares. Every high
+  //: pin is at its strongest and every low one at its weakest, or the other way
+  //: round.
   //:
   //: A diode that drops less raises its cathode and lowers its anode, so no one
   //: drop is the furthest for every node. So here its two ends feel two diodes:
   //: to raise the nodes, the cathode is fed by one at the bottom of its bands
-  //: and the anode is drained by one at the top. Each node is then given at
-  //: least what any allowed drops give it at the same voltages around it, and a
-  //: node that is given more never lowers another. So no node of a real bench is
-  //: past these, though no one bench need reach them, but for one that is fed by
-  //: nothing but what the diodes that are off leak.
+  //: and the anode is drained by one at the top. A resistance is two diodes of
+  //: no drop, one each way, and each end feels the one that points into it.
+  //:
+  //: Each node is then given at least what any allowed values give it at the
+  //: same voltages around it, and a node that is given more never lowers
+  //: another. So no node of a real bench is past these, though no one bench
+  //: need reach them, but for one that is fed by nothing but what the diodes
+  //: that are off leak.
   //:
   //: Nothing is known of a node that a part with no model that carries current
   //: moves, nor of any where a high pin is near a rail above the supply, which
@@ -926,8 +965,13 @@ export function analyse(bench) {
       const driven = elementsWith(new Map(drives.flatMap(({ high, ids, strong, weak }) =>
         ids.map((one) => [one, high === up ? strong : weak]))));
       ends.set(up, solve({ nodes: count, elements: driven.flatMap((element) => {
+        const { id, a, b, ohms, leastOhms } = element;
+        if (leastOhms < ohms && element.kind !== "diode") {
+          return [[a, b], [b, a]].map(([from, to]) => ({ ...lowest(element),
+            kind: "diode", id: `${id}:${to}`, a: from, b: to, offOhms: ohms,
+            only: up ? to : from }));
+        }
         if (element.kind !== "diode") return [element];
-        const { id, a, b } = element;
         return [{ ...lowest(element), id: `${id}:least`, only: up ? b : a },
                 { ...element, id: `${id}:most`, only: up ? a : b }];
       }) }));
@@ -936,11 +980,14 @@ export function analyse(bench) {
     return again.ok && !noMinimum(node, again) ? again.volts[node]
       : up ? Infinity : -Infinity;
   };
+  //: Whether any allowed bench gets a diode past its lowest drop.
+  const mayConduct = ({ kind, a, b, leastVolts = 0 }) =>
+    kind !== "diode" || furthest(true, a) - furthest(false, b) > leastVolts;
   //: **What puts a current of more than `floor` through an element that has
-  //: none**: other "pins" (OH-527), other "drops" (OH-550), or "both" together
-  //: where neither is found to alone. Null where nothing allowed does. `solved`
-  //: has every pin at its datasheet's worst and every diode at the top of its
-  //: bands. With no floor, any current counts that `carries` counts.
+  //: none**: the first of `CAUSES` that does, or null where nothing allowed
+  //: does. `solved` has every pin at its datasheet's worst and every diode and
+  //: resistance at the top of its bands. With no floor, any current counts that
+  //: `carries` counts.
   //:
   //: `furthest` settles most of them: there is none where the end the current
   //: enters by cannot get far enough above the other.
@@ -949,34 +996,43 @@ export function analyse(bench) {
   //: strongest where it raises the end the current enters by, or lowers the
   //: other, and at its weakest where it does the opposite. One that does both
   //: by ways of their own is tried each way, and so is a high pin near a rail
-  //: above the supply. A diode is at the bottom of its bands where that helps,
-  //: and the element itself is at the bottom of its own.
+  //: above the supply. A diode and a resistance are what `helping` says, and the
+  //: element itself is at the bottom of its own bands.
   //:
-  //: A current is said to be possible as well where a diode both helps and
-  //: harms, as a drop inside its bands may give one that neither end of them
-  //: does; where that is more tries than are worth making; and where a part with
-  //: no model carries current in one of them.
+  //: Where a part both helps and harms, a value inside its bands may give a
+  //: current that neither end of them does, so one is said to be possible. But
+  //: where no other diode that moves either end `mayConduct`, everything around
+  //: the element is linear, and there each resistance does the most at one end
+  //: or the other. So those are tried at both, and a diode that cannot conduct
+  //: is left alone.
+  //:
+  //: A current is said to be possible as well where that is more tries than are
+  //: worth making, and where a part with no model carries current in one of them.
   //:
   //: So it is where a pin does both and a diode is on in one try and off in
   //: another (OH-569): a strength between them may give a current that none of
-  //: them does. Where every diode stays as it was, none does. The bench is then
-  //: a linear one, where any one strength moves a current one way all along, so
-  //: what holds of a current or of a diode at all the ends holds between them.
-  //: It is told as "both", the last that is asked.
+  //: them does. Where every diode stays as it was, the bench is a linear one,
+  //: where any one strength moves a current one way all along, so what holds of
+  //: a current or of a diode at all the ends holds between them. A resistance
+  //: solved as a diode may still turn from one try to another. That alone is
+  //: not told, because no random bench had a current that it hid: measured, and
+  //: not proved. It is told as pins and drops together, asked after each alone.
   const mayCarry = (element, floor = 0) => {
     const { id, a, b, kind } = element;
     if (a === b || !inLoop(element, elements)) return null;
-    const { volts: drop = 0, ohms } = kind === "diode" ? lowest(element) : element;
+    // A held trimmer's own half is asked about as a half.
+    const within = held.has(id) ? elements : middled;
+    const { volts: drop, ohms } = lowest(element);
     const ways = (kind === "diode" ? [[a, b]] : [[a, b], [b, a]]).filter(([from, to]) =>
       furthest(true, from) - furthest(false, to) - drop > Math.max(floor * ohms, 1e-6));
-    const found = (pins, drops) => ways.some(([from, to]) => {
+    const found = (causes) => ways.some(([from, to]) => {
       let tries = [[]];
       let mixed = false;
       //: Tries each way, a way being the elements it takes and by how much.
       const each = (options) => {
         tries = tries.flatMap((taken) => options.map((more) => [...taken, ...more]));
       };
-      for (const { at, high, ids, strong, weak } of pins) {
+      for (const { at, high, ids, strong, weak } of causes.includes("pins") ? drives : []) {
         const [near, far] = high ? [from, to] : [to, from];
         const helps = grouped.around(at, near, far);
         const harms = grouped.around(at, far, near);
@@ -988,20 +1044,29 @@ export function analyse(bench) {
         if (times.length) each(times.map((by) => ids.map((one) => [one, by])));
         if (tries.length > MAX_TRIES) return true;
       }
-      const lower = drops.filter((diode) => diode === element || lifts(diode, from, to));
-      if (lower.some((diode) => diode !== element && lifts(diode, to, from))) return true;
-      each([lower.map((diode) => [diode.id, 1])]);
+      const better = new Map();
+      for (const part of [...(causes.includes("drops") ? diodes : []),
+                          ...(causes.includes("ohms") ? varying(within) : [])]) {
+        const as = part === element ? lowest(part) : helping(part, from, to);
+        if (as) {
+          better.set(part.id, as);
+        } else if (mayConduct(part)) {
+          if (diodes.some((diode) => diode !== element && mayConduct(diode)
+            && (lifts(diode, from, to) || lifts(diode, to, from)))) return true;
+          each([[[part.id, part.ohms / lowest(part).ohms]], []]);
+          if (tries.length > MAX_TRIES) return true;
+        }
+      }
       const states = [];
       return tries.some((taken) => {
-        const again = solveWith(new Map(taken));
+        const again = solveWith(new Map(taken), better, within);
         states.push(again.on);
         return !again.ok || noMinimum(a, again) || noMinimum(b, again)
           || (floor ? Math.abs(again.amps[id]) > floor : carries(element, again));
-      }) || (mixed && drops.some((diode) =>
+      }) || (mixed && causes.includes("drops") && diodes.some((diode) =>
         states.some((on) => on[diode.id] !== states[0][diode.id])));
     });
-    return found(drives, []) ? "pins" : found([], diodes) ? "drops"
-      : found(drives, diodes) ? "both" : null;
+    return CAUSES.find(found) ?? null;
   };
   //: Whether a part with no model may be what puts a voltage on a node
   //: (OH-486). One in series with an off diode carries nothing, so it is
@@ -1045,19 +1110,22 @@ export function analyse(bench) {
     if (least !== null) pinAmps.set(pad.name, least);
   }
 
-  //: What a part is told that only another pin (OH-527) or drop (OH-550)
-  //: gives a current, by what `mayCarry` found.
-  const unless = supply.typical === true ? {
-    pins: `at the ${supply.chip}'s typical drive, but a pin stronger or weaker ` +
-          "than that may",
-    both: `at the ${supply.chip}'s typical drive and every LED's highest drop, ` +
-          "but another drive and a lower drop together may",
-  } : {
-    pins: "with every pin at its datasheet's worst case, but a stronger pin may",
-    both: "with every pin at its datasheet's worst case and every LED at its " +
-          "highest drop, but a stronger pin and a lower drop together may",
+  //: What a part is told that only another pin (OH-527), drop (OH-550) or
+  //: resistance (OH-568) gives a current: what was solved, and what may give it
+  //: one instead, by what `mayCarry` found.
+  const said = {
+    pins: supply.typical === true
+      ? [`at the ${supply.chip}'s typical drive`, "a pin stronger or weaker than that"]
+      : ["with every pin at its datasheet's worst case", "a stronger pin"],
+    drops: ["with every LED at its highest drop", "a lower drop"],
+    ohms: ["with every resistance at the top of its tolerance",
+           "another value in that tolerance"],
+  };
+  const unless = (causes) => {
+    const [was, may] = [0, 1].map((side) => causes.map((cause) => said[cause][side])
+      .join(", ").replace(/, ([^,]*)$/, " and $1"));
+    return `${was}, but ${may} ${causes.length > 1 ? "together " : ""}may`;
   };
-  unless.drops = "with every LED at its highest drop, but a lower drop may";
   //: How many wired parts have one leg in mid-air. See `JUNCTION_NOTE`.
   let midAir = 0;
   //: Driven pins a surviving part warning names, so the bench-level pin note
@@ -1150,7 +1218,7 @@ export function analyse(bench) {
       } else {
         const by = firstOf(own, (element) => mayCarry(element));
         if (!by) entry.drive = "off";
-        entry.reason = by ? `no current ${unless[by]} drive one through it`
+        entry.reason = by ? `no current ${unless(by)} drive one through it`
           : "no current, whatever this part conducts: nothing here drives one " +
             "through it";
       }
@@ -1169,9 +1237,9 @@ export function analyse(bench) {
       continue;
     }
     // **Off is what no allowed drive changes** (OH-527), nor any drop an LED
-    // may have (OH-550), not what the worst ones give: those are the worst for
-    // a part's own pins and drop, and not for another pin or LED that holds its
-    // other end level with them.
+    // may have (OH-550), nor any value of a resistance (OH-568), not what the
+    // worst ones give: those are the worst for a part's own, and not for another
+    // that holds its other end level with them.
     const flowing = amps > LEAKED_AMPS;
     if (amps <= LIT_AMPS) {
       const own = elements.filter((element) =>
@@ -1180,9 +1248,9 @@ export function analyse(bench) {
       const lit = flowing || model.kind === "diode" ? by(LIT_AMPS) : null;
       const why = lit ?? (flowing ? null : by(LEAKED_AMPS));
       if (why) {
-        const lights = lit && (flowing || lit !== "pins");
+        const lights = lit && (flowing || lit.join() !== "pins");
         entry.reason = `${flowing ? "too little current to light it" : "no current"} ` +
-          `${unless[why]} ${lights ? "light it" : "drive one through it"}`;
+          `${unless(why)} ${lights ? "light it" : "drive one through it"}`;
         continue;
       }
     }
```

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-529 to be done, OH-550 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
