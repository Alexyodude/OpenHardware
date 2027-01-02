---
id: OH-531
title: The board is told a level or a voltage that rests on a destroyed part, and
  nothing says so
status: blocked
priority: P2
owner: worker/oh-531
created: '2026-12-25'
---

Found in OH-522, whose patch makes a row, a verdict and a note say when they rest on a destroyed part. What the bench posts to the board does not. `analyse` in webui/static/circuit.js returns `inputs` and `volts` from the bench solved with the destroyed part intact, `applyCircuit` in webui/static/board3d.js posts them, and the sketch reads them. The note names an input only where its level is in doubt, so for a plain high or low nothing is said anywhere.

Measured under node on OH-522's patch, with an Uno supply (5 V, 40 ohm source) that states input levels of 3 V and 1.5 V: 231 ohm from 5V to input 12, and a destroyed LED (2.2 V, 30 ohm) from 12 to GND the wrong way round, cathode on 12. The board is told 12 is high at 5.00 V, and the note is empty. With the LED gone 12 is the same. With it failed short, as 1 ohm, 12 is low at 0.02 V. The resistor's own row does say what it assumes.

An I2C part's `device` is likely the same, since `readDevices` finds what holds its pins from the same solve, but that was not measured.

Choose first: post the intact bench's level and say in the note what it assumes, or post open where the mixes of failures disagree. OH-491 chose to post the intact bench's, and open is what the bench already posts for a voltage it cannot decide. `failures` in OH-522's patch already gives the answer of every mix, with its `inputs` and `volts`, so neither choice costs a solve.

Done when a test in tests/webui/test_circuit.py gives this bench, holds the choice, holds that an input in a circuit of its own is posted and described as before, and fails on the code before. Take it after OH-522. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/circuit.js and tests/webui/test_circuit.py are still OH-161's, and OH-522 has not landed, so nothing is claimed. The change is built and tested in a copy outside the repository, over OH-522's patch and over the other patches waiting for the same files.

**The choice:** the board is posted the intact bench's level and voltage, as OH-491 chose, and the note says which of them assume that a destroyed part still behaves as an intact one. A level is not permanent, as a verdict is, and "open" would be a third guess: it tells the sketch that nothing drives a pad which every mix of failures may be driving.

## Milestones

- [x] 1. On the ticket's bench the note says that 12 is posted high at 5.00 V and what that assumes; the test fails on the code before
- [x] 2. An input in a circuit of its own is posted and described as before, also beside a circuit with more destroyed parts than are tried
- [x] 3. An input told that nothing drives it is named too, where a destroyed part failed short would drive it
- [x] 4. An I2C part's `device` that rests on a destroyed part is measured, and a test holds that it says so
- [x] 5. The circuit suite passes on the patch over OH-522 and on each branch where it meets the other waiting patches
- [x] 6. An opus reviewer approves the patch

## Where it stands, 2026-12-25

**The fix is written, reviewed and tested, and is not on master.** It is the patch at the end, and it stands on OH-522's, which stands on OH-504's and OH-491's. OH-161 claims both files, so this ticket is `blocked` and claims nothing.

### What it does

- **The bench above** now has the note "The board is told 12 is high at 5.00 V. This assumes that a destroyed part in its circuit still behaves as an intact one." What is posted is the same as before.
- **Which inputs are named:** each one that some mix of failures would post at another level, at a voltage more than 1 mV away, or without the note's sentence about it. An input nothing drives reads "nothing drives 12". In a circuit with more destroyed parts than `MOST_FAILED`, of which not every mix is tried, every input in it is named.
- **An input the note already speaks of** is not named twice: that sentence is followed by what it assumes.
- **An input in a circuit of its own** is described as with no destroyed part, also beside five of them. OH-522's patch qualified its sentence beside five, or where a rounding error turned its last printed digit.
- **An I2C part's `device`:** measured, and its row already says so on OH-504's patch, which compares the whole row. Only a test is added.
- **How:** `answers` also returns `spoken`, the inputs each sentence names, and `circuitsOf` takes a pad's name too. `analyse` compares the mixes OH-522 already solves, so nothing is solved again.
- **One wording change:** the sentence about a level between the two prints the voltage as it is posted, so 1.875 V reads 1.88 V and not 1.87 V.

### What it leaves

- One sentence can name two inputs, "11 is at 2.50 V and 12 is at 2.50 V, between ...". If only 12 rests on a destroyed part, what it assumes is still said of both. That is a needless caution, as before, and not a false claim.
- A destroyed LED from an unknown pad to an input: the note is empty on this patch alone, as it is for a live LED there. "open" is posted either way. The branches over OH-481 and over OH-515 do say it.

### What was run

- **tests/webui/test_circuit.py:** 110 passed over OH-522. Over OH-491 on OH-481: 148, on OH-488: 143, and with OH-492 under each: 150 and 145. Over OH-514 and OH-500: 123. Over OH-515: 151.
- **On the code before** the two tests about inputs fail and the one about a device passes.
- **Mutants:** 19 of 20 fail a test here, and 24 of 25 on the branch over OH-515. The one left on each, `?? 0` for `?? Infinity`, changes nothing: an input at 0 V is low, and the level is compared too.
- **Random benches:** about 45,000 on an earlier form and 4,993 on this one, checked against every mix solved apart. The only difference is the wording change above. Of 1,600 with an input exactly at a stated level beside a destroyed LED, none was wrong. The reviewer ran 24,766 more, and in none did a mix fail to settle.
- **Every suite**, run on the tree the next line names, cores built: tests/webui 1075 passed, 298 skipped, 4 xfailed; the others 2455 passed, 507 skipped, 2 xfailed. The eight checkers pass, but for three that skip for want of a PICSimLab source checkout. `tools/checkall.py` passed whole before the last amend, which changed two comments.
- **From this file:** OH-491's patch, OH-504's, OH-522's and this one, taken out of their tickets, apply to master at 39f8918e with `git apply --3way` and give the files of `oh-531-owner` byte for byte.
- **An opus reviewer who did not write it** approved it, with four minor findings: two comments, since fixed, and the two items above.
- Not run: a browser.

### To land it

1. OH-491, OH-504 and OH-522 land first. Check that OH-161 no longer claims the two files, then `python tools/tickets.py set OH-531 --touch webui/static/circuit.js tests/webui/test_circuit.py`.
2. Take the patch out of this file and `git apply --3way` it, or cherry-pick the last commit of the local branch for what has landed:
   - OH-522 alone: `oh-531-owner`
   - with OH-481: `oh-531-over-491-over-481`
   - with OH-488: `oh-531-over-491-over-488`
   - with OH-481 and OH-492: `oh-531-over-492-over-491-over-481`
   - with OH-488 and OH-492: `oh-531-over-492-over-491-over-488`
   - with OH-500 and OH-514: `oh-531-over-514-over-500-over-491`
   - with OH-500, OH-516 and OH-515, on OH-471 and without OH-514: `oh-531-over-515-over-491`
3. **Resolving it by hand**, where one pad can carry several names (every branch but `oh-531-owner` and the one over OH-514): keep `onePadPerNet` in `answers`, because moving it to `analyse` breaks OH-522's count of solves. `answers` returns its `pads`, and `sits`, the voltage each input sits at, filled in `readInputs` only where a voltage is posted or said. `resting` is then a list of pads, each named once by its printed name, and a voltage is given only where one was posted. Those five branches have one more test, `test_a_pad_that_rests_on_a_destroyed_part_is_named_once_on_any_board`; take it with them.
4. Run the suites and `python tools/checkall.py`.

**Note 2026-12-25:** Waits for OH-161 to give back its files and for OH-522 to land, which waits for OH-504 and OH-491. The branches are `oh-531-over-491-over-481` at 55ac6748, `oh-531-over-491-over-488` at 8dc9dcf1, `oh-531-over-492-over-491-over-481` at f536314f, `oh-531-over-492-over-491-over-488` at 6b931a78, `oh-531-over-514-over-500-over-491` at c543cae3, `oh-531-over-515-over-491` at 2a2cc587, `oh-531-owner` at 081fd444. Files: webui/static/circuit.js and tests/webui/test_circuit.py.

## The patch

```diff
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index aab905b4..17e73274 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -1484,6 +1484,138 @@ def test_the_note_says_when_it_rests_on_a_destroyed_part(tmp_path):
     assert rest == got["bare"]
 
 
+#: What an Uno that states its input levels answers, with 12 an input as 11 is.
+POSTED = LINK + """
+    const pads = PADS.map((pad) => (pad.name === "12" ? {...pad, state: "input"} : pad))
+      .reverse();
+    const supply = {...UNO, inputLowVolts: 1.5, inputHighVolts: 3.0};
+    const of = (size) => ({...RESISTOR, model: {...RESISTOR.model, ohms: size}});
+    const post = (parts, ...wires) => {
+      const {inputs, volts, note} = analyse({supply, pads, parts, wires: wires.flat()});
+      return {level: inputs["12"], volts: volts["12"] ?? null, other: inputs["11"], note};
+    };
+"""
+
+
+def test_the_note_says_which_inputs_rest_on_a_destroyed_part(tmp_path):
+    """**What the board is posted rests on a destroyed part as a row does**
+    (OH-531), and a sketch reads it. 231 ohm from 5V to input 12 and a
+    destroyed LED from 12 to ground the wrong way round: 12 is posted high at
+    5.00 V, and with that LED failed short it is low at 0.02 V. The intact
+    bench's level is posted, as OH-491 chose, and the note says what it
+    assumes.
+
+    So does an input nothing drives unless that LED failed short, whether to
+    a rail or to a node between the two levels, one whose voltage moves and
+    whose level does not, and one that a tenth of a millivolt takes past a
+    level. A sentence the note already had about an input is not said twice,
+    though another input it names rests on nothing. And so does any input in a
+    circuit with a fifth destroyed part, of which not every mix was tried: each
+    here has one leg wired, so with four of them no mix moves a thing."""
+    got = run(tmp_path, POSTED + """
+        const crowd = (many) => post([of(231), ...Array(many).fill(dead)], pull,
+          Array.from({length: many}, (_, at) => ({pad: "12", part: at + 1, terminal: "cathode"})));
+        const pull = ohms(0, "5V", "12");
+        console.log(JSON.stringify({
+          high: post([of(231), dead], pull, link(1, "GND", "12")),
+          open: ["5V", "GND"].map((rail) => post([dead],
+            rail === "5V" ? link(0, "12", rail) : link(0, rail, "12"))),
+          mid: post([dead, of(1e4), of(1e4)], link(0, "11", "12"),
+                    ohms(1, "5V", "11"), ohms(2, "11", "GND")),
+          moved: post([of(1000), dead, of(9000)], pull, link(1, "12", "j"), ohms(2, "j", "GND")),
+          edge: post([of(1400.1333), of(600), of(1e7), dead], ohms(0, "5V", "12"),
+                     ohms(1, "12", "GND"), ohms(2, "12", "j"), link(3, "5V", "j")),
+          both: post([of(231), dead, dead], pull, link(1, "GND", "12"), link(2, "11", "5V")),
+          pair: post([of(1e4), of(1e4), of(1e4), of(1e4), dead],
+                     ohms(0, "5V", "11"), ohms(1, "11", "GND"), link(4, "GND", "12"),
+                     ohms(2, "5V", "12"), ohms(3, "12", "GND")),
+          crowd: [crowd(4), crowd(5)],
+          blind: post([{...RESISTOR, destroyed: true}], ohms(0, "A0", "12")),
+        }));
+    """)
+
+    def told(what: str) -> str:
+        return f"The board is told {what}. {ASSUMED}"
+
+    assert (got["high"]["level"], got["high"]["volts"]) == ("high", pytest.approx(5, abs=1e-3))
+    assert got["high"]["note"] == told("12 is high at 5.00 V")
+    for one in got["open"]:
+        assert one == {"level": "open", "volts": None, "other": "open",
+                       "note": told("nothing drives 12")}
+    assert got["mid"]["volts"] is None
+    assert got["mid"]["note"].endswith(told("nothing drives 12")), got["mid"]
+    assert got["moved"]["level"] == "high" and 4.6 < got["moved"]["volts"] < 4.9
+    assert got["moved"]["note"] == told(f"12 is high at {got['moved']['volts']:.2f} V")
+    assert got["edge"]["level"] == "low"
+    assert got["edge"]["note"] == told("12 is low at 1.50 V")
+    assert got["both"]["other"] == "open"
+    assert got["both"]["note"] == told("nothing drives 11 and 12 is high at 5.00 V")
+    assert got["pair"]["note"].startswith("11 is at 2.50 V and 12 is at 2.50 V, between")
+    assert got["pair"]["note"].endswith(f"samples that voltage. {ASSUMED}")
+    assert [one["level"] for one in got["crowd"]] == ["high", "high"]
+    assert [one["note"] for one in got["crowd"]] == [None, told("12 is high at 5.00 V")]
+    assert got["blind"]["level"] == "open"
+    assert got["blind"]["note"].startswith("12 would read whatever a part with no")
+    assert got["blind"]["note"].endswith(f"nothing drives it. {ASSUMED}")
+
+
+def test_an_input_no_destroyed_part_moves_is_posted_plainly(tmp_path):
+    """The other half (OH-531). A divider holds input 12 in a circuit of its
+    own, at 3.125, 1.875 and 4.375 V, which end in the half a hundredth that
+    a rounding error turns, beside a destroyed LED on D13. What is said of 12
+    is what is said with no LED there, and stays so beside five, which are too
+    many to try. Nor does it matter that five hang on the rail 12 is wired to.
+
+    A destroyed LED in the input's own circuit that moves it by less than a
+    converter can tell, here behind 10 megohm, is not named either."""
+    got = run(tmp_path, POSTED + """
+        const held = [ohms(0, "5V", "12"), ohms(1, "12", "GND")].flat();
+        const beside = (many, size) => post([of(size), of(8000 - size), ...Array(many).fill(dead)],
+          held, Array.from({length: many}, (_, at) => link(at + 2, "13", "GND")).flat());
+        const railed = (part) => post([RESISTOR, ...Array(5).fill(part)], ohms(0, "5V", "GND"),
+          {pad: "12", part: 0, terminal: "lead A"},
+          Array.from({length: 5}, (_, at) => link(at + 1, "GND", "5V")).flat());
+        console.log(JSON.stringify({
+          beside: [3000, 5000, 1000].map((size) => [0, 1, 5].map((many) => beside(many, size))),
+          railed: [LED, dead].map(railed),
+          slight: post([of(231), dead, of(1e7)], ohms(0, "5V", "12"),
+                       link(1, "j", "12"), ohms(2, "j", "GND")),
+        }));
+    """)
+    for (bare, *others), volts in zip(got["beside"], (3.125, 1.875, 4.375), strict=True):
+        assert bare["volts"] == pytest.approx(volts, abs=1e-5)
+        for one in others:
+            pin, _, rest = one.pop("note").partition(f" {ASSUMED}")
+            assert pin.startswith("Pin 13 carries at least"), one
+            assert rest.strip() == (bare["note"] or "")
+            assert one == {name: bare[name] for name in one}
+    assert "12 is at 1.88 V" in got["beside"][1][0]["note"]
+    plain, crowded = got["railed"]
+    assert plain == crowded and plain["level"] == "high"
+    assert got["slight"]["level"] == "high" and got["slight"]["note"] is None
+
+
+def test_a_device_says_when_it_rests_on_a_destroyed_part(tmp_path):
+    """An MCP9808's address and supply are posted as an input is (OH-531), and
+    its own row is where that is said. A resistor holds its A0 pin at 3.3 V
+    beside a destroyed LED the wrong way round to ground, which failed short
+    would give it another address. With A0 on the rail itself, that LED owes
+    the device nothing."""
+    got = run(tmp_path, LINK + """
+        const on = (...wires) => analyse({supply: C3, pads: BUS,
+          parts: [MCP9808, RESISTOR, dead],
+          wires: [...MCP_WIRES.filter((wire) => wire.terminal !== "A0"),
+                  ...ohms(1, "3V3_OUT", "j"), ...link(2, "GND", "j"), ...wires]}).parts[0];
+        console.log(JSON.stringify({
+          pulled: on({pad: "j", part: 0, terminal: "A0"}),
+          railed: on({pad: "3V3_OUT", part: 0, terminal: "A0"}),
+        }));
+    """)
+    assert got["pulled"]["device"] == got["railed"]["device"], got
+    assert got["pulled"]["device"]["address_pins"] == {"A0": "high", "A1": "low", "A2": "low"}
+    assert got["pulled"]["reason"] == got["railed"]["reason"] + ASSUMES
+
+
 def test_a_destroyed_part_beside_an_unknown_pad_shows_no_circuit(tmp_path):
     """A destroyed LED from a junction to ground, and the junction reaches A0
     only through a resistor (OH-522). Nothing here says what A0 does, so no
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 477655c1..a306f5fe 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -422,7 +422,7 @@ export function milliamps(amps) {
  * node the solve decided, and empty wherever `ok` is false.
  */
 export function analyse(bench) {
-  const { claims, advice, circuitsOf, ...shown } = answers(bench);
+  const { claims, advice, spoken, circuitsOf, ...shown } = answers(bench);
   const destroyed = (part) => part.destroyed;
   if (!claims || !shown.parts.some(destroyed)) return shown;
   // **A live part's row can rest on a destroyed one** (OH-504), which is
@@ -468,12 +468,37 @@ export function analyse(bench) {
   // a pin's sentence out of the note, so it is looked for there too.
   const says = (other, said) => other.claims?.includes(said)
     || other.parts.some((entry) => entry.warning?.includes(said));
-  shown.note = [...claims.map((said) => (
-    failed.untried() || failed.answers.some((other) => !says(other, said))
-      ? `${said} ${ASSUMES}.` : said)), ...advice].join(" ") || null;
+  // **So is what the board is posted** (OH-531): the intact bench's level and
+  // voltage, and the note names each input that another mix would post at
+  // another level or voltage, or at none. An input's sentence is held to that
+  // and to its own circuit, not to its words, whose last digit a rounding error
+  // can turn.
+  // Two with no voltage are not apart: `Infinity - Infinity` is NaN, past nothing.
+  const apart = (one, other) => Math.abs((one ?? Infinity) - (other ?? Infinity));
+  const named = (from) => [...(from?.values() ?? [])].flat();
+  const resting = Object.keys(shown.inputs).filter((name) => failed.untried(name)
+    || failed.answers.some((other) => other.inputs[name] !== shown.inputs[name]
+      || apart(other.volts[name], shown.volts[name]) > SAME_VOLTS
+      || (named(spoken).includes(name) && !named(other.spoken).includes(name))));
+  const told = resting.filter((name) => !named(spoken).includes(name))
+    .map((name) => (shown.inputs[name] === "open" ? `nothing drives ${name}`
+      : `${name} is ${shown.inputs[name]} at ${shown.volts[name].toFixed(2)} V`));
+  // No mix says this, so it is said with what it assumes.
+  if (told.length) claims.push(`The board is told ${told.join(" and ")}.`);
+  const rests = (said) => (spoken.has(said)
+    ? spoken.get(said).some((name) => resting.includes(name))
+    : failed.untried() || failed.answers.some((other) => !says(other, said)));
+  shown.note = [...claims.map((said) => (rests(said) ? `${said} ${ASSUMES}.` : said)),
+                ...advice].join(" ") || null;
   return shown;
 }
 
+//: How far apart two answers may put an input and still post the same voltage
+//: (OH-531): about one step of a 12-bit converter on 3.3 V. What `GMIN` and
+//: `OFF_OHMS` leak through a part that is off moves a node by less, unless
+//: hundreds of kilohms are all that hold it.
+const SAME_VOLTS = 1e-3;
+
 //: What a destroyed part may be now, as models that replace its own numbers
 //: (OH-504): as it was, a part that stamps nothing, and a wire. The wire is an
 //: ohm because `GMIN` is lost beside a conductance far larger than that.
@@ -496,8 +521,8 @@ const ASSUMES = "This assumes that a destroyed part in its circuit still " +
  * open. Circuits that share only a rail or ground move nothing in each other,
  * so all are tried at once and the solves grow with the largest alone.
  *
- * `untried(at)` is whether part `at` is in a circuit with more destroyed parts
- * than `MOST_FAILED`, of which nothing may be said as if they had all been
+ * `untried(at)` is whether part or pad `at` is in a circuit with more destroyed
+ * parts than `MOST_FAILED`, of which nothing may be said as if they had all been
  * tried, and `untried()` whether any circuit is.
  */
 function failures(bench, gone, circuitsOf) {
@@ -527,7 +552,8 @@ function failures(bench, gone, circuitsOf) {
  * `analyse`, but for what rests on a destroyed part. A part whose index is in
  * `spared` is not declared destroyed. A bench that solved also carries the
  * sentences of its note, as the `claims` that rest on the solve and the
- * `advice` that does not, and `circuitsOf` for `failures`.
+ * `advice` that does not, `spoken`, each claim about an input and the inputs it
+ * names, and `circuitsOf` for `failures`.
  */
 function answers(bench, spared = []) {
   const report = bench.parts.map((part) => (part.destroyed ? {
@@ -557,6 +583,7 @@ function answers(bench, spared = []) {
   // Filled only from a solve (`readInputs`), so every answer before one and
   // every failed one carries none.
   const volts = {};
+  const spoken = new Map();
   const answer = (note) => ({ ok: true, note, parts: report, inputs, volts });
 
   const wired = new Set();
@@ -795,9 +822,10 @@ function answers(bench, spared = []) {
       if (!fixed.has(at(index, name))) circuits.join(`part:${index}`, at(index, name));
     }
   }
-  //: Its own first.
-  const circuitsOf = (index) => [`part:${index}`,
-    ...terminalsOf(bench.parts[index]).map((name) => at(index, name))].map(circuits.find);
+  //: Of a part by its index, its own first, or of a pad by its name.
+  const circuitsOf = (one) => (typeof one === "string" ? [nodeOf(`pad:${one}`)]
+    : [`part:${one}`, ...terminalsOf(bench.parts[one]).map((name) => at(one, name))])
+    .map(circuits.find);
   //: The circuits a pad this board cannot answer for is in.
   const adrift = new Set(bench.pads.filter((pad) => pad.state === "unknown")
     .map((pad) => circuits.find(nodeOf(`pad:${pad.name}`))));
@@ -1003,7 +1031,7 @@ function answers(bench, spared = []) {
     const sentence = pinSentence(name, amps, bench.supply);
     if (sentence) claims.push(sentence);
   }
-  claims.push(...readInputs(supply, inputs, volts, nodeOf, solved, grouped,
+  claims.push(...readInputs(supply, inputs, volts, spoken, nodeOf, solved, grouped,
                             blindGroups));
   // Only where the board has a bus to state a device to: its supply states
   // the input levels, as its description reads input and holds a bus.
@@ -1022,13 +1050,13 @@ function answers(bench, spared = []) {
     advice.push(JUNCTION_NOTE);
   }
   return { ...answer([...claims, ...advice].join(" ") || null),
-           claims, advice, circuitsOf };
+           claims, advice, spoken, circuitsOf };
 }
 
 /**
  * Fill `inputs` and `volts` from the solve, and return what the bench note
- * must say about it (OH-161). Called by `analyse` only once the circuit has
- * solved.
+ * must say about it (OH-161), which `spoken` keeps with the pads each
+ * sentence names. Called by `analyse` only once the circuit has solved.
  *
  * A pad is "open" until something decides it: a group a value nobody
  * published can move keeps it open, and so does a node no source reaches --
@@ -1043,7 +1071,7 @@ function answers(bench, spared = []) {
  * past one (step 4): it is what an ADC converts, and a divider's midpoint is
  * exactly the voltage a digital input cannot read.
  */
-function readInputs(supply, inputs, volts, nodeOf, solved, grouped, blindGroups) {
+function readInputs(supply, inputs, volts, spoken, nodeOf, solved, grouped, blindGroups) {
   const between = [];
   const blind = [];
   for (const name of Object.keys(inputs)) {
@@ -1055,23 +1083,23 @@ function readInputs(supply, inputs, volts, nodeOf, solved, grouped, blindGroups)
     volts[name] = Math.round(solvedVolts * MICROVOLTS) / MICROVOLTS;
     if (solvedVolts >= supply.inputHighVolts) inputs[name] = "high";
     else if (solvedVolts <= supply.inputLowVolts) inputs[name] = "low";
-    else between.push(`${name} is at ${solvedVolts.toFixed(2)} V`);
+    else between.push(name);
   }
-  const notes = [];
   if (between.length) {
-    notes.push(`${between.join(" and ")}, between the ${supply.inputLowVolts} V ` +
+    const sits = between.map((name) => `${name} is at ${volts[name].toFixed(2)} V`);
+    spoken.set(`${sits.join(" and ")}, between the ${supply.inputLowVolts} V ` +
                `the ${supply.chip} is guaranteed to read as low and the ` +
                `${supply.inputHighVolts} V it is guaranteed to read as high, so ` +
                `the board's digital input is told nothing drives it -- and an ` +
                `analogRead of it, where the pin has an ADC channel, samples ` +
-               `that voltage.`);
+               `that voltage.`, between);
   }
   if (blind.length) {
-    notes.push(`${blind.join(" and ")} would read whatever a part with no ` +
+    spoken.set(`${blind.join(" and ")} would read whatever a part with no ` +
                `published model, or a pad this board cannot answer for, made ` +
-               `of it, so the board is told nothing drives it.`);
+               `of it, so the board is told nothing drives it.`, blind);
   }
-  return notes;
+  return spoken.keys();
 }
 
 /**
```

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-522 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
