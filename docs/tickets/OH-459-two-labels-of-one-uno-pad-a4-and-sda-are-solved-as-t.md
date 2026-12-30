---
id: OH-459
title: Two labels of one Uno pad, A4 and SDA, are solved as two nets, and the page's
  post is refused
status: blocked
priority: P2
owner: worker/oh-459
created: '2026-12-24'
---

Found in OH-444, by its architect review. On an Uno, A4 and SDA are two labels of one pad (PC4), and so are A5 and SCL (PC5), but webui/static/circuit.js makes a net per label. Measured on OH-444's change: `analyse` given 220 ohm from 5V to A4 and another 220 ohm from SDA to GND answers `ok: true` with `{"A4":"high","SDA":"low"}`. On the board that is one divider at 2.5 V. `BoardSession.drive` in webui/api.py then refuses the whole post, because one pad is driven two ways, so every other button on the bench stops reaching the sketch as well. It only shows once OH-444 has landed, since until then the Uno has no page bench. Needs: circuit.js joins labels that name one pad before it solves, from what the server sends about pads and not from a table of names, and a wire to either label is a wire to both. Done when a test in tests/webui/test_circuit.py gives that circuit and gets one level, or the same between-levels refusal, for both labels, and it fails on the code before. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims, so this waits for OH-161 and for OH-444. (It took seven files in the end; Where it stands, below, names them.)

**Note 2026-12-24:** Skipped by the OH-455 batch run; nothing was changed. webui/static/circuit.js and tests/webui/test_circuit.py are claimed by OH-161 (in-progress). It also waits for OH-444 (blocked, none of it on origin/master), without which the Uno has no page bench.

## Milestones

- [x] On OH-444's change, `analyse` given 220 ohm from 5V to A4 and 220 ohm from SDA to GND gives A4 and SDA one answer, in a test in tests/webui/test_circuit.py that fails on the code before
- [x] Which labels are one pad comes from the server: a test reads it off what webui/api.py sends for the Uno, and circuit.js holds no table of names
- [x] Through webui/api.py, the page's post for that circuit is accepted and another input on the same bench still reaches the sketch
- [x] Every suite and every other row of `python tools/checkall.py` passes with the change, or fails only where the base does
- [x] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies over OH-444's and its tests pass from it

## Where it stands, 2026-12-24

**The change is written, reviewed and tested, and none of it is on master.** It is the patch below, over OH-444's, and this ticket is `blocked`.

- OH-444, which gives the Uno its page bench, is `blocked` itself. This patch is a diff over that one and cannot go in first.
- OH-161 claims webui/api.py, webui/static/circuit.js, webui/static/board3d.js, tests/webui/test_circuit.py, tests/webui/test_pin_view.py and tests/webui/test_bench_drive.py. Nobody claims tests/webui/test_board3d.py.

### The plan, confirmed by an opus critic

- **The server says which labels are one pad.** `pad_view` in webui/api.py sends a `net` for each pad: the first label in the board's drive table that names the same GPIO, or the pad's own name where the table has none. webui/static/board3d.js passes it on, also for a pad carved from a model.
- **circuit.js joins them before it solves.** `analyse` makes one pad per net and binds every wire to it. It writes the level and the volts under every label, so the post names one pad with one level however it was wired. A pad that sends no `net` is its own net, as before.
- A sentence names the pad by all its labels, `A4/SDA`. Where two labels were given different states the pad's state is `unknown`.
- **A pad drawn twice under one name is one driver too.** Some boards draw a pin on two pads, XIAO-ESP32-C3-SMD's D2 to D5 among them, and an output there was solved as two drivers in parallel. The same join cures it, and has its test.

### What was run

- The ticket's circuit gives `A4` and `SDA` one between-levels refusal, and `BoardSession.drive` accepts the post with another input beside it. That test and the others for the change fail on the code before.
- With both patches on 5e34295c and the cores built: every suite passes, and every other row of `tools/checkall.py` passes but the three that need a PICSimLab source checkout, which say SKIPPED.
- On c3b59e2d with OH-444's patch, `omc ralph verify` on the same change matched a baseline that had no failures.
- An architect review approved it, and ran 60000 random benches through the version before its wording fix and the final one with no difference but the wording.
- OH-437's waiting patch applies on top of this one.
- Skipped here: tests that need `arm-none-eabi-gcc` or `riscv32-esp-elf-gcc`, three of them in tests/webui/test_bench_drive.py, and those that need the composed and imported board models. **Run them where those are before landing.** No page was opened in a browser: circuit.js and board3d.js were run under node.

### To land it

1. Land OH-444 first, by the steps in its ticket.
2. Check that OH-161 is done or no longer claims these files, then `tickets.py set OH-459 --touch` with all seven.
3. Take the patch out of this file and `git apply --3way` it. The same commit is on the local branch `oh-459-owner`, over OH-444's.
4. `python tools/build_core.py`, then the suites and `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_bench_drive.py b/tests/webui/test_bench_drive.py
index aabfd83d..764eb6d8 100644
--- a/tests/webui/test_bench_drive.py
+++ b/tests/webui/test_bench_drive.py
@@ -366,6 +366,34 @@ def test_what_an_uno_cannot_hold_does_not_stop_a_button_beside_it(tmp_path):
         assert [levels for _, levels, _, _ in session.inputs] == [{"2": "open"}, {"2": "low"}]
 
 
+def test_a_wire_to_each_label_of_one_uno_pad_does_not_stop_a_button_beside_it(tmp_path):
+    """**A4 and SDA are one pad, and the page posts them alike** (OH-459).
+    With 5V on the one through a resistor and GND on the other, the page
+    posted one of them high and one low, `drive` refused the post for naming
+    PC4 twice, and the button on 2 went with it. A resistor from 2 to GND
+    stands in for the button, as in the test above."""
+    from webui import api, targets
+
+    target = targets.find("avr")
+    if target is None or not target.selectable:
+        pytest.skip("avr is not built; run python tools/build_core.py")
+    board = "Arduino Uno"
+    got = run_page(tmp_path, STEPS, {"layout": layout(board), "steps": [
+        ["levels", {"A4": "input", "SDA": "input", "2": "input"}],
+        ["add"], ["connect", "5V", "lead A"], ["connect", "A4", "lead B"],
+        ["add"], ["connect", "SDA", "lead A"], ["connect", "GND", "lead B"],
+        ["add"], ["connect", "2", "lead A"], ["connect", "GND", "lead B"],
+    ]})
+    image = (STATIC.parents[1] / "tests" / "avr" / "blink" / "blink.bin").read_bytes()
+    with api.load_firmware(board, image, base=0) as session:
+        for post in got["posted"]:
+            session.drive(post["levels"], post["volts"], post["devices"])
+        held = [levels for _, levels, _, _ in session.inputs]
+    assert held[-1] == {"A4": "open", "SDA": "open", "2": "low"}, held
+    assert {"A4": "high", "SDA": "high", "2": "open"} in held, held
+    assert "A4/SDA is at 2.50 V" in got["notes"][-1], got["notes"]
+
+
 def test_a_refused_drive_is_reported_once_and_not_retried(tmp_path):
     """The server refuses a bench solved for a board it is not running. The
     page says so in the console, and the next poll does not post the same
diff --git a/tests/webui/test_board3d.py b/tests/webui/test_board3d.py
index 85cdc771..626cb7f3 100644
--- a/tests/webui/test_board3d.py
+++ b/tests/webui/test_board3d.py
@@ -2793,6 +2793,7 @@ for (const { layout, file } of JSON.parse(readFileSync(CASES, "utf-8"))) {
     mesh.getWorldPosition(at);
     model.worldToLocal(at);
     const pad = { index, label: entry.label, x: at.x, z: at.z, y: at.y, tris: [],
+                  net: view.nets.get(mesh.userData.pin),
                   underside: Boolean(mesh.userData.underside) };
     if (mesh.userData.carved) {
       // A carved pin's triangles are relative to its own place (OH-128).
@@ -3243,6 +3244,26 @@ def test_an_underside_pad_takes_the_metal_under_the_board_and_never_over_it(
     assert sides == {"T": (False, [2.0], False, True), "U": (True, [-0.5], True, False)}, sides
 
 
+def test_a_pad_carved_from_the_model_keeps_the_net_the_server_sent(tmp_path):
+    """**OH-459: which labels are one pad outlives `carvePins`**, which puts a
+    new mesh in place of each pad a model has metal for. Two labels of one pad,
+    each over its own metal: both are carved, and `applyCircuit`'s lookup, by
+    the pin name the mesh carries, still finds the one net. Synthetic; needs
+    node.
+    """
+    model = tmp_path / "two.glb"
+    metal_triangles_glb(model, {"long": 10.0, "short": 10.0, "thickness": 1.6},
+                        [(-2.5, 2.0, 0.0), (2.5, 2.0, 0.0)])
+    layout = {"board": "two labels", "width": 80, "height": 80,
+              "px_per_mm": 8.0, "supply": None, "led_parts": None,
+              "pads": [{"label": label, "pin": label, "net": "A4", "chip_pin": None,
+                        "x": x, "y": 40.0, "group": "header-top", "state": "unknown"}
+                       for label, x in (("A4", 20.0), ("SDA", 60.0))]}
+    (case,) = placed_by_the_page(tmp_path, [{"layout": layout, "file": str(model)}])
+    kept = {pad["label"]: (len(pad["tris"]), pad["net"]) for pad in case["pads"]}
+    assert kept == {"A4": (1, "A4"), "SDA": (1, "A4")}, kept
+
+
 def test_every_pad_carves_only_metal_on_its_own_side_of_the_board(
         composed_boards_as_placed):
     """**OH-216, over every board a composed model is drawn for.** A pad the
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index ce36ddba..0aaeb042 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -1830,6 +1830,125 @@ def test_an_input_between_the_two_guaranteed_levels_is_open_and_said_so(tmp_path
         assert words in got["note"], (words, got["note"])
 
 
+#: An Uno's A4 and SDA as `webui/api.py` sends them: one pad, PC4, with two
+#: labels.
+TWO_LABELS = """
+        const both = (state) => [{name: "A4", net: "A4", state},
+                                 {name: "SDA", net: "A4", state}, ...PADS];
+"""
+
+
+def test_two_labels_of_one_pad_are_one_node(tmp_path):
+    """**A wire to either label is a wire to both** (OH-459). 220 ohm from 5V
+    to A4 and 220 ohm from SDA to GND is a divider on PC4, at 2.5 V, between
+    the ATmega328P's two levels. A node per label answered A4 high and SDA
+    low, which `drive` refuses, and the rest of the bench with it. Which label
+    takes which wire, and which is listed first, change nothing."""
+    got = run(tmp_path, TWO_LABELS + """
+        const answers = [];
+        for (const pads of [both("input"), both("input").reverse()]) {
+          for (const [up, down] of [["A4", "SDA"], ["SDA", "A4"], ["SDA", "SDA"]]) {
+            const {inputs, volts, note} = analyse({
+              supply: UNO, pads, parts: [RESISTOR, RESISTOR], wires: [
+                {pad: "5V", part: 0, terminal: "lead A"},
+                {pad: up, part: 0, terminal: "lead B"},
+                {pad: down, part: 1, terminal: "lead A"},
+                {pad: "GND", part: 1, terminal: "lead B"},
+            ]});
+            answers.push({inputs, volts, note});
+          }
+        }
+        console.log(JSON.stringify(answers));
+    """)
+    for answer in got:
+        assert answer["inputs"] == {"A4": "open", "SDA": "open", "11": "open"}, answer
+        assert answer["volts"] == {"A4": 2.5, "SDA": 2.5}, answer
+        assert answer["note"].startswith("A4/SDA is at 2.50 V, between"), answer
+        assert answer["note"].count("2.50 V") == 1, answer
+
+
+def test_a_level_on_one_label_is_the_level_of_both(tmp_path):
+    """And with nothing solved, each label of an input is still listed: the
+    page posts every one. Two labels that disagree on the state are a pad whose
+    state nobody knows, and no input."""
+    got = run(tmp_path, TWO_LABELS + """
+        const answer = (wires) => analyse({supply: UNO, pads: both("input"),
+                                           parts: [RESISTOR], wires}).inputs;
+        console.log(JSON.stringify({
+          bare: answer([]),
+          low: answer([{pad: "SDA", part: 0, terminal: "lead A"},
+                       {pad: "GND", part: 0, terminal: "lead B"}]),
+          shorted: answer([{pad: "5V", part: 0, terminal: "lead A"},
+                           {pad: "GND", part: 0, terminal: "lead A"}]),
+          split: analyse({supply: UNO, parts: [], wires: [], pads: [
+            ...both("input").slice(0, 1), ...both("high").slice(1)]}).inputs,
+        }));
+    """)
+    every = {"A4": "open", "SDA": "open", "11": "open"}
+    assert got == {"bare": every, "shorted": every, "split": {"11": "open"},
+                   "low": {**every, "A4": "low", "SDA": "low"}}
+
+
+def test_a_driven_pad_drawn_twice_is_one_driver(tmp_path):
+    """**One pad has one output resistance** (OH-459), whether its two entries
+    carry two names or one, as a XIAO's `D3` does on its two faces. Two
+    entries were two drivers side by side: 5 / (231 + 20) and not
+    5 / (231 + 40). An LED on each label is one pin's current, and the pin is
+    named once, by both."""
+    got = run(tmp_path, TWO_LABELS + """
+        const amps = (pads, pad) => analyse({
+          supply: UNO, pads, parts: [RESISTOR], wires: [
+            {pad, part: 0, terminal: "lead A"},
+            {pad: "GND", part: 0, terminal: "lead B"},
+        ]}).parts[0].amps;
+        const thirteen = PADS.find((pad) => pad.name === "13");
+        const leds = analyse({supply: UNO, pads: both("high"), parts: [LED, LED], wires: [
+          {pad: "A4", part: 0, terminal: "anode"},
+          {pad: "GND", part: 0, terminal: "cathode"},
+          {pad: "SDA", part: 1, terminal: "anode"},
+          {pad: "GND", part: 1, terminal: "cathode"},
+        ]});
+        const same = analyse({supply: UNO, pads: PADS, parts: [LED, LED], wires: [
+          {pad: "13", part: 0, terminal: "anode"},
+          {pad: "GND", part: 0, terminal: "cathode"},
+          {pad: "13", part: 1, terminal: "anode"},
+          {pad: "GND", part: 1, terminal: "cathode"},
+        ]});
+        console.log(JSON.stringify({
+          two: amps(both("high"), "SDA"), one: amps(PADS, "13"),
+          twice: amps([thirteen, ...PADS], "13"),
+          leds: leds.parts, same: same.parts, note: leds.note}));
+    """)
+    assert got["one"] == pytest.approx(5 / 271)
+    assert got["two"] == pytest.approx(got["one"])
+    assert got["twice"] == pytest.approx(got["one"])
+    for mine, theirs in zip(got["leds"], got["same"], strict=True):
+        assert "Pin A4/SDA carries" in mine["warning"], mine
+        assert mine == {**theirs, "warning": theirs["warning"].replace(
+            "Pin 13 ", "Pin A4/SDA ")}, (mine, theirs)
+    assert not got["note"], got["note"]
+
+
+def test_a_bus_part_on_a_pad_of_two_labels_is_stated_once_and_named_by_both(tmp_path):
+    """A bus part's lines reach a pad and not a label (OH-459): each wired to
+    both labels of its pad reaches one pad still, and the sentence says what
+    is printed there."""
+    got = run(tmp_path, """
+        const pads = [["A4", "A4"], ["SDA", "A4"], ["A5", "A5"], ["SCL", "A5"]].map(
+          ([name, net]) => ({name, net, state: "input"}));
+        const {device, reason} = analyse({
+          supply: C3, pads: [...pads, ...BUS], parts: [MCP9808],
+          wires: [...MCP_WIRES.filter((wire) => !["SDA", "SCL"].includes(wire.terminal)),
+                  ...["A4", "SDA"].map((pad) => ({pad, part: 0, terminal: "SDA"})),
+                  ...["A5", "SCL"].map((pad) => ({pad, part: 0, terminal: "SCL"}))],
+        }).parts[0];
+        console.log(JSON.stringify({device, reason}));
+    """)
+    assert got == {"device": {**MCP_STATED, "sda": "A4", "scl": "A5"},
+                   "reason": "MCP9808 on the board's bus: SDA on A4/SDA, "
+                             "SCL on A5/SCL, 3.3 V supply"}, got
+
+
 def test_a_voltage_at_a_guaranteed_level_reads_as_that_level(tmp_path):
     """VIH is a MINIMUM and VIL a MAXIMUM, so a pin standing exactly on one
     reads that way. A pad wired to the same terminal as a rail's pad IS the
diff --git a/tests/webui/test_pin_view.py b/tests/webui/test_pin_view.py
index 8bbe0a9f..4e3e6860 100644
--- a/tests/webui/test_pin_view.py
+++ b/tests/webui/test_pin_view.py
@@ -175,6 +175,33 @@ def test_the_unos_two_i2c_labels_are_the_two_analog_pads_they_duplicate():
     assert atmega328p.PIN_NAMES["SCL"] == "PC5"
 
 
+def test_the_view_says_which_labels_are_one_pad():
+    """The page solves a circuit from this alone (OH-459), so it is the server
+    that says `SDA` is `A4`: on every board, two pads share a `net` exactly
+    where `drive_table`, which `drive` refuses a bench by, gives their names
+    one GPIO. A pad nothing reads is its own name's, so three `GND` are one.
+    """
+    shared = {}
+    for board in catalogue.board_names():
+        description = api.description_for(board)
+        view = api.pad_view(board, description, None)
+        layout = pinmap.load(board)
+        nets = {pad["pin"]: pad["net"] for pad in view["pads"]}
+        read = {pad["pin"] for pad in view["pads"] if pad["modelled"]}
+        gpios = api.drive_table(board, description, layout) if read else {}
+        for name, net in nets.items():
+            assert (gpios[net] == gpios[name]) if name in gpios else net == name, (board, name)
+        groups = {}
+        for name in gpios.keys() & nets.keys():
+            groups.setdefault(gpios[name], set()).add(name)
+        for names in groups.values():
+            assert len({nets[name] for name in names}) == 1, (board, names)
+        joined = {name: net for name, net in nets.items() if name != net}
+        if joined:
+            shared[board] = joined
+    assert shared[UNO] == {"SDA": "A4", "SCL": "A5"}, shared
+
+
 # --- the join, with a real image --------------------------------------------
 
 
diff --git a/webui/api.py b/webui/api.py
index 16d94774..b4eb6da4 100644
--- a/webui/api.py
+++ b/webui/api.py
@@ -1156,6 +1156,12 @@ def pad_view(board: str, description: types.ModuleType | None,
     # `chip_pin`, because a board with no module captions its pads from its
     # own file and still has nothing that reads them.
     readable = level_keys(board, description, layout)
+    # **Which names are one pad** (OH-459): an Uno prints PC4 as `A4` and again
+    # as `SDA`, and a circuit solved a node per name answers them apart. Read
+    # off `drive_table` because `drive` refuses two names of one GPIO by it.
+    gpios = drive_table(board, description, layout) if readable else {}
+    first = {gpio: name for name, gpio in reversed(gpios.items())}
+    nets = {name: first[gpio] for name, gpio in gpios.items()}
 
     pads: list[dict[str, object]] = []
     placed: set[str] = set()
@@ -1165,12 +1171,15 @@ def pad_view(board: str, description: types.ModuleType | None,
             # they differ on a pad written `D9/BOOT`: `header_key` says how
             # they meet. The page wires and polls by `pin`, so two pads that
             # are one GPIO -- the C3 SMD's `D3` and its underside `D3/MTDI`
-            # -- share a name and a state, as they share a wire.
+            # -- share a name and a state, as they share a wire. Two NAMES of
+            # one GPIO share a `net`, the first of them; any other pad's net is
+            # its own name.
             name = header_key(pad.label, names)
             placed.add(name)
             pads.append({
                 "label": pad.label,
                 "pin": name,
+                "net": nets.get(name, name),
                 "chip_pin": chip_pin_of(name, names, pad),
                 "modelled": name in readable,
                 "x": pad.x,
@@ -1184,7 +1193,8 @@ def pad_view(board: str, description: types.ModuleType | None,
     for name in live:
         if name not in placed:
             pads.append({
-                "label": name, "pin": name, "chip_pin": names.get(name),
+                "label": name, "pin": name, "net": nets.get(name, name),
+                "chip_pin": names.get(name),
                 "modelled": True,
                 "x": None, "y": None,
                 "group": "on-board", "state": live[name],
diff --git a/webui/static/board3d.js b/webui/static/board3d.js
index 3320b6a7..24b39fe5 100644
--- a/webui/static/board3d.js
+++ b/webui/static/board3d.js
@@ -693,6 +693,10 @@ const view = {
   //: says so at `groundOf`, and `webui/api.py` sends one level per name. So
   //: they light together and any of them can be wired.
   pads: new Map(),
+  //: Pad name -> its `net` as `webui/api.py` sends it (OH-459): names that
+  //: share one are labels of one pad. By name and not on the mesh, which
+  //: `carvePins` replaces.
+  nets: new Map(),
   bench: null,       // parts and wires; outlives a board change
   parts: [],         // every part on the bench, in the order they arrived
   wires: [],         // every wire, connected or being dragged
@@ -1338,6 +1342,7 @@ export function showBoard(layout, model = null) {
   // An underside pad lies on the board's underside, mirrored across it.
   const top = BOARD_THICKNESS / 2 + PAD_LIFT + PAD_HEIGHT / 2;
   view.underside = [];
+  view.nets = new Map(layout.pads.map((pad) => [pad.pin, pad.net]));
   // Until a model arrives nothing has set one (OH-216).
   view.placement = null;
   for (const pad of layout.pads) {
@@ -3227,7 +3232,8 @@ function applyCircuit() {
   const report = analyse({
     supply: view.supply,
     pads: padMeshes().map((post) => ({
-      name: post.userData.pin, state: post.userData.state,
+      name: post.userData.pin, net: view.nets.get(post.userData.pin),
+      state: post.userData.state,
     })),
     parts: view.parts.map((part) => ({
       label: part.userData.label,
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 40308ded..f259cf2d 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -412,7 +412,9 @@ export function milliamps(amps) {
  *           (OH-161); and `adc` and `i2c`, false where the board converts no
  *           voltage or puts no device on a bus, and taken as true where
  *           absent (OH-444)
- *   pads    `[{name, state}]` — the four states `webui/api.py` defines
+ *   pads    `[{name, net, state}]` — the four states `webui/api.py` defines;
+ *           names with one `net` are labels of one pad, and a pad with none
+ *           is its own (OH-459)
  *   parts   `[{label, model}]` — index is the identity, `model` may be null
  *   wires   `[{pad, part, terminal}]` — `part` is an index into `parts`
  *
@@ -429,6 +431,7 @@ export function milliamps(amps) {
  * `adc` is.
  */
 export function analyse(bench) {
+  bench = onePadPerNet(bench);
   const report = bench.parts.map((part) => (part.destroyed ? {
     // **Latched, and it has to be.** A blink drives a pin high and then low; a
     // verdict that cleared on the next poll would show a destroyed LED as
@@ -453,7 +456,8 @@ export function analyse(bench) {
   const hasBus = reads && supply.i2c !== false;
   const inputs = {};
   for (const pad of bench.pads) {
-    if (reads && pad.state === "input") inputs[pad.name] = "open";
+    if (!reads || pad.state !== "input") continue;
+    for (const label of pad.labels) inputs[label] = "open";
   }
   // Filled only from a solve (`readInputs`), so every answer before one and
   // every failed one carries none.
@@ -676,9 +680,10 @@ export function analyse(bench) {
     if (pad.state !== "high" && pad.state !== "low") continue;
     const volts = solved.volts[nodeOf(`pad:${pad.name}`)];
     const ohms = driveOhms(bench.supply, pad.name, pad.state);
-    pinAmps.set(pad.name, pad.state === "high"
-      ? Math.abs(bench.supply.volts - volts) / ohms
-      : Math.abs(volts) / ohms);
+    pinAmps.set(pad.name, {
+      name: printed(pad),
+      amps: Math.abs((pad.state === "high" ? bench.supply.volts : 0) - volts) / ohms,
+    });
   }
 
   //: How many wired parts have one leg in mid-air. See `JUNCTION_NOTE`.
@@ -806,7 +811,7 @@ export function analyse(bench) {
     for (const wire of bench.wires) {
       if (wire.part !== index || !pinAmps.has(wire.pad)) continue;
       const carrying = pinAmps.get(wire.pad);
-      if (!pin || carrying > pin.amps) pin = { name: wire.pad, amps: carrying };
+      if (!pin || carrying.amps > pin.amps) pin = carrying;
     }
     entry.warning = rough ? typicallyPast(amps, model, supply)
                           : warn(amps, bench.supply, model, pin);
@@ -865,15 +870,15 @@ export function analyse(bench) {
   // the parts do, so the check belongs to the pin. A pin a surviving warning
   // already names is skipped -- one sentence per fact, not one per place that
   // noticed it.
-  for (const [name, amps] of pinAmps) {
+  for (const { name, amps } of pinAmps.values()) {
     // A pin's own current is through its own drive, so on a typical supply
     // it is typical, and the file header says what that rules out (OH-161).
     if (named.has(name) || supply.typical === true) continue;
     const sentence = pinSentence(name, amps, bench.supply);
     if (sentence) notes.push(sentence);
   }
-  notes.push(...readInputs(supply, inputs, volts, nodeOf, solved, grouped,
-                           blindGroups));
+  notes.push(...readInputs(supply, bench.pads, inputs, volts, nodeOf, solved,
+                           grouped, blindGroups));
   // Only where the board has a bus to state a device to.
   if (hasBus) {
     notes.push(...readDevices(bench, report, wiring, nodeOf, solved, grouped,
@@ -891,6 +896,36 @@ export function analyse(bench) {
   return answer(notes.length ? notes.join(" ") : null);
 }
 
+/**
+ * The bench with one entry per pad, `{name, labels, state}`, and every wire on
+ * the pad its label names (OH-459).
+ *
+ * An Uno prints PC4 as `A4` and again as `SDA`, and a XIAO's `D3` is drawn on
+ * both its faces. An entry each made the first two nodes of one, solved apart,
+ * and the second two drivers of one, at half the pad's resistance. `name` is
+ * the net's, and `labels` the names it is drawn under, that one first. Entries
+ * that disagree on the state leave the pad `unknown`.
+ */
+function onePadPerNet(bench) {
+  const pads = new Map();
+  const netOf = new Map();
+  for (const { name, net = name, state } of bench.pads) {
+    netOf.set(name, net);
+    if (!pads.has(net)) pads.set(net, { name: net, labels: [net], state });
+    const pad = pads.get(net);
+    if (!pad.labels.includes(name)) pad.labels.push(name);
+    if (pad.state !== state) pad.state = "unknown";
+  }
+  return { ...bench, pads: [...pads.values()],
+           wires: bench.wires.map((wire) => ({
+             ...wire, pad: netOf.get(wire.pad) ?? wire.pad })) };
+}
+
+/** What a sentence calls a pad: every label it is drawn under, `A4/SDA`. */
+function printed(pad) {
+  return pad.labels.join("/");
+}
+
 /**
  * Fill `inputs` and `volts` from the solve, and return what the bench note
  * must say about it (OH-161). Called by `analyse` only once the circuit has
@@ -909,21 +944,30 @@ export function analyse(bench) {
  * past one (step 4): it is what an ADC converts, and a divider's midpoint is
  * exactly the voltage a digital input cannot read. Not on a board whose
  * supply says `adc` is false, where nothing converts one (OH-444).
+ *
+ * Every label of a pad is answered, alike, and the note names the pad once,
+ * by all of them (OH-459).
  */
-function readInputs(supply, inputs, volts, nodeOf, solved, grouped, blindGroups) {
+function readInputs(supply, pads, inputs, volts, nodeOf, solved, grouped, blindGroups) {
   const converts = supply.adc !== false;
   const between = [];
   const blind = [];
-  for (const name of Object.keys(inputs)) {
+  for (const pad of pads) {
+    const { name, labels } = pad;
+    if (!(labels[0] in inputs)) continue;
+    const said = printed(pad);
     const at = nodeOf(`pad:${name}`);
     const group = grouped.group(at);
-    if (group !== null && blindGroups.has(group)) { blind.push(name); continue; }
+    if (group !== null && blindGroups.has(group)) { blind.push(said); continue; }
     if (!grouped.decided(at)) continue;
     const solvedVolts = solved.volts[at];
-    if (converts) volts[name] = Math.round(solvedVolts * MICROVOLTS) / MICROVOLTS;
-    if (solvedVolts >= supply.inputHighVolts) inputs[name] = "high";
-    else if (solvedVolts <= supply.inputLowVolts) inputs[name] = "low";
-    else between.push(`${name} is at ${solvedVolts.toFixed(2)} V`);
+    const level = solvedVolts >= supply.inputHighVolts ? "high"
+      : solvedVolts <= supply.inputLowVolts ? "low" : "open";
+    for (const label of labels) {
+      inputs[label] = level;
+      if (converts) volts[label] = Math.round(solvedVolts * MICROVOLTS) / MICROVOLTS;
+    }
+    if (level === "open") between.push(`${said} is at ${solvedVolts.toFixed(2)} V`);
   }
   const notes = [];
   if (between.length) {
@@ -982,11 +1026,11 @@ function readDevices(bench, report, wiring, nodeOf, solved, grouped, blindGroups
     const volts = (name) => solved.volts[nodeOf(terminalKey(index, name))];
     const padsOn = (name) => {
       const root = wiring.find(terminalKey(index, name));
-      return [...new Set(bench.pads.map((pad) => pad.name))].filter((pad) =>
-        RAILS[pad] === undefined && wiring.find(`pad:${pad}`) === root);
+      return bench.pads.filter((pad) =>
+        RAILS[pad.name] === undefined && wiring.find(`pad:${pad.name}`) === root);
     };
     // Either `{why}`, the sentence that leaves the part with no device, or
-    // `{device}`.
+    // `{device}` and `on`, the pads its lines reach.
     const state = () => {
       const { device: named, inputHighRatio: top, inputLowRatio: bottom } = model;
       if (!(typeof named === "string" && named !== ""
@@ -1001,13 +1045,13 @@ function readDevices(bench, report, wiring, nodeOf, solved, grouped, blindGroups
         const on = padsOn(line);
         if (on.length === 0) return { why: `its ${line} reaches no board pad` };
         if (on.length > 1) {
-          return { why: `its ${line} reaches ${on.join(" and ")}, and a bus ` +
-                        `line is one pad` };
+          return { why: `its ${line} reaches ${on.map(printed).join(" and ")}, ` +
+                        `and a bus line is one pad` };
         }
         lines[line] = on[0];
       }
       if (lines.SDA === lines.SCL) {
-        return { why: `its SCL is on ${lines.SCL}, as its SDA is` };
+        return { why: `its SCL is on ${printed(lines.SCL)}, as its SDA is` };
       }
       for (const word of ["blind", "open"]) {
         const names = ["VDD", "GND"].filter((name) => holding(name) === word);
@@ -1038,14 +1082,15 @@ function readDevices(bench, report, wiring, nodeOf, solved, grouped, blindGroups
                         `${high.toFixed(2)} V), so it has no address` };
         }
       }
-      return { device: { part: model.device, sda: lines.SDA, scl: lines.SCL, vdd,
-                         address_pins: address } };
+      return { device: { part: model.device, sda: lines.SDA.name, scl: lines.SCL.name,
+                         vdd, address_pins: address },
+               on: `SDA on ${printed(lines.SDA)}, SCL on ${printed(lines.SCL)}` };
     };
-    const { why, device } = state();
+    const { why, device, on } = state();
     if (device) {
       entry.device = device;
-      entry.reason = `${device.part} on the board's bus: SDA on ${device.sda}, ` +
-                     `SCL on ${device.scl}, ${device.vdd} V supply`;
+      entry.reason = `${device.part} on the board's bus: ${on}, ` +
+                     `${device.vdd} V supply`;
     } else {
       entry.reason = why;
       notes.push(`${part.label}: ${why}; the board is told of no device.`);
```

**Note 2026-12-31:** Still waiting, per MOI's blocked sweep: it waits on OH-444 to be done, OH-161 to stop claiming webui/static/circuit.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-24. The sweep rechecks it on 2027-01-07; if that is not what blocks it, add a note saying what does.
