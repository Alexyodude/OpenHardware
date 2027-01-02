---
id: OH-504
title: A live part's figure can depend on a destroyed one, and nothing on its row
  says so
status: blocked
priority: P2
owner: worker/oh-504
created: '2026-12-25'
---

Found in OH-491, whose patch solves the bench with a destroyed part still in it, as that part's own reason says. Two things stay unsaid, both measured under node on an Uno supply (5 V, 40 ohm source) with that patch. (1) 13 high, two 2.2 V LEDs in series from 13 to GND, the first with `destroyed: true`. The second is told "at least 6.0 mA through it" and drawn lit, and nothing on its row says that this holds only if the destroyed LED still conducts. An LED that burned out open would leave it dark. (Before that patch it was told "no current: nothing is driving it", which a shorted LED would break.) (2) A destroyed LED with no wire on it is still told "the circuit shown here is still the intact one", although no circuit is shown. The same reason goes out when the board publishes no supply, when two rails are joined and when the solve does not settle. Needs: a figure given to a live part whose current depends on a destroyed one says so, a live part that does not depend on it keeps its plain sentence, and the destroyed part's reason speaks of the circuit shown only where one is. Done when tests in tests/webui/test_circuit.py give the series bench, a bench beside a destroyed part that does not depend on it, and the unwired one, and fail on the code before. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py. OH-161 claims them now, so touches is empty and this waits for it. Take it after OH-491, whose patch it builds on.

**Note 2026-12-25:** Skipped by the OH-501/502/504 batch and raised to P2, nothing changed: OH-161 (in progress) still claims webui/static/circuit.js and tests/webui/test_circuit.py, and this builds on OH-491's patch, which is not on master. Take it once OH-491 has landed.

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, so nothing is claimed. The change is built and tested in a copy outside the repository, over OH-491's patch and over the other patches waiting for the same files.

## Milestones

- [x] On the ticket's series bench (13 high, a destroyed LED and a live one in series to GND) the live LED's reason says that it assumes the destroyed part still behaves as an intact one, in a test in tests/webui/test_circuit.py that fails on the code before
- [x] On a bench whose live part does not depend on the destroyed one, the live part's row is the same as with no destroyed part there, in a test
- [x] A destroyed part's reason speaks of the circuit shown only where one was solved for it: not when it is unwired, has one leg wired, the board publishes no supply, two rails are joined, or the solve does not settle, in a test that fails on the code before
- [x] Every test in tests/webui/test_circuit.py passes, on OH-491's patch and over the patches waiting for the same files
- [x] An opus reviewer who did not write the change approves it
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies over OH-491's and its tests pass from it

## Where it stands, 2026-12-25

**The fix is written, reviewed and tested, and is not on master.** It is the patch below, and it stands on OH-491's patch. OH-161 claims both files, so this ticket is `blocked` and claims nothing.

### What it does

- **A live part says what its row rests on.** On 13 high with a destroyed LED and a live one in series to GND, the live one says "at least 6.0 mA through it. This assumes that a destroyed part in its circuit still behaves as an intact one". The figure stays, because OH-491 chose to solve the intact bench.
- **Dependence is measured, not guessed from the wiring.** The bench is solved again with the destroyed parts failed open and failed short (1 ohm), all together and each alone. A live part whose row would say anything else in one of those is told so. One that would say the same keeps its plain sentence, even on the same pin.
- **A destroyed part speaks of "the circuit shown here" only where one was solved for it.** Unwired, one leg wired, no supply, two rails joined, a solve that does not settle, or a pad the board cannot answer for: its reason ends at "is not modelled".
- **Cost:** one solve with nothing destroyed, as before; three with one destroyed part, 2 + 2k with k of them. 0.11 ms a call on the random benches.
- **How:** the old `analyse` is now `answers`, not exported, and `analyse` wraps it.

### What was run

- **tests/webui/test_circuit.py:** 102 passed on OH-491's patch over master, 133 over OH-491 on OH-488 on OH-471, 138 over OH-491 on OH-481, 135 and 140 with OH-492 under each of those, 114 over OH-514 on OH-500 on OH-491, and 139 over that on OH-471. OH-486 (`oh-486-over-471`) and OH-493 (`oh-493-over-481`) go on top without a conflict, 135 and 141 passed.
- **On OH-491's code** three of the four new tests fail. The fourth, that a live part which depends on nothing destroyed keeps its row, passes there and guards against flagging every part.
- **Mutants:** flagging every live part, flagging none, leaving out the parts together, each alone, open, or short, and comparing the raw current: each fails a test.
- **Random benches:** 14,773 with a destroyed part gave 31,596 live rows. 4,174 of them change when the destroyed parts fail in the ways that are tried, and exactly those are flagged. The reviewer's own benches found 3 rows missed, all with two or three destroyed parts that failed in different ways, none of them with a figure: OH-522.
- **The rest of tests/webui**, cores built: 958 passed, 298 skipped, 4 expected failures. This was on the version before the review's fixes, which changed the wrapper and one test.
- **An opus reviewer who did not write it** refused the first version, for one test that a "flag every part" change passed, and approved the second. After that only the wrapping of one docstring changed.
- **From this file:** OH-491's patch and this one, taken out of their tickets, apply to master at 6fc2964a with `git apply --3way`, and tests/webui/test_circuit.py passes, 102 tests. `tools/checkall.py` on that tree: every suite passes; `check_layering`, `check_board_contract` and `check_part_schemas` skip for want of a PICSimLab source checkout; the claim check fails because the two files are OH-161's; every other row passes.
- Not run: a browser.

### Found on the way

- OH-522: five places this does not reach. The one that matters most: a live part can still be destroyed by a circuit that rests on a destroyed one.

### To land it

1. OH-491 lands first. Check that OH-161 no longer claims the two files, then `python tools/tickets.py set OH-504 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
2. Take the patch out of this file and `git apply --3way` it, or cherry-pick the last commit of the local branch for what has landed:
   - OH-491 alone, or with OH-500 and OH-514: `oh-504-owner`
   - with OH-471 and OH-488, and with OH-500 and OH-514 over those: `oh-504-over-491-over-488`
   - with OH-481: `oh-504-over-491-over-481`
   - with OH-492 as well: `oh-504-over-492-over-491-over-488` or `oh-504-over-492-over-491-over-481`
3. **Resolving it by hand** over OH-471's side, both in webui/static/circuit.js: `bench = onePadPerNet(bench);` becomes the first line of `answers`, and `blind` keeps that side's form (`blindNodes`), with the `if (entry.destroyed)` block after it. **Over OH-481, `letGo` in `readDevices` must call `answers` and not `analyse`**, or every re-solve starts its own.
4. Run the suites and `python tools/checkall.py`.

**Note 2026-12-25:** Waits for OH-161 to give back its files and for OH-491 to land. The branches are `oh-504-owner` at 9ac07088, `oh-504-over-491-over-488` at 1eb2fe24, `oh-504-over-491-over-481` at f9d7c7ff, `oh-504-over-492-over-491-over-488` at 4c0a7e8e and `oh-504-over-492-over-491-over-481` at b2f9dbc2. Files: webui/static/circuit.js and tests/webui/test_circuit.py.

## The patch

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index 5fafdfa0..363a9ec1 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -1158,7 +1158,10 @@ def test_a_destroyed_part_is_still_in_the_circuit_that_is_solved(tmp_path):
         assert said in json.dumps(intact), (name, intact)
         for key in ("note", "inputs", "volts"):
             assert dead[key] == intact[key], (name, key)
-        assert dead["parts"][1:] == intact["parts"][1:], name
+        for was, now in zip(intact["parts"][1:], dead["parts"][1:], strict=True):
+            # A neighbour's reason may go on to say what it assumes (OH-504).
+            assert now["reason"].startswith(was["reason"]), name
+            assert {**now, "reason": ""} == {**was, "reason": ""}, name
         assert dead["parts"][0]["drive"] == "damaged", name
         assert dead["parts"][0]["amps"] is None, name
 
@@ -1195,6 +1198,161 @@ def test_a_destroyed_part_does_not_destroy_the_one_beside_it(tmp_path):
         assert poll["note"] == got[0]["note"]
 
 
+#: What a live part's reason ends with where what it says rests on a destroyed
+#: part, and what a destroyed part's says only of a circuit that was solved.
+ASSUMES = (". This assumes that a destroyed part in its circuit still behaves "
+           "as an intact one")
+SHOWN = "so the circuit shown here is still the intact one"
+
+
+def test_a_live_part_says_when_its_figure_rests_on_a_destroyed_one(tmp_path):
+    """**A destroyed part is solved as an intact one, and its neighbour's
+    figure is only as good as that** (OH-504). Two LEDs in series from D13:
+    the first is destroyed, and the second was told "at least 6.0 mA through
+    it" with nothing on its row to say that an LED burnt open leaves it dark.
+
+    Each bench holds one way a destroyed part decides a live one's row:
+    feeding it, holding it dark by shunting it, sharing its pin, sharing it
+    as one of two in series, two that each hold it dark, which only both
+    burning open would light, and one that holds it dark while the other
+    feeds it, which only the first of them burning open would."""
+    got = run(tmp_path, """
+        const dead = {...LED, destroyed: true};
+        const led = (part, from, to) => [
+          {...from, part, terminal: "anode"}, {...to, part, terminal: "cathode"}];
+        const pad = (name) => ({pad: name});
+        const ask = (parts, ...wires) =>
+          analyse({supply: UNO, pads: PADS, parts, wires: wires.flat()}).parts;
+        const small = {...dead, model: {...LED.model, forwardVolts: 1.0,
+                                        seriesOhms: 10}};
+        const sturdy = {...LED, model: {...LED.model, absoluteAmps: 1}};
+        console.log(JSON.stringify({
+          series: ask([dead, LED], led(0, pad("13"), pad("j")),
+                      led(1, pad("j"), pad("GND"))),
+          shunted: ask([small, LED],
+                       led(0, pad("13"), pad("GND")), led(1, pad("13"), pad("GND"))),
+          shared: ask([dead, RESISTOR], led(0, pad("13"), pad("GND")), [
+            {pad: "13", part: 1, terminal: "lead A"},
+            {pad: "GND", part: 1, terminal: "lead B"}]),
+          chained: ask([dead, dead, sturdy], led(0, pad("13"), pad("j")),
+                       led(1, pad("j"), pad("GND")), led(2, pad("13"), pad("GND"))),
+          both: ask([small, small, LED], led(0, pad("13"), pad("GND")),
+                    led(1, pad("13"), pad("GND")), led(2, pad("13"), pad("GND"))),
+          either: ask([small, dead, LED],
+                      led(0, pad("j"), pad("GND")), led(1, pad("13"), pad("j")),
+                      led(2, pad("j"), pad("GND"))),
+        }));
+    """)
+    says = {"series": "at least 6.0 mA through it",
+            "shunted": "no current: nothing is driving it",
+            "shared": "at least",
+            "chained": "at least",
+            "both": "no current: nothing is driving it",
+            "either": "no current: nothing is driving it"}
+    assert set(got) == set(says)
+    for name, plain in says.items():
+        *_, live = got[name]
+        assert live["destroyed"] is False, (name, live)
+        assert live["reason"].startswith(plain), (name, live)
+        assert live["reason"].endswith(ASSUMES), (name, live)
+        assert live["reason"].count(ASSUMES) == 1, (name, live)
+
+
+def test_a_live_part_that_owes_a_destroyed_one_nothing_is_told_plainly(tmp_path):
+    """The other half (OH-504): a sentence on every live part of a bench with
+    one burnt LED on it would say nothing. Each bench is solved with the
+    destroyed LED, and with an intact one that no wire reaches in its place,
+    and the live part's row has to be the same: on another pin, across the
+    rail the destroyed one is across, and on the destroyed one's own pin while
+    neither can conduct or while the destroyed one has a leg in mid-air, which
+    moves only digits no row shows."""
+    got = run(tmp_path, """
+        const dead = {...LED, destroyed: true};
+        const led = (part, from, to) => [
+          {pad: from, part, terminal: "anode"}, {pad: to, part, terminal: "cathode"}];
+        const pads = [...PADS, {name: "A1", state: "high"}];
+        const benches = {
+          otherPin: [led(0, "13", "GND"), led(1, "A1", "GND")],
+          sameRail: [led(0, "5V", "GND"), led(1, "5V", "GND")],
+          midAir: [led(0, "13", "GND").slice(0, 1), led(1, "13", "GND")],
+          bothDark: [led(0, "12", "GND"), led(1, "12", "GND")],
+        };
+        const got = {};
+        for (const [name, [gone, live]] of Object.entries(benches)) {
+          // A gentle LED, so that no live one is destroyed by its own current.
+          const part = {...LED, model: {...LED.model, absoluteAmps: 1}};
+          const ask = (first, wires) => analyse({
+            supply: UNO, pads, parts: [first, part], wires}).parts[1];
+          got[name] = {beside: ask(dead, [...gone, ...live]), alone: ask(LED, live)};
+        }
+        console.log(JSON.stringify(got));
+    """)
+    drives = {"otherPin": "lit", "sameRail": "lit", "midAir": "lit",
+              "bothDark": "off"}
+    assert set(got) == set(drives)
+    for name, drive in drives.items():
+        beside, alone = got[name]["beside"], got[name]["alone"]
+        assert alone["drive"] == drive, (name, alone)
+        assert beside.pop("amps") == pytest.approx(alone.pop("amps")), name
+        assert beside == alone, name
+
+
+def test_a_part_destroyed_on_this_poll_already_qualifies_its_neighbour(tmp_path):
+    """The page solves when something changes, so the poll that destroys a part
+    can be the last one a reader sees (OH-504). An LED across D13 is destroyed
+    by it, and the resistor sharing the pin says so on that same answer. The
+    destroyed one's own verdict is a verdict and is left alone."""
+    got = run(tmp_path, bench("""[
+        {pad: "13", part: 0, terminal: "anode"},
+        {pad: "GND", part: 0, terminal: "cathode"},
+        {pad: "13", part: 1, terminal: "lead A"},
+        {pad: "GND", part: 1, terminal: "lead B"},
+    ]""", parts="[LED, RESISTOR]") + """
+        console.log(JSON.stringify(report.parts));
+    """)
+    gone, live = got
+    assert gone["destroyed"] is True and gone["drive"] == "damaged"
+    assert ASSUMES not in gone["reason"]
+    assert live["drive"] == "lit" and live["reason"].endswith(ASSUMES), live
+
+
+def test_a_destroyed_part_speaks_of_a_circuit_only_where_one_is_shown(tmp_path):
+    """A destroyed LED with no wire on it was told "the circuit shown here is
+    still the intact one" with no circuit shown (OH-504). The same went out
+    with one leg wired, with a leg on a pad nothing here answers for, on a
+    board with no supply, across two joined rails, and from a solve that did
+    not settle. Only the last bench below is solved for it."""
+    got = run(tmp_path, """
+        const dead = {...LED, destroyed: true};
+        const across = (from, part) => [
+          {pad: from, part, terminal: "anode"},
+          {pad: "GND", part, terminal: "cathode"}];
+        const endless = {...LED, model: {...LED.model, seriesOhms: -10}};
+        const ask = (wires, more = {}) => analyse({supply: UNO, pads: PADS,
+          parts: [dead, LED], wires, ...more}).parts[0].reason;
+        const live = across("13", 1);
+        const adrift = [...PADS, {name: "A5", state: "unknown"}];
+        console.log(JSON.stringify({
+          bare: ask([]),
+          unwired: ask(live),
+          oneLeg: ask([...live, {pad: "13", part: 0, terminal: "anode"}]),
+          unknownPad: ask([...live, ...across("A5", 0)], {pads: adrift}),
+          noSupply: ask([...live, ...across("13", 0)], {supply: null}),
+          joinedRails: ask([...live, ...across("GND", 0),
+                            {pad: "5V", part: 0, terminal: "anode"}]),
+          unsettled: ask([...live, ...across("12", 0)], {parts: [dead, endless]}),
+          solved: ask([...live, ...across("13", 0)]),
+        }));
+    """)
+    solved = got.pop("solved")
+    assert SHOWN in solved, solved
+    assert len(got) == 7
+    for name, reason in got.items():
+        assert "destroyed earlier" in reason, (name, reason)
+        assert "not modelled" in reason, (name, reason)
+        assert "circuit shown" not in reason, (name, reason)
+
+
 def test_no_failed_answer_writes_over_a_destroyed_parts_verdict(tmp_path):
     """A destroyed part is in the solve (OH-491), and each answer that gives
     up writes a reason on the parts it gave up on. A destroyed part's reason
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 7312aa15..3abe1635 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -422,6 +422,47 @@ export function milliamps(amps) {
  * node the solve decided, and empty wherever `ok` is false.
  */
 export function analyse(bench) {
+  const shown = answers(bench);
+  if (!shown.ok) return shown;
+  // **A live part's row can rest on a destroyed one** (OH-504), which is
+  // solved as intact because what it does now is not modelled. So the bench is
+  // solved again with the destroyed parts failed open and failed short, all of
+  // them together and each alone, and a live part whose row then says anything
+  // else says what it assumes. Solving finds that where following wires cannot
+  // say it: a part across the same rail owes the destroyed one nothing.
+  //
+  // Read from the answer rather than from the bench, so that a part destroyed
+  // by this very solve counts: the page may not ask again until something
+  // changes.
+  const gone = [...shown.parts.keys()].filter((at) => shown.parts[at].destroyed);
+  if (!gone.length) return shown;
+  const sets = gone.length > 1 ? [gone, ...gone.map((at) => [at])] : [gone];
+  const others = sets.flatMap((failed) =>
+    [OPEN, SHORT].map((model) => answers({ ...bench,
+      parts: bench.parts.map((part, at) => ({ ...part, destroyed: false,
+        model: failed.includes(at) ? { ...part.model, ...model } : part.model })) })));
+  // The row without its raw current: `GMIN` moves that in digits no row shows.
+  const row = (answer, at) => JSON.stringify({ ...answer.parts[at], amps: null });
+  for (const [at, entry] of shown.parts.entries()) {
+    if (entry.destroyed) continue;
+    const said = row(shown, at);
+    if (others.some((other) => row(other, at) !== said)) entry.reason += ASSUMES;
+  }
+  return shown;
+}
+
+//: The two ways a destroyed part can fail, as models that replace its own
+//: numbers (OH-504): a diode that never conducts, and a wire. The wire is an
+//: ohm because `GMIN` is lost beside a conductance far larger than that.
+const OPEN = { kind: "diode", forwardVolts: Infinity };
+const SHORT = { kind: "resistor", ohms: 1 };
+
+//: What a live part's reason goes on to say where it rests on a destroyed one.
+const ASSUMES = ". This assumes that a destroyed part in its circuit still " +
+                "behaves as an intact one";
+
+/** `analyse`, but for what a live part's row assumes of a destroyed one. */
+function answers(bench) {
   const report = bench.parts.map((part) => (part.destroyed ? {
     // **Latched, and it has to be.** A blink drives a pin high and then low; a
     // verdict that cleared on the next poll would show a destroyed LED as
@@ -431,8 +472,7 @@ export function analyse(bench) {
     // is what a person does with a burnt LED.
     drive: "damaged", amps: null, destroyed: true, warning: null, device: null,
     reason: "destroyed earlier by more current than its absolute maximum. " +
-            "What a destroyed part does electrically is not modelled, so the " +
-            "circuit shown here is still the intact one",
+            "What a destroyed part does electrically is not modelled",
   } : {
     drive: "unanswerable", amps: null, destroyed: false,
     reason: "not wired to anything", warning: null, device: null,
@@ -460,9 +500,10 @@ export function analyse(bench) {
     if (wire.from !== undefined) wired.add(wire.from.part);
   }
   // **A destroyed part is in the solve and out of the reporting** (OH-491).
-  // Its own reason says the circuit shown is still the intact one, so the
-  // netlist keeps every wired part. Its verdict is already decided and
-  // permanent, so everything below that writes one is limited to `alive`.
+  // What it does now is not modelled, so the netlist keeps every wired part as
+  // the intact one, and its reason says so once that is solved. Its verdict is
+  // already decided and permanent, so everything below that writes one is
+  // limited to `alive`.
   const alive = [...wired].filter((index) => !report[index].destroyed);
   for (const index of alive) report[index].reason = "";
 
@@ -680,7 +721,7 @@ export function analyse(bench) {
   //: the destroyed verdict names the part's current, not the pin's.
   const named = new Set();
   for (const [index, part] of bench.parts.entries()) {
-    if (!alive.includes(index)) continue;
+    if (!wired.has(index)) continue;
     const entry = report[index];
     const names = terminalsOf(part);
     // A device is reported by `readDevices` after this loop. It must not
@@ -704,6 +745,14 @@ export function analyse(bench) {
     const blind = bench.wires.some((wire) =>
       wire.part === index && padState.get(wire.pad) === "unknown"
       && RAILS[wire.pad] === undefined);
+    if (entry.destroyed) {
+      // Only here is there a circuit to speak of (OH-504): one that solved,
+      // that this part closes, on pads this board can answer for.
+      if (!blind && reaching.length >= 2) {
+        entry.reason += ", so the circuit shown here is still the intact one";
+      }
+      continue;
+    }
     if (blind) {
       entry.reason = "wired to a pad this board description cannot answer for";
       continue;
```

**Note 2026-12-26:** No blocker MOI can check, per MOI's blocked sweep: MOI cannot tell what it waits on: The latest note (2026-12-25) says the ticket was taken and built in a copy outside the repository, over OH-491's unlanded patch. Its last sentence is cut off mid-word at "the same fil", so I can't tell what, if anything, it still waits on. Nothing in the visible text names a ticket, date, commit, fi. The sweep rechecks it on 2027-01-02; a note naming what it waits on (a ticket, an owner decision or an outside dependency) is read before then, and if its rechecks find no change it goes to the owner to close.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-491 to be done, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
