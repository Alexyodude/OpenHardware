---
id: OH-522
title: Five more places where a row or a note rests on a destroyed part and does not
  say so
status: blocked
priority: P2
owner: worker/oh-522
created: '2026-12-25'
---

Found in OH-504, whose patch re-solves the bench with the destroyed parts failed open and failed short, and says so on a live part whose row would change. Five places it does not reach, all measured under node with that patch on an Uno supply (5 V, 40 ohm source, 40 mA absolute maximum) with bare 2.2 V LEDs (30 ohm, 30 mA absolute maximum). The first matters most, because it destroys a part.

1. **A live part can be destroyed by a circuit that rests on a destroyed one.** 13 high, a destroyed LED the wrong way round across 13 and GND, a live LED from 13 to GND: the live one is told "Destroyed: at least 40 mA through a part whose absolute maximum is 30 mA ...", which latches. With the destroyed one in place as 1 ohm the live one carries nothing. The verdict's reason does not say what it assumes. The same is so with OH-491's patch alone.
2. **Two destroyed parts that failed in different ways are not tried.** 13 high, destroyed LEDs from 13 to j and from j to GND, live LEDs from j to k and from k to GND: both live rows say "no current: nothing is driving it" and no more. With the first failed short and the second open they carry at least 5.9 mA. OH-504 fails the destroyed parts all together and each alone, both ways; every mix of k parts costs 3^k solves, so a bound on k or another method is needed.
3. **Only over OH-481's patch:** a destroyed LED from A0 (unknown) to 13, 13 high, 231 ohm from 13 to GND. The resistor is told "in a circuit with A0, which this board description cannot answer for", with nothing about the destroyed LED. With that LED gone it carries at least 18 mA. The part failed open is still a diode there, and `groups` joins what a diode joins.
4. **A destroyed part can still speak of a circuit nobody solved.** A destroyed LED from j to GND, where j reaches the unknown pad A0 only through a resistor, says "so the circuit shown here is still the intact one", while the resistor is told that the board description cannot answer for its pad. `blind` looks only at the pads a part is joined to directly.
5. **The bench's note says nothing of it.** A destroyed LED alone from 13 to GND: the note is "Pin 13 carries at least 40 mA, past the 20 mA ...", which holds only if that LED still conducts. The same is so with OH-491's patch alone.

Needs: 1, 2, 3 and 5 say what they assume, as OH-504's rows do, or do not make the claim; and 4 leaves the circuit out of its reason. For 1, choose first whether a part may latch destroyed on a circuit that rests on another destroyed one. Done when tests in tests/webui/test_circuit.py give these benches and fail on the code before; 3 only once OH-481 has landed. Take it after OH-504, whose patch it builds on. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over OH-504's patch and over the other patches waiting for the same files.

## Milestones

- [x] A live part that would be destroyed only if a destroyed part still conducts is not latched destroyed, and one that would be destroyed either way still is, in a test in tests/webui/test_circuit.py that fails on OH-504's code
- [x] Two destroyed parts that failed in different ways are tried against each other, with a bound on the solves that a test holds, and the bench in item 2 says what its live rows rest on
- [x] A destroyed part whose circuit reaches a pad the board cannot answer for leaves the circuit out of its reason, and the bench's note says what a pin's figure assumes, in tests that fail on OH-504's code
- [x] Item 3 is answered over OH-481's patch, in a test that fails on the code before
- [x] Every test in tests/webui/test_circuit.py passes, on OH-504's patch and over the patches waiting for the same files
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies over OH-504's and its tests pass from it
- [x] Past the bound the destroyed parts of a circuit are solved failed all together and each alone, and its live rows and the note say that not every mix was tried, in tests that fail on the patch before (MOI's decision of 2026-12-25)
- [x] The patch in this ticket and the branches it names hold that, each with its tests passing

## Where it stands, 2026-12-25

**The fix is written, reviewed and tested, and is not on master.** It is the patch at the end, and it stands on OH-504's, which stands on OH-491's. OH-161 claims webui/static/circuit.js and OH-536 holds tests/webui/test_circuit.py on loan from it, so this ticket is `blocked` and claims nothing.

### The choice

**A part is destroyed only if it is past its maximum whichever way the destroyed ones failed.** The verdict is permanent, so it may not rest on a guess. A part that is past it in some mixes and not in others stays lit, with a warning that says it is past its maximum and why it is not declared destroyed.

### What it does

- **Item 1:** the live LED beside the backwards destroyed one is no longer latched. One that is destroyed in every mix still is, and is told the least current of any.
- **Item 2:** each destroyed part is tried as it was, gone, and as 1 ohm, in every mix with the others of its circuit. Both live rows say what they assume.
- **The bound:** four destroyed parts to a circuit, so 80 more solves at most while every circuit has four or fewer, and as many again on the one poll that destroys another part. Circuits that share only a rail or ground are tried at once. Past four they are failed all together and each alone, open and then short, which is 12 solves for five. Every live row in that circuit and everything the note claims then says "Not every mix of failures of the destroyed parts here was tried", after "This assumes ..." where a solve that was tried moved it, and no live part there is destroyed. MOI decided that on 2026-12-25.
- **Item 3:** a part failed open joins nothing, so behind a destroyed LED the unknown pad is no longer always in the circuit. This shows only once OH-474 is in, which OH-481's and OH-488's branches also have.
- **Item 4:** no "circuit shown here" where the destroyed part's circuit reaches an unanswerable pad through other parts.
- **Item 5:** a sentence of the note that some mix would not say is followed by what it assumes. The advice about joined wires and the like is not.
- **How:** `failures` solves the mixes, `analyse` compares them, `caveats` words what is said of them, and `answers` returns the note's `claims` and `advice` apart.
- **Cost:** 4 destroyed and 16 live parts took 12 ms a call here, and 61 ms over OH-515, which solves more itself.

### What it leaves

- Past four destroyed parts in one circuit, a note sentence about another circuit is qualified too. It is a needless caution and not a false claim.
- Until OH-518 lands, a row can say what it assumes only because one mix words no current as reversed by 0.00 V. On the random benches that is about one such sentence in ten.
- Without OH-481 or OH-488: a destroyed LED on a pad that is unknown and also wired to 5V says "the circuit shown here", while a live LED there is "wired to a pad this board description cannot answer for". It is gone over either of them.

### What was run

- **tests/webui/test_circuit.py:** 108 passed over OH-504. Over OH-504 on OH-491 on OH-481: 145, on OH-488: 140, and with OH-492 under each: 147 and 142. Over OH-514 and OH-500: 121. Over OH-515, OH-516 and OH-500, without OH-514: 148.
- **On the code before** exactly the six new tests fail on `oh-522-owner`, and with item 3's test seven on each of the other six branches.
- **Mutants:** 20 of 20 fail a test, and so do 21 of 21 of what is solved and said past the bound.
- **Random benches:** 27,861 different ones with a destroyed part, checked against every mix solved apart on the code before. Two were flagged and neither row is false. A resistor sits at exactly its 5.0 mA maximum, and one mix comes to 0.005000000000000001 A. An LED carries nothing in any mix, and one mix words that as "reversed: its cathode is 0.00 V above its anode", which is OH-518. With a one-line fix for OH-518 under both sides, and parts at exactly their maximum set aside, none is flagged. The reviewer ran about 3,950 different ones on each of seven branches, with other resistances and diodes in the destroyed part's place: no wrong verdict, no "at least" that was too high.
- **A trap in such a check:** `seed = (seed * 1103515245 + 12345) & 0x7fffffff` in JavaScript passes 2^53 and falls into a short cycle. The first runs here, reported clean, held 509 different benches in 5,286. Use `Math.imul`, and count the different ones.
- **The rest of tests/webui** and tests/rules, cores built: no failures. `tools/checkall.py`: every row passes, and three skip for want of a PICSimLab source checkout. `checkall` and the test files that read circuit.js were run again on the final commit; the rest of tests/webui was run before the review's small fixes, which changed one comparison, comments and one test.
- **An opus reviewer who did not write it** approved it, and approved the fixes for what it found. What is done past the bound was sent back once, for tests that did not hold it, and then approved: 14,422 random benches at or under the bound came out as before but for the last digits of raw amps, and 10,226 past it agreed with a reference the reviewer wrote. Its two last suggestions, one bench and one docstring, were taken after that and change the tests only.
- **From this file:** OH-491's patch, OH-504's and this one, taken out of their tickets, apply to master at 2e04b648 with `git apply --3way`, and the 107 tests pass.
- **Again on 2026-12-25, with what is done past the bound, on master at c777a8bc:** the three patches taken out of their tickets apply and give the same two files as `oh-522-owner`. The 108 tests pass. Exactly the six new ones fail with OH-504's circuit.js under them, and two with the patch as it was before MOI's decision: the count of what is tried, and the new test of what is still tried past the bound. With the cores built from that tree, tests/webui (1,117 passed, 353 skipped) and tests/rules (1,059 passed, 389 skipped) have no failures. The skips looked at, in the six test files of tests/webui that touch the bench, are for compilers, board packages and meshes this machine or clone lacks. `checkall` was not run on this one.
- Not run: a browser by hand.

### Found on the way

- OH-531: the board is told a level or a voltage that rests on a destroyed part, and nothing says so.

### To land it

1. OH-491 and OH-504 land first. Check that neither OH-161 nor OH-536 claims the two files, then `python tools/tickets.py set OH-522 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
2. Take the patch out of this file and `git apply --3way` it, or cherry-pick the last two commits of the local branch for what has landed:
   - OH-504 alone: `oh-522-owner`
   - with OH-481: `oh-522-over-491-over-481`
   - with OH-488: `oh-522-over-491-over-488`
   - with OH-481 and OH-492: `oh-522-over-492-over-491-over-481`
   - with OH-488 and OH-492: `oh-522-over-492-over-491-over-488`
   - with OH-500 and OH-514: `oh-522-over-514-over-500-over-491`
   - with OH-500, OH-516 and OH-515, on OH-471 and without OH-514: `oh-522-over-515-over-491`
3. **Resolving it by hand**, all in webui/static/circuit.js: `bench = onePadPerNet(bench);` is the first line of `answers`; the netlist loop skips both a button and `kind: "open"`, and so does the `circuits` loop for a button; what `readInputs` and `readDevices` return goes to `claims`, and OH-515's `standIns` note to `advice`; `killed` keeps that side's `destroys(least ?? 0, model)`.
4. Once OH-474 is in, add item 3's test, below, before `test_a_destroyed_part_beside_an_unknown_pad_shows_no_circuit`. It fails without OH-474. Every branch but `oh-522-owner` has it.
5. Run the suites and `python tools/checkall.py`.
6. The patches that stand on this one: OH-521's and OH-529's take the change past the bound with no conflict (123 and 149 tests pass). OH-531's conflicts with it where the note is put together: its `rests(said)` has to give what moved and what was not tried apart, for `caveats` to word, and its test beside five destroyed parts, as it reads, allows only the old sentence there.

```python
def test_an_unknown_pad_behind_a_destroyed_part_is_one_only_while_it_conducts(tmp_path):
    """A destroyed LED from A0 to D13, D13 high, and a resistor from D13 to
    ground (OH-522). The resistor was put "in a circuit with A0, which this
    board description cannot answer for", and with that LED burnt open it is in
    none and carries at least 18 mA, so the row says what it rests on. Behind a
    live LED it is A0's either way, and nothing is added."""
    got = run(tmp_path, LINK + """
        const row = (first) => ask([first, {...RESISTOR, model: {...RESISTOR.model, ohms: 231}}],
          link(0, "A0", "13"), ohms(1, "13", "GND")).parts[1].reason;
        console.log(JSON.stringify({dead: row(dead), live: row(LED)}));
    """)
    unknown = "in a circuit with A0, which this board description cannot answer for"
    assert got == {"dead": unknown + ASSUMES, "live": unknown}
```

## The patch

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 363a9ec1..7b79d954 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -1156,8 +1156,12 @@ def test_a_destroyed_part_is_still_in_the_circuit_that_is_solved(tmp_path):
                        ("read", '"12": "open"')):
         intact, dead = got[name]["intact"], got[name]["dead"]
         assert said in json.dumps(intact), (name, intact)
-        for key in ("note", "inputs", "volts"):
+        for key in ("inputs", "volts"):
             assert dead[key] == intact[key], (name, key)
+        # And so may a sentence of the note (OH-522).
+        plain = [(report["note"] or "").replace(f" {ASSUMED}", "")
+                 for report in (dead, intact)]
+        assert plain[0] == plain[1], name
         for was, now in zip(intact["parts"][1:], dead["parts"][1:], strict=True):
             # A neighbour's reason may go on to say what it assumes (OH-504).
             assert now["reason"].startswith(was["reason"]), name
@@ -1202,6 +1206,11 @@ def test_a_destroyed_part_does_not_destroy_the_one_beside_it(tmp_path):
 #: part, and what a destroyed part's says only of a circuit that was solved.
 ASSUMES = (". This assumes that a destroyed part in its circuit still behaves "
            "as an intact one")
+#: The same as a sentence of the bench's note.
+ASSUMED = ASSUMES.removeprefix(". ") + "."
+#: What either ends with where too many are destroyed to try every mix of
+#: failures (OH-522), whether or not one of those tried moved it.
+UNTRIED = ". Not every mix of failures of the destroyed parts here was tried"
 SHOWN = "so the circuit shown here is still the intact one"
 
 
@@ -1316,6 +1325,242 @@ def test_a_part_destroyed_on_this_poll_already_qualifies_its_neighbour(tmp_path)
     assert live["drive"] == "lit" and live["reason"].endswith(ASSUMES), live
 
 
+#: One LED from a pad or junction to another, for the OH-522 benches.
+LINK = """
+    const dead = {...LED, destroyed: true};
+    const link = (part, from, to, ends = ["anode", "cathode"]) => [
+      {pad: from, part, terminal: ends[0]}, {pad: to, part, terminal: ends[1]}];
+    const ohms = (part, from, to) => link(part, from, to, ["lead A", "lead B"]);
+    const ask = (parts, ...wires) =>
+      analyse({supply: UNO, pads: PADS, parts, wires: wires.flat()});
+"""
+
+
+def test_no_part_is_destroyed_on_the_word_of_a_destroyed_one(tmp_path):
+    """**A verdict is permanent, so it may not rest on an assumption**
+    (OH-522). A destroyed LED sits the wrong way round across D13, and a live
+    one the right way. Solved with the first intact the live one carries 40 mA
+    and was destroyed for good; with the first burnt to a wire it carries
+    nothing.
+
+    The other half is a live LED past its maximum whatever the destroyed one
+    does, because another pin feeds it: that one is destroyed, and told the
+    least it carries over every way the other can have failed. The last bench
+    destroys two on one poll, from two pins, with only one of them resting on
+    the destroyed part."""
+    got = run(tmp_path, LINK + """
+        const pads = [...PADS, {name: "A1", state: "high"}];
+        const both = [...link(0, "GND", "13"), ...link(1, "13", "GND")];
+        console.log(JSON.stringify({
+          rests: ask([dead, LED], both),
+          fed: ask([{...dead, model: {...LED.model, forwardVolts: 1.0, seriesOhms: 300}},
+                    {...LED, model: {...LED.model, absoluteAmps: 0.008}}, RESISTOR],
+                   link(0, "13", "j"), ohms(2, "13", "j"), link(1, "j", "GND")),
+          mixed: analyse({supply: UNO, pads, parts: [dead, LED, LED],
+                          wires: [...both, ...link(2, "A1", "GND")]}),
+        }));
+    """)
+    for name in ("rests", "mixed"):
+        live = got[name]["parts"][1]
+        assert live["destroyed"] is False and live["drive"] == "lit", (name, live)
+        assert live["reason"] == "at least 40 mA through it" + ASSUMES, name
+        assert "not declared destroyed" in live["warning"], (name, live)
+        # Its warning names the pin, so the note need not.
+        assert "Pin 13" in live["warning"], (name, live)
+        assert "Pin 13" not in (got[name]["note"] or ""), got[name]
+    fed = got["fed"]["parts"][1]
+    assert fed["destroyed"] is True and fed["drive"] == "damaged", fed
+    # Through the resistor alone, with the destroyed LED burnt open.
+    alone = (5 - 2.2) / (40 + 231 + 30)
+    assert fed["amps"] == pytest.approx(alone, rel=1e-3)
+    assert fed["reason"].startswith("Destroyed: at least 9.3 mA"), fed
+    assert got["mixed"]["parts"][2]["destroyed"] is True
+
+
+def test_destroyed_parts_are_tried_failed_in_different_ways(tmp_path):
+    """Two destroyed LEDs in series from D13, and two live ones across the
+    second (OH-522). The live pair is dark with both intact, both open, both
+    shorted and with either failed alone. The first shorted and the second
+    open lights it, so "no current: nothing is driving it" was untrue of it
+    and nothing on the row said what it rested on."""
+    got = run(tmp_path, LINK + """
+        console.log(JSON.stringify(ask([dead, dead, LED, LED],
+          link(0, "13", "j"), link(1, "j", "GND"),
+          link(2, "j", "k"), link(3, "k", "GND")).parts));
+    """)
+    for live in got[2:]:
+        assert live["reason"] == "no current: nothing is driving it" + ASSUMES
+
+
+def test_what_is_tried_is_bounded_and_says_so(tmp_path):
+    """Three states each make 3^k mixes, so no more than four parts of one
+    circuit are failed in every mix (OH-522), and more than that are failed
+    all together and each alone, open and then short. Each mix tried is one
+    copy of the bench, and a getter on it counts the copies. Circuits that
+    share only ground are tried at once, so two destroyed parts on each of two
+    pins cost what two on one do.
+
+    With a fifth in one circuit not everything was tried, so nothing there is
+    said as if it had been. Each destroyed LED here has only its cathode on
+    D13, so no mix moves a thing: with four of them the live LED is destroyed
+    by its own current, and with five it is not, and says that not every mix
+    was tried, as do the resistor beside it, which nothing moves, and an I2C
+    device with one pin there. A part in another circuit is told plainly either
+    way, and so is the note's advice, which claims nothing about the solve.
+    What the note does claim names no circuit, so all of it is qualified."""
+    got = run(tmp_path, LINK + """
+        const pads = [...PADS, {name: "A1", state: "high"}];
+        const report = (parts, ...wires) => {
+          let tried = 0;
+          const {parts: rows, note} = analyse({supply: UNO, pads, parts,
+            wires: wires.flat(), get copied() { tried++; return true; }});
+          return {tried, rows, note};
+        };
+        const gone = (many) => Array(many).fill(dead);
+        const beside = (many) => report([...gone(many), LED, RESISTOR, LED,
+                                         RESISTOR, MCP9808],
+          gone(many).map((_, at) => ({pad: "13", part: at, terminal: "cathode"})),
+          link(many, "13", "GND"), ohms(many + 1, "A1", "GND"),
+          {pad: "A1", part: many + 2, terminal: "anode"},
+          ohms(many + 3, "13", "GND"), {pad: "13", part: many + 4, terminal: "A0"});
+        // D13 tied to ground, on the one wired leg of a live LED.
+        const tied = (many) => report([...gone(many), LED],
+          gone(many).map((_, at) => ({pad: "j", part: at, terminal: "cathode"})),
+          ["13", "GND"].map((pad) => ({pad, part: many, terminal: "anode"}))).note;
+        console.log(JSON.stringify({
+          tried: [0, 1, 2, 3, 4, 5, 6].map((many) => report(gone(many),
+            gone(many).map((_, at) => link(at, "13", "GND")).flat()).tried),
+          split: report(gone(4), link(0, "13", "GND"), link(1, "13", "GND"),
+                        link(2, "A1", "GND"), link(3, "A1", "GND")).tried,
+          three: beside(3), four: beside(4), five: beside(5),
+          tied: [tied(4), tied(5)],
+        }));
+    """)
+    # What a bench with none destroyed costs is no mix.
+    base = got["tried"][0]
+    assert [many - base for many in got["tried"]] == [0, 2, 8, 26, 80, 12, 14]
+    assert got["split"] - base == 8
+    live, other = got["four"]["rows"][4:6]
+    assert live["destroyed"] is True, live
+    # Not the fourth bench's device: the live LED there is now the fifth.
+    for row in (other, got["three"]["rows"][-1]):
+        assert UNTRIED not in row["reason"], row
+    live, other, _, beside, device = got["five"]["rows"][5:]
+    for row in (beside, device):
+        assert row["reason"].endswith(UNTRIED), row
+        assert ASSUMES not in row["reason"], row
+    assert live["reason"].endswith(ASSUMES + UNTRIED), live
+    assert live["destroyed"] is False and live["drive"] == "lit", live
+    assert other["drive"] == "lit" and UNTRIED not in other["reason"], other
+    assert got["five"]["note"].endswith("LED wired the borrowed way.")
+    plain, qualified = got["tied"]
+    pin, advice = qualified.split(f"{UNTRIED}. ".removeprefix("."))
+    assert pin.startswith("Pin 13 carries at least"), qualified
+    assert plain == f"{pin} {advice}"
+
+
+def test_past_the_bound_all_together_and_each_alone_are_still_tried(tmp_path):
+    """With five destroyed in one circuit not every mix is tried, and a live
+    part's row says so whatever was found (OH-522). It says too that it rests
+    on them where one of those tried moved it, and on each bench here one kind
+    of failure alone does, named by what it is. The live LED is lit through
+    five one-ohm resistors side by side until all are open, and dark behind
+    five LEDs the wrong way round until all are short.
+
+    It is dark on the other two as well, and of the mixes tried only the
+    second part failing alone lights it: open, it no longer shunts the LED, and
+    short, it feeds it. Either part next to it keeps the LED dark by failing
+    the same way, and the fourth by failing the other way.
+
+    And circuits tried at once are each failed: two with five destroyed parts,
+    and one with five beside one with a single part."""
+    got = run(tmp_path, LINK + """
+        // The wrong way round, so it carries nothing until it is short.
+        const back = (part, from, to) => link(part, to, from);
+        const one = {...RESISTOR, destroyed: true, model: {kind: "resistor", ohms: 1}};
+        const feed = {...RESISTOR, model: {kind: "resistor", ohms: 231}};
+        const five = [0, 1, 2, 3, 4];
+        const idle = (part) => ({pad: "j", part, terminal: "lead A"});
+        const fed = (parts, ...wires) => ask([...parts, feed, LED],
+          ohms(5, "5V", "in"), link(6, "j", "GND"), ...wires).parts;
+        // Five one-ohm resistors to `at`, and an LED from there, from part `n`.
+        const bank = (n, at, on) => [...five.map((k) => ohms(n + k, "5V", at)),
+          ohms(n + 5, at, on), link(n + 6, on, "GND")].flat();
+        const banked = [...Array(5).fill(one), feed, LED];
+        const pads = [...PADS, {name: "A1", state: "high"}];
+        const both = (parts, ...wires) => analyse(
+          {supply: UNO, pads, parts, wires: wires.flat()}).parts;
+        console.log(JSON.stringify({
+          "all open": fed(five.map(() => one), ...five.map((k) => ohms(k, "in", "j"))),
+          "all short": fed(five.map(() => dead),
+            ...["in", "a", "b", "c", "d"].map((at, k) =>
+              back(k, at, ["a", "b", "c", "d", "j"][k]))),
+          "one open": fed([one, one, one, dead, one], ohms(0, "in", "m"),
+            ohms(1, "j", "GND"), ohms(2, "m", "j"), back(3, "j", "GND"), idle(4)),
+          "one short": fed([dead, dead, dead, one, one], back(0, "j", "GND"),
+            back(1, "m", "j"), back(2, "j", "GND"), ohms(3, "in", "m"), idle(4)),
+          "two past": both([...banked, ...banked], bank(0, "a", "c"), bank(7, "b", "d")),
+          "one past": both([...banked, dead, LED], bank(0, "a", "c"),
+            link(7, "A1", "m"), link(8, "m", "GND")),
+        }));
+    """)
+    for name in ("all open", "all short", "one open", "one short"):
+        live = got[name][-1]
+        lit = "lit" if name == "all open" else "off"
+        assert live["drive"] == lit, (name, live)
+        assert live["reason"].endswith(ASSUMES + UNTRIED), (name, live)
+    for name in ("two past", "one past"):
+        assert got[name][6]["reason"].endswith(ASSUMES + UNTRIED), (name, got[name])
+    assert got["two past"][-1]["reason"].endswith(ASSUMES + UNTRIED), got["two past"]
+    assert got["one past"][-1]["reason"].endswith(ASSUMES), got["one past"]
+
+
+def test_the_note_says_when_it_rests_on_a_destroyed_part(tmp_path):
+    """**The note is a claim about the bench like any row** (OH-522). A
+    destroyed LED alone from D13 to ground left "Pin 13 carries at least 40 mA"
+    standing, which is so only if it still conducts. That sentence says what
+    it assumes, and one about an input in a circuit of its own does not.
+
+    Nor does a sentence every mix says, wherever it says it: D13 tied to ground
+    carries 125 mA whatever the destroyed LED did, and where that LED failed
+    short it is the resistor's warning that says so and not the note."""
+    got = run(tmp_path, LINK + """
+        const supply = {...UNO, inputLowVolts: 1.5, inputHighVolts: 3.0};
+        const parts = [dead, RESISTOR, RESISTOR];
+        const on = (...wires) =>
+          analyse({supply, pads: PADS, parts, wires: wires.flat()}).note;
+        const half = [...ohms(1, "5V", "11"), ...ohms(2, "11", "GND")];
+        console.log(JSON.stringify({
+          gone: on(link(0, "13", "GND"), half),
+          bare: on(half),
+          tied: on({pad: "13", part: 1, terminal: "lead A"}, ohms(1, "GND", "j"),
+                   link(0, "j", "5V")),
+        }));
+    """)
+    assert got["tied"].startswith("Pin 13 carries at least 125 mA"), got
+    assert ASSUMED not in got["tied"], got
+    assert got["bare"].startswith("11 is at 2.50 V")
+    pin, rest = got["gone"].split(f" {ASSUMED} ")
+    assert pin.startswith("Pin 13 carries at least 40 mA"), got
+    assert rest == got["bare"]
+
+
+def test_a_destroyed_part_beside_an_unknown_pad_shows_no_circuit(tmp_path):
+    """A destroyed LED from a junction to ground, and the junction reaches A0
+    only through a resistor (OH-522). Nothing here says what A0 does, so no
+    circuit is shown and the LED's reason may not say it is the intact one. An
+    unknown pad in a circuit of its own changes nothing."""
+    got = run(tmp_path, LINK + """
+        console.log(JSON.stringify({
+          through: ask([dead, RESISTOR], link(0, "j", "GND"), ohms(1, "j", "A0")),
+          apart: ask([dead, RESISTOR], link(0, "13", "GND"), ohms(1, "GND", "A0")),
+        }));
+    """)
+    through, apart = (got[name]["parts"][0]["reason"] for name in ("through", "apart"))
+    assert "destroyed earlier" in through and "circuit shown" not in through
+    assert SHOWN in apart
+
+
 def test_a_destroyed_part_speaks_of_a_circuit_only_where_one_is_shown(tmp_path):
     """A destroyed LED with no wire on it was told "the circuit shown here is
     still the intact one" with no circuit shown (OH-504). The same went out
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 3abe1635..389f9dd3 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -422,47 +422,136 @@ export function milliamps(amps) {
  * node the solve decided, and empty wherever `ok` is false.
  */
 export function analyse(bench) {
-  const shown = answers(bench);
-  if (!shown.ok) return shown;
+  const { claims, advice, circuitsOf, ...shown } = answers(bench);
+  const destroyed = (part) => part.destroyed;
+  if (!claims || !shown.parts.some(destroyed)) return shown;
   // **A live part's row can rest on a destroyed one** (OH-504), which is
   // solved as intact because what it does now is not modelled. So the bench is
-  // solved again with the destroyed parts failed open and failed short, all of
-  // them together and each alone, and a live part whose row then says anything
-  // else says what it assumes. Solving finds that where following wires cannot
-  // say it: a part across the same rail owes the destroyed one nothing.
+  // solved again with the destroyed parts failed (`failures`), and a live part
+  // whose row then says anything else says what it assumes. Solving finds that
+  // where following wires cannot say it: a part across the same rail owes the
+  // destroyed one nothing.
   //
+  // **A verdict is permanent, so it may not rest on one** (OH-522). A part
+  // past its absolute maximum is destroyed only if it is past it in every mix
+  // of failures of the parts that arrived destroyed, and is told the least it
+  // carries in any. Any other is spared: lit, with a warning that says why.
+  let failed = failures(bench, bench.parts.map(destroyed), circuitsOf);
+  const spared = [];
+  for (const [at, entry] of shown.parts.entries()) {
+    if (!entry.destroyed || bench.parts[at].destroyed) continue;
+    const verdicts = [entry, ...failed.answers.map((other) => other.parts[at])];
+    if (failed.untried(at) || !verdicts.every(destroyed)) spared.push(at);
+    else shown.parts[at] = verdicts.reduce((least, one) => (one.amps < least.amps ? one : least));
+  }
+  if (spared.length) {
+    const again = answers(bench, spared);
+    for (const at of spared) shown.parts[at] = again.parts[at];
+    claims.splice(0, claims.length, ...again.claims);
+  }
   // Read from the answer rather than from the bench, so that a part destroyed
   // by this very solve counts: the page may not ask again until something
   // changes.
-  const gone = [...shown.parts.keys()].filter((at) => shown.parts[at].destroyed);
-  if (!gone.length) return shown;
-  const sets = gone.length > 1 ? [gone, ...gone.map((at) => [at])] : [gone];
-  const others = sets.flatMap((failed) =>
-    [OPEN, SHORT].map((model) => answers({ ...bench,
-      parts: bench.parts.map((part, at) => ({ ...part, destroyed: false,
-        model: failed.includes(at) ? { ...part.model, ...model } : part.model })) })));
+  if (shown.parts.some((entry, at) => entry.destroyed && !bench.parts[at].destroyed)) {
+    failed = failures(bench, shown.parts.map(destroyed), circuitsOf);
+  }
   // The row without its raw current: `GMIN` moves that in digits no row shows.
   const row = (answer, at) => JSON.stringify({ ...answer.parts[at], amps: null });
   for (const [at, entry] of shown.parts.entries()) {
     if (entry.destroyed) continue;
     const said = row(shown, at);
-    if (others.some((other) => row(other, at) !== said)) entry.reason += ASSUMES;
+    const moved = failed.answers.some((other) => row(other, at) !== said);
+    entry.reason = [entry.reason, ...caveats(moved, failed.untried(at))].join(". ");
   }
+  // What the note claims is held to the same (OH-522). A part's warning takes
+  // a pin's sentence out of the note, so it is looked for there too.
+  const says = (other, said) => other.claims?.includes(said)
+    || other.parts.some((entry) => entry.warning?.includes(said));
+  shown.note = [...claims.flatMap((said) => [said, ...caveats(
+    failed.answers.some((other) => !says(other, said)), failed.untried(),
+  ).map((caveat) => `${caveat}.`)]), ...advice].join(" ") || null;
   return shown;
 }
 
-//: The two ways a destroyed part can fail, as models that replace its own
-//: numbers (OH-504): a diode that never conducts, and a wire. The wire is an
+//: What a destroyed part may be now, as models that replace its own numbers
+//: (OH-504): as it was, a part that stamps nothing, and a wire. The wire is an
 //: ohm because `GMIN` is lost beside a conductance far larger than that.
-const OPEN = { kind: "diode", forwardVolts: Infinity };
-const SHORT = { kind: "resistor", ohms: 1 };
+const FAILED = [{}, { kind: "open" }, { kind: "resistor", ohms: 1 }];
 
-//: What a live part's reason goes on to say where it rests on a destroyed one.
-const ASSUMES = ". This assumes that a destroyed part in its circuit still " +
+//: How many destroyed parts of one circuit are failed in every mix (OH-522).
+//: Each one more is three times the solves, and four is 80 of them, tried a
+//: second time on the one poll that destroys another part.
+const MOST_FAILED = 4;
+
+//: What is said of a live part, or of the bench, where a destroyed part
+//: failing was seen to change it, and of a part that is spared.
+const ASSUMES = "This assumes that a destroyed part in its circuit still " +
                 "behaves as an intact one";
 
-/** `analyse`, but for what a live part's row assumes of a destroyed one. */
-function answers(bench) {
+//: What is said of either where more parts are destroyed than `MOST_FAILED`,
+//: whatever those that were tried did.
+const UNTRIED = "Not every mix of failures of the destroyed parts here was tried";
+
+const caveats = (moved, untried) => [moved && ASSUMES, untried && UNTRIED].filter(Boolean);
+
+/**
+ * How `many` destroyed parts of one circuit are failed: each mix is one index
+ * into `FAILED` per part. It is every mix but the one already solved up to
+ * `MOST_FAILED` of them, and past that all of them together and each alone.
+ */
+function mixesOf(many) {
+  const places = [...Array(many).keys()];
+  if (many <= MOST_FAILED) {
+    return Array.from({ length: 3 ** many - 1 }, (_, mix) => (
+      places.map((place) => Math.floor((mix + 1) / 3 ** place) % 3)));
+  }
+  return [1, 2].flatMap((how) => [places.map(() => how),
+    ...places.map((alone) => places.map((place) => (place === alone ? how : 0)))]);
+}
+
+/**
+ * The bench's answers with its `gone` parts, one boolean per part, failed as
+ * `mixesOf` says (OH-522): two in one circuit can hold a live part dark unless
+ * one failed short and the other open. Circuits that share only a rail or
+ * ground move nothing in each other, so all are tried at once and the solves
+ * grow with the longest list alone.
+ *
+ * `untried(at)` is whether part `at` is in a circuit with more destroyed parts
+ * than `MOST_FAILED`, of which nothing may be said as if every mix had been
+ * tried, and `untried()` whether any circuit is.
+ */
+function failures(bench, gone, circuitsOf) {
+  const members = new Map();
+  for (const [at, is] of gone.entries()) {
+    if (!is) continue;
+    const [circuit] = circuitsOf(at);
+    members.set(circuit, [...members.get(circuit) ?? [], at]);
+  }
+  const past = (circuit) => members.get(circuit)?.length > MOST_FAILED;
+  const answered = [];
+  for (const parts of members.values()) {
+    for (const [turn, mix] of mixesOf(parts.length).entries()) {
+      answered[turn] ??= bench.parts.map((part, at) => (
+        gone[at] ? { ...part, destroyed: true } : part));
+      for (const [place, at] of parts.entries()) {
+        const part = answered[turn][at];
+        answered[turn][at] = { ...part, model: { ...part.model, ...FAILED[mix[place]] } };
+      }
+    }
+  }
+  return {
+    answers: answered.map((parts) => answers({ ...bench, parts })),
+    untried: (at) => (at === undefined ? [...members.keys()] : circuitsOf(at)).some(past),
+  };
+}
+
+/**
+ * `analyse`, but for what rests on a destroyed part. A part whose index is in
+ * `spared` is not declared destroyed. A bench that solved also carries the
+ * sentences of its note, as the `claims` that rest on the solve and the
+ * `advice` that does not, and `circuitsOf` for `failures`.
+ */
+function answers(bench, spared = []) {
   const report = bench.parts.map((part) => (part.destroyed ? {
     // **Latched, and it has to be.** A blink drives a pin high and then low; a
     // verdict that cleared on the next poll would show a destroyed LED as
@@ -631,6 +720,9 @@ function answers(bench) {
     // and blind every group they reach. What the bench states of it is read
     // after the solve, by `readDevices`.
     if (model?.kind === "i2c_device") continue;
+    // A destroyed part failed open (`FAILED`). No diode that never conducts:
+    // `groups` may join what one could.
+    if (model?.kind === "open") continue;
     const a = nodeOf(terminalKey(index, names[0]));
     const b = nodeOf(terminalKey(index, names[1]));
     // `assumed` on the element too, so that no input is read off a node a
@@ -714,6 +806,24 @@ function answers(bench) {
       : Math.abs(volts) / ohms);
   }
 
+  // The circuit each part is in, whatever its diodes do (OH-522): everything
+  // joined to it through parts, stopping at the `fixed` nodes. An I2C device
+  // joins nothing, and may stand in several.
+  const circuits = nets();
+  const at = (index, name) => nodeOf(terminalKey(index, name));
+  for (const [index, part] of bench.parts.entries()) {
+    if (part.model?.kind === "i2c_device") continue;
+    for (const name of terminalsOf(part)) {
+      if (!fixed.has(at(index, name))) circuits.join(`part:${index}`, at(index, name));
+    }
+  }
+  //: Its own first.
+  const circuitsOf = (index) => [`part:${index}`,
+    ...terminalsOf(bench.parts[index]).map((name) => at(index, name))].map(circuits.find);
+  //: The circuits a pad this board cannot answer for is in.
+  const adrift = new Set(bench.pads.filter((pad) => pad.state === "unknown")
+    .map((pad) => circuits.find(nodeOf(`pad:${pad.name}`))));
+
   //: How many wired parts have one leg in mid-air. See `JUNCTION_NOTE`.
   let midAir = 0;
   //: Driven pins a surviving part warning names, so the bench-level pin note
@@ -747,8 +857,9 @@ function answers(bench) {
       && RAILS[wire.pad] === undefined);
     if (entry.destroyed) {
       // Only here is there a circuit to speak of (OH-504): one that solved,
-      // that this part closes, on pads this board can answer for.
-      if (!blind && reaching.length >= 2) {
+      // that this part closes, and that reaches no pad this board cannot
+      // answer for, through another part or not (OH-522).
+      if (reaching.length >= 2 && !adrift.has(circuitsOf(index)[0])) {
         entry.reason += ", so the circuit shown here is still the intact one";
       }
       continue;
@@ -853,7 +964,11 @@ function answers(bench) {
     // is a destroyed one, and drawing it glowing beside a paragraph saying so
     // lets the picture win the disagreement.
     const killed = assumed || rough ? null : destroys(amps, model);
-    if (killed) {
+    if (killed && spared.includes(index)) {
+      entry.warning = [entry.warning, `Past its ${milliamps(model.absoluteAmps)} ` +
+        `absolute maximum, and not declared destroyed, because a destroyed part ` +
+        `in its circuit may not behave as an intact one now.`].filter(Boolean).join(" ");
+    } else if (killed) {
       entry.drive = "damaged";
       entry.destroyed = true;
       entry.reason = killed;
@@ -893,7 +1008,7 @@ function answers(bench) {
     "floating node. D13 \u2192 resistor \u2192 D12 \u2192 LED \u2192 GND is a current-limited " +
     "LED wired the borrowed way.";
 
-  const notes = [];
+  const claims = [];
   // **A pin past a limit is named whether or not anything lights** (OH-130).
   // D13 driven high and wired with GND onto an LED's one wired leg is 5 V
   // through the pin's own 40 ohms -- at least 125 mA, past the 40 mA absolute
@@ -908,26 +1023,28 @@ function answers(bench) {
     // it is typical, and the file header says what that rules out (OH-161).
     if (named.has(name) || supply.typical === true) continue;
     const sentence = pinSentence(name, amps, bench.supply);
-    if (sentence) notes.push(sentence);
+    if (sentence) claims.push(sentence);
   }
-  notes.push(...readInputs(supply, inputs, volts, nodeOf, solved, grouped,
-                           blindGroups));
+  claims.push(...readInputs(supply, inputs, volts, nodeOf, solved, grouped,
+                            blindGroups));
   // Only where the board has a bus to state a device to: its supply states
   // the input levels, as its description reads input and holds a bus.
   if (reads) {
-    notes.push(...readDevices(bench, report, wiring, nodeOf, solved, grouped,
-                              blindGroups));
+    claims.push(...readDevices(bench, report, wiring, nodeOf, solved, grouped,
+                               blindGroups));
   }
+  const advice = [];
   if (assumed) {
-    notes.push("One part on this bench publishes no electrical model, so no " +
-               "current is reported for any of them: a value stood in for it " +
-               "would decide theirs.");
+    advice.push("One part on this bench publishes no electrical model, so no " +
+                "current is reported for any of them: a value stood in for it " +
+                "would decide theirs.");
   }
   if (bench.parts.length > 1 && midAir
       && !bench.wires.some((wire) => wire.from !== undefined)) {
-    notes.push(JUNCTION_NOTE);
+    advice.push(JUNCTION_NOTE);
   }
-  return answer(notes.length ? notes.join(" ") : null);
+  return { ...answer([...claims, ...advice].join(" ") || null),
+           claims, advice, circuitsOf };
 }
 
 /**
```

**Note 2026-12-25:** Reopened by MOI's blocked sweep: MOI's decider made the decision it waited on: Bound it: per circuit, solve every open/short/intact mix only while that circuit holds at most MOST_FAILED destroyed parts (a small named constant, as the patch already has it). Above the bound, keep the existing all-together and each-alone solves and have the affected live rows and notes say plainly that not every mix of failures was tried, and never latch a live part as destroyed on such a circuit (A per-circuit bound caps the 3^k cost, matches the patch in progress, stays honest above the limit, and is reversible by changing one constant) (question: For destroyed parts that failed in different ways (some short, some open), should the bench bound how many destroyed parts it mixes, or use another method? Mixing every combination costs 3^k solves for k destroyed parts, as OH-522 item 2 notes).

**Note 2026-12-25:** Taken again after the sweep reopened it. The wait is not over: OH-161 still claims webui/static/circuit.js, OH-536 now holds tests/webui/test_circuit.py on loan from it, and OH-491 and OH-504 are still blocked. The patches are tried again on today's master, in a clone.

**Note 2026-12-25:** The decision above keeps the patch's bound and asks two things more past it, which the patch does not do: the destroyed parts failed all together and each alone are still solved, and the rows and the note say plainly that not every mix was tried. That is written now, in a clone, and the branches and the patch here are made again with it.

**Note 2026-12-25:** Waits for OH-161 to give back webui/static/circuit.js and OH-536 tests/webui/test_circuit.py, which it holds on loan from OH-161, and for OH-491 and then OH-504 to land. What the decision asks past the bound is written and reviewed, and is in the patch and on every branch. The branches are `oh-522-owner` at f628a5df, `oh-522-over-491-over-481` at 299ef95a, `oh-522-over-491-over-488` at f2f7be95, `oh-522-over-492-over-491-over-481` at d2e9a556, `oh-522-over-492-over-491-over-488` at d96e87fd, `oh-522-over-514-over-500-over-491` at 1ff79d42, `oh-522-over-515-over-491` at 5a967bd1. Files: webui/static/circuit.js and tests/webui/test_circuit.py.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-491 to be done, OH-504 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
