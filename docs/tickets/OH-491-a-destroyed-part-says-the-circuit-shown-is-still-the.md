---
id: OH-491
title: A destroyed part says the circuit shown is still the intact one, but it is
  solved without that part
status: blocked
priority: P2
owner: worker/oh-491
created: '2026-12-24'
---

Found in OH-482. `analyse` in webui/static/circuit.js leaves a part marked `destroyed` out of the solve (the `wired` set, and what is built from it), while the reason it gives for that part says "the circuit shown here is still the intact one". Measured under node on master, on an Uno supply (5 V, 40 ohm source). (1) 13 high and a bare 2.2 V LED (30 ohm) from 13 to GND: the note says "Pin 13 carries at least 40 mA, past the 20 mA ...". The same LED with `destroyed: true`: the note becomes "Drag from a pad to a terminal. A part needs a complete circuit ...", as if nothing were wired. (2) 13 high, 22 ohm from 13 to GND, and an LED from A0 to 13 with A0 high: the resistor is told pin 13 carries at least 76 mA with the LED intact, and at least 81 mA with it destroyed, the figure without the LED. So one of the two is wrong: the sentence, or the solve. A choice is needed first: solve with the destroyed part in place, as the sentence says, or say that the circuit shown is the one without it, which is not known to be what a burnt part does either. Needs: the reason a destroyed part gives and the circuit solved for the rest of the bench agree, and a bench whose only part is destroyed is not told that nothing is wired. Done when a test in tests/webui/test_circuit.py gives both benches and fails on the code before. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it. The patches of OH-474, OH-483 and OH-482 wait for the same files and do not change this.

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, on origin/master and over the patches waiting for the same files.

## Milestones

- [x] `analyse` given the ticket's first bench with the LED `destroyed` (13 high, one LED from 13 to GND) does not say that nothing is wired, in a test in tests/webui/test_circuit.py that fails on the code before
- [x] `analyse` given the ticket's second bench (22 ohm from 13 to GND, an LED from A0 to 13) gives the resistor the circuit that the destroyed LED's own reason names, in a test that fails on the code before
- [x] A destroyed part keeps its verdict, its reason and no current on every path (no supply, two rails joined, a circuit that does not settle), and every test already in tests/webui/test_circuit.py passes
- [x] The change applies over the patches waiting for the same files, failing nothing there that they do not already fail
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master and its tests pass from it

## Where it stands, 2026-12-25

**The fix is written, reviewed and tested, and is not on master.** It is the patch below. OH-161 claims both files, so this ticket is `blocked` and claims nothing. It needs none of the other waiting patches: it applies to master alone, and over them as listed under "To land it".

### The choice

**The solve keeps the destroyed part, as its reason says.** The other answer, changing the sentence and leaving the part out, does harm: the current it carried moves to its neighbours. With 13 high, one LED from 13 to GND destroyed and another from 13 to 12 and 11, both low, the second carries 17.23 mA. Solved without the first it is given 30.27 mA, past its 30 mA maximum, and is destroyed on the next poll with nothing on the bench changed. An opus critic asked to argue against this choice confirmed it. Neither answer is known to be what a burnt part does, and the reason still says so.

### What it does

- **Bench 1** (13 high, one destroyed LED from 13 to GND): the note says "Pin 13 carries at least 40 mA ..." as with the LED intact.
- **Bench 2** (22 ohm from 13 to GND, a destroyed LED from A0 to 13): the resistor is told 76 mA, as with the LED intact, not 81.
- **The verdict stays.** A destroyed part keeps `damaged`, no current and its own reason when the board publishes no supply, when two rails are joined, and when the solve does not settle.
- **What the sketch reads changes too.** An input held through a destroyed part is posted as on the intact bench. With 13 high, a destroyed LED from 13 to input 12 and 231 ohm from 12 to GND, 12 was posted low and is now open, at 2.15 V.
- **How:** `wired` holds every wired part and goes into the netlist; `alive` is `wired` less the destroyed ones, and everything that writes a verdict is limited to it.

### Where the note can still differ from the intact bench's

- A pin that the LED's own warning named is named in the note once that warning is replaced by the destroyed reason. The fact is not lost.
- The sentence about a leg in mid-air is not given when only a destroyed part has one. It was not before either.

### What was run

- **Every suite passes** with the patch on 11078026, cores rebuilt. After the review's two small changes (a comment and a test) tests/webui was run again. `tools/checkall.py`, run on master at b3cf7e82 with the patch taken from this file: `check_layering`, `check_board_contract` and `check_part_schemas` skip for want of a PICSimLab source checkout, the claim check fails because the two files are OH-161's, which is what this ticket waits for, and every other row passes.
- **Two of the three new tests fail on the code before**, and each of the three benches in the first fails there on its own. The third test guards the split: putting `wired` back at any one of the five places that use `alive` fails at least one test.
- **Random benches:** of 60,000, 20,285 had a destroyed part. Against the same bench intact, 706 answers for other parts or inputs differed before, and 5 of those destroyed a neighbour. After, none differ, and no destroyed verdict is written over.
- **Over the waiting patches:** tests/webui/test_circuit.py passes over OH-476, over OH-488 on master, over OH-488 on OH-471, and over OH-481 on OH-471. The last two conflict in one place, resolved in the branches below. The random benches give the same result over all four.
- **An opus reviewer who did not write it approved it.** It then approved the two small changes its review led to, and the version over OH-488 on OH-471.
- **From this file:** the patch taken out of this ticket applies to master at b3cf7e82 with `git apply`, and tests/webui/test_circuit.py passes, 98 tests.
- Not run: a browser.

### Found on the way

- OH-504: a live part's figure can depend on a destroyed one, and nothing on its row says so; and the destroyed reason speaks of "the circuit shown here" where none is shown.

### To land it

1. Check that OH-161 no longer claims the two files, then `python tools/tickets.py set OH-491 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
2. Take the patch out of this file and `git apply --3way` it, or cherry-pick the last commit of the local branch `oh-491-owner`. This holds on master alone, and with OH-474, OH-483, OH-482, OH-488 or OH-476 landed.
3. **If OH-471 landed first**, cherry-pick the last commit of `oh-491-over-488` (OH-488's stack) or `oh-491-over-481` (OH-481's stack) instead. Resolving it by hand: in the branch for a solve that did not settle, keep OH-471's side and write `of alive)` where it has `of wired)`.
4. Run the suites and `python tools/checkall.py`.

**Note 2026-12-25:** Waits for OH-161 to give back its files. The branches are `oh-491-owner` at 3b39e267, `oh-491-over-488` at 512ab522 and `oh-491-over-481` at 3e8c5d05. Files: webui/static/circuit.js and tests/webui/test_circuit.py.

## The patch

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 2788eeef..5fafdfa0 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -1111,6 +1111,123 @@ def test_a_destroyed_part_is_not_revived_by_unwiring_it(tmp_path):
     assert got["destroyed"] is True
 
 
+def test_a_destroyed_part_is_still_in_the_circuit_that_is_solved(tmp_path):
+    """**The circuit shown is the intact one, as the part's reason says**
+    (OH-491). A bench whose LED arrives `destroyed` was solved without it: an
+    LED alone across D13 was told nothing was wired, and a resistor sharing
+    the pin was given the current it would carry with the LED gone.
+
+    So each bench is solved twice, once with the LED intact and once with it
+    destroyed, and everything but the LED's own entry has to agree. In the
+    second bench the LED feeds D13's net from A0, so leaving it out moves the
+    resistor's current. In the third it is what holds input 12 up, so leaving
+    it out posts a low to the sketch."""
+    got = run(tmp_path, """
+        const pads = [{name: "13", state: "high"}, {name: "A0", state: "high"},
+                      {name: "12", state: "input"}, {name: "GND", state: "unknown"}];
+        const load = {...RESISTOR, model: {...RESISTOR.model, ohms: 22}};
+        const benches = {
+          alone: {parts: [LED], wires: [
+            {pad: "13", part: 0, terminal: "anode"},
+            {pad: "GND", part: 0, terminal: "cathode"}]},
+          shared: {parts: [LED, load], wires: [
+            {pad: "A0", part: 0, terminal: "anode"},
+            {pad: "13", part: 0, terminal: "cathode"},
+            {pad: "13", part: 1, terminal: "lead A"},
+            {pad: "GND", part: 1, terminal: "lead B"}]},
+          read: {parts: [LED, RESISTOR], wires: [
+            {pad: "13", part: 0, terminal: "anode"},
+            {pad: "12", part: 0, terminal: "cathode"},
+            {pad: "12", part: 1, terminal: "lead A"},
+            {pad: "GND", part: 1, terminal: "lead B"}]},
+        };
+        const supply = {...UNO, inputLowVolts: 1.5, inputHighVolts: 3.0};
+        const got = {};
+        for (const [name, {parts, wires}] of Object.entries(benches)) {
+          const [led, ...others] = parts;
+          const solved = (first) =>
+            analyse({supply, pads, parts: [first, ...others], wires});
+          got[name] = {intact: solved(led), dead: solved({...led, destroyed: true})};
+        }
+        console.log(JSON.stringify(got));
+    """)
+    for name, said in (("alone", "Pin 13 carries at least 40 mA"),
+                       ("shared", "Pin 13 carries at least 76 mA"),
+                       ("read", '"12": "open"')):
+        intact, dead = got[name]["intact"], got[name]["dead"]
+        assert said in json.dumps(intact), (name, intact)
+        for key in ("note", "inputs", "volts"):
+            assert dead[key] == intact[key], (name, key)
+        assert dead["parts"][1:] == intact["parts"][1:], name
+        assert dead["parts"][0]["drive"] == "damaged", name
+        assert dead["parts"][0]["amps"] is None, name
+
+
+def test_a_destroyed_part_does_not_destroy_the_one_beside_it(tmp_path):
+    """Three polls of one bench, with the latch carried as `board3d.js`
+    carries it (OH-491). An LED from D13 to ground is destroyed on the first,
+    and an LED from D13 to two low pins is inside its rating. Solved without
+    the first, the second is given 30.27 mA, past its 30 mA absolute maximum:
+    it was destroyed on the next poll with nothing on the bench changed."""
+    got = run(tmp_path, """
+        const pads = [{name: "13", state: "high"}, {name: "12", state: "low"},
+                      {name: "11", state: "low"}, {name: "GND", state: "unknown"}];
+        const wires = [
+          {pad: "13", part: 0, terminal: "anode"},
+          {pad: "GND", part: 0, terminal: "cathode"},
+          {pad: "13", part: 1, terminal: "anode"},
+          {pad: "12", part: 1, terminal: "cathode"},
+          {pad: "11", part: 1, terminal: "cathode"}];
+        let parts = [LED, LED];
+        const polls = [];
+        for (let poll = 0; poll < 3; poll++) {
+          const report = analyse({supply: UNO, pads, parts, wires});
+          polls.push(report);
+          parts = parts.map((part, at) =>
+            ({...part, destroyed: report.parts[at].destroyed}));
+        }
+        console.log(JSON.stringify(polls));
+    """)
+    for poll in got:
+        assert poll["parts"][0]["drive"] == "damaged", poll
+        assert poll["parts"][1]["drive"] == "lit", poll
+        assert poll["parts"][1]["amps"] == pytest.approx(0.01723, abs=1e-5)
+        assert poll["note"] == got[0]["note"]
+
+
+def test_no_failed_answer_writes_over_a_destroyed_parts_verdict(tmp_path):
+    """A destroyed part is in the solve (OH-491), and each answer that gives
+    up writes a reason on the parts it gave up on. A destroyed part's reason
+    is already decided, so none of them may reach it.
+
+    The last bench needs a part nobody publishes: a diode whose series
+    resistance is negative wants to be off when it is on and on when it is
+    off, which is the only way found to make `solve` run out of passes."""
+    got = run(tmp_path, """
+        const dead = {...LED, destroyed: true};
+        const across = (from, part) => [
+          {pad: from, part, terminal: "anode"},
+          {pad: "GND", part, terminal: "cathode"}];
+        const short = [{pad: "5V", part: 0, terminal: "anode"}];
+        const endless = {...LED, model: {...LED.model, seriesOhms: -10}};
+        console.log(JSON.stringify([
+          analyse({supply: null, pads: PADS, parts: [dead, LED],
+                   wires: [...across("13", 0), ...across("13", 1)]}),
+          analyse({supply: UNO, pads: PADS, parts: [dead, LED],
+                   wires: [...across("GND", 0), ...short, ...across("13", 1)]}),
+          analyse({supply: UNO, pads: PADS, parts: [dead, endless],
+                   wires: [...across("12", 0), ...across("13", 1)]}),
+        ]));
+    """)
+    said = ("publishes no supply", "shorts two supplies", "could not be solved")
+    for answer, reason in zip(got, said, strict=True):
+        dead, alive = answer["parts"]
+        assert reason in alive["reason"], (reason, alive)
+        assert dead["drive"] == "damaged", reason
+        assert dead["amps"] is None, reason
+        assert "destroyed earlier" in dead["reason"], (reason, dead)
+
+
 def test_three_parts_inside_their_ratings_can_still_overload_the_pin(tmp_path):
     """**The case that separates the two objects completely.**
 
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 6452f38a..7312aa15 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -452,19 +452,19 @@ export function analyse(bench) {
   const volts = {};
   const answer = (note) => ({ ok: true, note, parts: report, inputs, volts });
 
-  // **A destroyed part is out of the reporting from here on.** Its verdict is
-  // already decided and permanent; every branch below writes a verdict, so the
-  // set they iterate is the wired parts that are still alive.
   const wired = new Set();
   for (const wire of bench.wires) {
-    if (!report[wire.part]?.destroyed) wired.add(wire.part);
+    wired.add(wire.part);
     // The from-end is a part too (OH-116), and a part reached only that way
     // is every bit as wired.
-    if (wire.from !== undefined && !report[wire.from.part]?.destroyed) {
-      wired.add(wire.from.part);
-    }
+    if (wire.from !== undefined) wired.add(wire.from.part);
   }
-  for (const index of wired) report[index].reason = "";
+  // **A destroyed part is in the solve and out of the reporting** (OH-491).
+  // Its own reason says the circuit shown is still the intact one, so the
+  // netlist keeps every wired part. Its verdict is already decided and
+  // permanent, so everything below that writes one is limited to `alive`.
+  const alive = [...wired].filter((index) => !report[index].destroyed);
+  for (const index of alive) report[index].reason = "";
 
   if (!bench.parts.length) return answer(null);
   if (!wired.size) {
@@ -473,7 +473,7 @@ export function analyse(bench) {
                   "can say what it is doing.");
   }
   if (!bench.supply) {
-    for (const index of wired) {
+    for (const index of alive) {
       report[index].reason =
         "this board publishes no supply or output-drive model, so nothing " +
         "here can say what a pin drives";
@@ -556,7 +556,7 @@ export function analyse(bench) {
   }
 
   if (shorted.length) {
-    for (const index of wired) {
+    for (const index of alive) {
       report[index].reason = "in a circuit that shorts two supplies together";
     }
     return { ok: false, parts: report, inputs, volts,
@@ -621,7 +621,7 @@ export function analyse(bench) {
 
   const solved = solve({ nodes: count, elements });
   if (!solved.ok) {
-    for (const index of wired) report[index].reason = "in a circuit that could not be solved";
+    for (const index of alive) report[index].reason = "in a circuit that could not be solved";
     return { ok: false, parts: report, inputs, volts,
              note: "This circuit did not settle in " + MAX_PASSES + " passes. " +
                    "Nothing is being shown for it rather than a guess." };
@@ -680,7 +680,7 @@ export function analyse(bench) {
   //: the destroyed verdict names the part's current, not the pin's.
   const named = new Set();
   for (const [index, part] of bench.parts.entries()) {
-    if (!wired.has(index)) continue;
+    if (!alive.includes(index)) continue;
     const entry = report[index];
     const names = terminalsOf(part);
     // A device is reported by `readDevices` after this loop. It must not
```

**Note 2026-12-26:** No blocker MOI can check, per MOI's blocked sweep: its notes name nothing MOI can check. The sweep rechecks it on 2027-01-02; a note naming what it waits on (a ticket, an owner decision or an outside dependency) is read before then, and if its rechecks find no change it goes to the owner to close.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
