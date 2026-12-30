---
id: OH-460
title: The page's bench has no push button, so a person wires an input by hand
status: blocked
priority: P2
owner: worker/oh-460
created: '2026-12-24'
---

Found in OH-444. Once that has landed, a level wired to pin 2 of the Uno on the page's bench reaches digitalRead(2), but the bench has no button: a person has to wire the pin to 5V or GND by hand. The comment above the bench parts in tools/import_3d_model.py says why the tactile switch was left out: driving a pin needed the PIN registers, which were then unmodelled. The Uno's are modelled now, so that comment is out of date too. Needs: a push-button part, from the tactile switch in KiCad's library, that a click on the page holds down and lets go; in circuit.js it is an open circuit when up, so the bench states nothing for the pin and the core's own pull-up decides, and a join of its two terminals when down; and the comment put right. Done when a test in tests/webui/test_circuit.py shows a button from pin 2 to GND leaving the pin unstated when up and low when down, and a compiled sketch with INPUT_PULLUP on pin 2 reads high and then low through webui/api.py. Files it needs: tools/import_3d_model.py, webui/static/parts.js, webui/static/circuit.js, webui/static/board3d.js and tests/webui/test_circuit.py; OH-161 claims all but the first, so this waits for OH-161 and for OH-444.

**Note 2026-12-24:** Skipped by the OH-455 batch run; nothing was changed. webui/static/circuit.js, parts.js, board3d.js and tests/webui/test_circuit.py are claimed by OH-161 (in-progress), and it waits for OH-444 (blocked, none of it on origin/master). Only tools/import_3d_model.py is free, and a switch model with no bench behaviour behind it is not a slice either of its Done-when tests could check.

## Milestones

- [x] tools/import_3d_model.py names a tactile switch from KiCad's library in its bench parts, its mesh imports, and the comment above the parts no longer says the Uno's PIN registers are unmodelled
- [x] A test in tests/webui/test_circuit.py shows a button from pin 2 to GND leaving the pin unstated when up and low when down, and fails without the change
- [x] A sketch compiled with INPUT_PULLUP on pin 2 reads high with the button up and low with it down, through webui/api.py, from the levels circuit.js solved
- [x] On the page in a browser, pressing the button's model holds it down and letting go releases it, a drag from its terminal still starts a wire, and a press elsewhere still turns the board (amended: it ended "a drag still moves the part", and the page has no dragging of parts, before this change or after)
- [x] Every suite and every row of tools/checkall.py passes with the change, or fails only where its base does (amended: it said origin/master, and the base is OH-444's patch, which is not on master; three rows need a PICSimLab source checkout and say SKIPPED here, so they were not run)

## Where it stands, 2026-12-24

**The change is written, reviewed and tested, and none of it is on master.** It is the patch below, over OH-444's, and this ticket is `blocked`.

- OH-444, which gives the Uno its page bench, is `blocked` itself. This patch is a diff over that one and cannot go in first.
- OH-161 claims webui/static/circuit.js, webui/static/board3d.js, webui/static/parts.js, tests/webui/test_circuit.py and tests/webui/test_bench_drive.py. Nobody claims tools/import_3d_model.py, tests/rules/test_import_3d_model.py or tests/webui/test_board3d.py.

### What it does

- **The part** is KiCad's `SW_PUSH_1P1T_6x3.5mm_H4.3_APEM_MJTP1243`, a two-legged tactile switch. The square four-legged one is left out: its four legs are two terminals, and `lead_tips` names one terminal per leg.
- **In circuit.js** a button held down joins its two terminals, and one that is up does nothing. Up, the pad it reaches stays unstated, so the pin's own pull-up decides. Contact resistance and bounce are not modelled.
- **On the page** a press on the body holds it and letting go releases it, as does losing the pointer. It stays down for at least 400 ms, because a sketch runs in turns and a tap inside one turn would never be seen.
- A press asks for a pad, then a terminal, then a button, and a pad or terminal behind a button's body is out of reach. The first version let such a pad hide the lead in front of it; the review found that.

### What was run

- **The button's tests:** 8 of its 9 in tests/webui/test_circuit.py fail with OH-444's circuit.js. Each of 21 mutations of the new code fails a button test.
- **On master at 93bb602f with OH-444's patch and this one, cores rebuilt:** every suite passes but for one test, and every row of `tools/checkall.py` that runs here passes. The test is `test_what_an_uno_cannot_hold_does_not_stop_a_button_beside_it` in tests/webui/test_bench_drive.py. It is OH-444's own and fails on OH-444's patch alone.
- **In Chromium, on that same tree:** a sketch on the Uno printed DOWN while the button was held and UP on release, and saw 5 of 5 taps. Drags from both leads started wires, and a press elsewhere turned the board.
- An architect review rejected the first version for the pad above and approved the fixed one. Only comments were reflowed after that.
- Not run: tests that need `riscv32-esp-elf-gcc` or an ESP-IDF checkout, a touch screen, and any browser but Chromium.

### To land it

1. Land OH-444 first, by the steps in its ticket. **Its test above needs a new expectation:** OH-440 gave the Uno `hold_volts`, so the second post carries `volts: {"2": 0}` where the test expects none.
2. Check that OH-161 is done or no longer claims the five files, then `tickets.py set OH-460 --touch` with all eight.
3. Take the patch out of this file and `git apply --3way` it. The same commit is on the local branch `oh-460-owner`, over OH-444's.
4. If OH-459 landed first, two conflicts in text are to be expected, and both sides are kept: circuit.js's comment on `pads` and `parts`, and tests/webui/test_bench_drive.py where both add tests at one place. The two patches were run together that way, and only OH-444's test failed.
5. `python tools/import_3d_model.py --parts` for the switch's mesh, which is not tracked, and `python tools/build_core.py`. Then the suites and `python tools/checkall.py`.

**Note 2026-12-24:** Waits for OH-444 to land and for OH-161 to give back its files. The branch is `oh-460-owner` at cf7ed2f6. Files: tools/import_3d_model.py, webui/static/circuit.js, webui/static/board3d.js, webui/static/parts.js, tests/webui/test_circuit.py, tests/webui/test_bench_drive.py, tests/webui/test_board3d.py and tests/rules/test_import_3d_model.py.

## The patch

```diff
diff --git a/tests/rules/test_import_3d_model.py b/tests/rules/test_import_3d_model.py
index 11f8ea5d..45bfec64 100644
--- a/tests/rules/test_import_3d_model.py
+++ b/tests/rules/test_import_3d_model.py
@@ -999,6 +999,30 @@ def test_the_resistor_is_drawn_as_a_lacquered_body_on_metal_leads():
                               FINISHES["#d2d1c7"].roughness)
     assert got["#e1b57d"] != got["#d2d1c7"]
 
+
+def test_the_push_button_the_importer_writes_has_two_terminals_and_no_number():
+    """**The switch, on the file the page fetches** (OH-460): KiCad's
+    two-legged tactile switch, its two leads by name, and an electrical model
+    that is its kind and nothing else, since `circuit.js` reads no number of
+    it. The leads are 6.5 mm apart, which is the pitch KiCad's own footprint
+    for this part puts its two pads at and nothing in the table states."""
+    from tools.import_3d_model import PARTS, read_extras
+
+    part = next(p for p in PARTS if p.library == "Button_Switch_THT")
+    glb = REPO / "webui" / "static" / "models" / "parts" / f"{part.slug}.glb"
+    if not glb.is_file():
+        pytest.skip("no imported push button; run tools/import_3d_model.py --parts")
+    extras = read_extras(glb)
+    assert extras["label"] == part.label
+    assert extras["lens"] is None
+    assert extras["electrical"]["kind"] == "button"
+    assert set(extras["electrical"]) == {"kind", "note", "cited"}, extras["electrical"]
+    assert extras["electrical"]["cited"] == {}
+    assert [lead["name"] for lead in extras["terminals"]] == ["lead A", "lead B"]
+    left, right = (lead["at"][0] for lead in extras["terminals"])
+    assert right - left == pytest.approx(6.5, abs=0.05)
+
+
 def test_a_part_that_names_a_lens_it_has_lost_still_refuses_to_convert():
     """**The guard OH-80 made conditional, and it has to still fire.**
 
diff --git a/tests/webui/test_bench_drive.py b/tests/webui/test_bench_drive.py
index aabfd83d..3df1f8d0 100644
--- a/tests/webui/test_bench_drive.py
+++ b/tests/webui/test_bench_drive.py
@@ -69,7 +69,8 @@ export async function load(url, context, next) {
     ? result.source : new TextDecoder().decode(result.source);
   return { ...result, format: "module", shortCircuit: true,
            source: text + "\nexport const __probe = { view, settled: () => " +
-                   "(typeof posting === 'undefined' ? Promise.resolve() : posting) };\n" };
+                   "(typeof posting === 'undefined' ? Promise.resolve() : posting), " +
+                   "pointer: { down: onPointerDown, move: onPointerMove, up: onPointerUp, lost: releaseButton } };\n" };
 }
 """
 
@@ -134,6 +135,17 @@ def resistor_glb(path: pathlib.Path) -> None:
                        "cited": {"ohms": "RESISTOR_ELECTRICAL's"}}})
 
 
+def button_glb(path: pathlib.Path) -> None:
+    """The same narrow part as a push button: `BUTTON_ELECTRICAL`'s model as
+    the importer writes it, a kind and no number (OH-460). Its body is the one
+    triangle, 1 mm on a side, clear of both leads' targets."""
+    write_glb(path, {
+        "chip": "probe_button", "label": "Push button", "lens": None,
+        "terminals": [{"name": "lead A", "at": [-3.25, -3.5, 0]},
+                      {"name": "lead B", "at": [3.25, -3.5, 0]}],
+        "electrical": {"kind": "button", "note": "", "cited": {}}})
+
+
 #: An MCP9808's pins in DS25095A Table 3-1's order (p.11).
 MCP9808_PINS = ("SDA", "SCL", "Alert", "GND", "A2", "A1", "A0", "VDD")
 
@@ -205,6 +217,8 @@ def run_page(directory: pathlib.Path, probe: str, case: dict) -> dict:
     mcp9808 = directory / "mcp9808.glb"
     resistor_glb(resistor)
     mcp9808_glb(mcp9808)
+    button = directory / "button.glb"
+    button_glb(button)
     # A file whose two terminals are at one point, which is no part.
     twin = directory / "twin.glb"
     write_glb(twin, {"chip": "probe_twin", "label": "twin", "lens": None,
@@ -214,7 +228,7 @@ def run_page(directory: pathlib.Path, probe: str, case: dict) -> dict:
     script.write_text(PRELUDE + probe, encoding="utf-8")
     listing.write_text(json.dumps({**case, "parts": {
         "probe_resistor": str(resistor), "probe_mcp9808": str(mcp9808),
-        "probe_twin": str(twin)}}), encoding="utf-8")
+        "probe_twin": str(twin), "probe_button": str(button)}}), encoding="utf-8")
     done = subprocess.run([node, str(script), str(STATIC), str(hooks), str(listing)],
                           capture_output=True, text=True, check=False, timeout=120)
     assert done.returncode == 0, done.stderr
@@ -342,7 +356,7 @@ def test_what_an_uno_cannot_hold_does_not_stop_a_button_beside_it(tmp_path):
     Its description converts no voltage and puts no device on a bus, and
     `drive` refuses a whole post for either, so a sensor beside the button, or
     the button's own solved 0 V, would have stopped the button. A resistor
-    from 2 to GND stands in for the button: the page has no part that is one."""
+    from 2 to GND stands in for a button held down."""
     from webui import api, targets
 
     target = targets.find("avr")
@@ -366,6 +380,303 @@ def test_what_an_uno_cannot_hold_does_not_stop_a_button_beside_it(tmp_path):
         assert [levels for _, levels, _, _ in session.inputs] == [{"2": "open"}, {"2": "low"}]
 
 
+#: A pointer for `board3d.js`'s own handlers (OH-460): a canvas that keeps who
+#: has the pointer and what cursor it shows, and a camera looking at the spot
+#: asked for from `eye`, which is straight above it. `at` is that spot's
+#: middle and an event there; `press` and `release` are the canvas's
+#: `pointerdown` and `pointerup`, and `press` answers whether the page took
+#: the press from the camera's own listener. A press is at 0 ms by the event's
+#: clock and a release at 1000 unless said. `body` is the middle of a button's
+#: one triangle, and `lead` a lead's target.
+POINTER = r"""
+const { pointer } = page.__probe;
+const canvas = {
+  held: [], style: { cursor: "" }, events: 0,
+  getBoundingClientRect: () => ({ left: 0, top: 0, width: 100, height: 100 }),
+  setPointerCapture(id) { this.held.push(id); },
+  releasePointerCapture(id) { this.held = this.held.filter((one) => one !== id); },
+  dispatchEvent() { this.events += 1; },
+};
+view.renderer.domElement = canvas;
+view.controls.enabled = true;
+const eye = new THREE.Vector3(0, 5, 0);
+const at = (spot, id = 1, timeStamp = 0) => {
+  view.scene.updateMatrixWorld(true);
+  view.camera.position.copy(spot).add(eye);
+  view.camera.lookAt(spot);
+  view.camera.updateMatrixWorld(true);
+  let taken = false;
+  return { clientX: 50, clientY: 50, button: 0, pointerId: id, timeStamp, preventDefault() {},
+           stopPropagation() { taken = true; }, taken: () => taken };
+};
+const body = (part) => {
+  view.scene.updateMatrixWorld(true);
+  return part.localToWorld(new THREE.Vector3(0.3, 0, 0.3));
+};
+const lead = (part, name) => part.userData.terminals.get(name)
+  .getWorldPosition(new THREE.Vector3());
+const press = (spot, id, when) => {
+  const event = at(spot, id, when); pointer.down(event); return event.taken(); };
+const release = (spot, id, when = 1000) => pointer.up(at(spot, id, when));
+const wait = (ms) => new Promise((done) => setTimeout(done, ms));
+const now = () => ({ enabled: view.controls.enabled, held: [...canvas.held],
+                     wires: view.wires.length, events: canvas.events,
+                     reasons: page.parts().map((part) => part.reason) });
+"""
+
+#: An Uno drawn with pin 2 an input, a button from it to GND, and every post
+#: kept; what follows it presses.
+BUTTON_ON_AN_UNO = POINTER + r"""
+const posted = [];
+api = async (url, options) => {
+  posted.push(JSON.parse(options.body).levels["2"]);
+  return { ok: true, json: async () => ({}) };
+};
+page.showBoard(given.layout, null);
+page.setLevels({ "2": "input" });
+const button = await page.addPart("probe_button");
+page.connect("2", button, "lead A");
+page.connect("GND", button, "lead B");
+await settled();
+"""
+
+
+def test_a_pointer_held_on_a_button_holds_it_down_and_lets_it_go(tmp_path):
+    """**The page's own pointer handlers press the button** (OH-460). Pressed,
+    pin 2 is posted low; let go, open. While it is held the camera does not
+    turn and the canvas keeps the pointer, so a release off the canvas still
+    arrives; afterwards both are given back. The panel is told each time, and
+    reads which from the part's reason. Another finger, put down or lifted
+    meanwhile, does nothing."""
+    got = run_page(tmp_path, BUTTON_ON_AN_UNO + r"""
+const seen = { before: now() };
+seen.taken = press(body(button));
+seen.down = now();
+press(lead(button, "lead A"), 2);
+release(body(button), 2);
+seen.second = now();
+release(body(button).add(new THREE.Vector3(40, 0, 40)));
+seen.up = now();
+await settled();
+console.log(JSON.stringify({ ...seen, posted, warned }));
+""", {"layout": layout("Arduino Uno")})
+    assert got["posted"] == ["open", "low", "open"], got["posted"]
+    assert got["taken"] is True
+    assert got["before"]["enabled"] is True and got["before"]["held"] == []
+    assert got["down"]["enabled"] is False and got["down"]["held"] == [1], got["down"]
+    assert got["second"] == got["down"], got["second"]
+    assert got["up"]["enabled"] is True and got["up"]["held"] == [], got["up"]
+    assert got["down"]["reasons"] == ["held down: its two terminals are joined"]
+    assert got["up"]["reasons"] == got["before"]["reasons"] == [
+        "up: its two terminals are apart until it is pressed in the picture"]
+    assert got["before"]["events"] < got["down"]["events"] < got["up"]["events"]
+    assert got["warned"] == []
+
+
+def test_a_press_on_a_buttons_lead_starts_a_wire_and_one_on_nothing_is_the_cameras(tmp_path):
+    """A button is pressed by its body, and by nothing else (OH-460): its
+    lead is still where a wire starts, another part's body is not a button,
+    a second finger does not press it while the wire is drawn, and a press on
+    nothing is left for the camera. Resting on the body shows the cursor a pad
+    does, and lights nothing: a button's materials are every other button's
+    too."""
+    got = run_page(tmp_path, BUTTON_ON_AN_UNO + r"""
+const resistor = await page.addPart("probe_resistor");
+const seen = { before: now() };
+seen.lead = press(lead(button, "lead A"));
+press(body(button), 2);
+seen.wiring = now();
+release(body(button).add(new THREE.Vector3(40, 0, 40)));
+seen.dropped = now();
+seen.nothing = press(body(button).add(new THREE.Vector3(40, 0, 40)));
+seen.resistor = press(body(resistor));
+seen.after = now();
+pointer.move(at(body(button)));
+seen.over = canvas.style.cursor;
+seen.glow = [];
+button.traverse((object) => {
+  if (object.isMesh && object.userData.terminal === undefined) {
+    seen.glow.push(object.material.emissive.getHex());
+  }
+});
+pointer.move(at(body(button).add(new THREE.Vector3(40, 0, 40))));
+seen.off = canvas.style.cursor;
+await settled();
+console.log(JSON.stringify({ ...seen, posted }));
+""", {"layout": layout("Arduino Uno")})
+    assert got["posted"] == ["open"], got["posted"]
+    assert got["lead"] is True and got["wiring"]["wires"] == got["before"]["wires"] + 1
+    assert got["wiring"]["reasons"] == got["before"]["reasons"]
+    assert got["dropped"]["wires"] == got["before"]["wires"]
+    assert got["nothing"] is False and got["resistor"] is False
+    assert got["after"]["enabled"] is True and got["after"]["held"] == []
+    assert (got["over"], got["off"]) == ("pointer", "")
+    assert got["glow"] and set(got["glow"]) == {0}, got["glow"]
+
+
+def test_a_button_taken_away_while_held_gives_the_pointer_back(tmp_path):
+    """Removed, or cleared off with the bench, while a pointer holds it: the
+    pin is let go, the camera turns again, and the release that arrives later
+    finds nothing to do (OH-460). A board drawn anew takes the wires and
+    leaves the button on the bench, still held until it is let go."""
+    got = {}
+    for how in ("page.removePart(0)", "page.clearBench({ parts: true })",
+                "page.showBoard(given.layout, null)"):
+        directory = tmp_path / str(len(got))
+        directory.mkdir()
+        got[how] = run_page(directory, BUTTON_ON_AN_UNO + r"""
+const spot = body(button);
+press(spot);
+HOW;
+const gone = now();
+release(spot);
+await settled();
+console.log(JSON.stringify({ gone, after: now(), posted, warned }));
+""".replace("HOW", how), {"layout": layout("Arduino Uno")})
+    for how, seen in got.items():
+        stays = "showBoard" in how
+        assert seen["gone"]["enabled"] is not stays, (how, seen)
+        assert seen["gone"]["held"] == ([1] if stays else []), (how, seen)
+        assert seen["after"]["enabled"] is True and seen["after"]["held"] == [], (how, seen)
+        assert seen["posted"][:2] == ["open", "low"], (how, seen)
+        assert "low" not in seen["posted"][2:], (how, seen)
+        assert stays or seen["posted"][2:] == ["open"], (how, seen)
+        assert seen["warned"] == [], (how, seen)
+
+
+def test_the_nearer_of_a_buttons_body_and_its_lead_takes_the_press(tmp_path):
+    """Seen from the far side of the switch, its lead's target lies behind its
+    body, and a press on what is drawn there is a press on the body; from the
+    lead's own side it starts a wire (OH-460). The cursor's rule is the same,
+    and it is left alone while a button is held."""
+    got = run_page(tmp_path, BUTTON_ON_AN_UNO + r"""
+button.traverse((object) => {
+  if (object.isMesh && object.userData.terminal === undefined) object.material.side = THREE.DoubleSide;
+});
+const spot = lead(button, "lead A");
+const seen = {};
+eye.copy(body(button)).sub(spot).multiplyScalar(2);
+pointer.move(at(spot));
+seen.over = view.hovered?.object === button;
+press(spot);
+seen.behind = now();
+pointer.move(at(spot));
+seen.whileHeld = canvas.style.cursor;
+release(spot);
+const far = body(button);
+eye.copy(spot).sub(far).multiplyScalar(2);
+pointer.move(at(far));
+seen.lead = view.hovered?.object === button.userData.terminals.get("lead A");
+press(far);
+seen.inFront = now();
+console.log(JSON.stringify(seen));
+""", {"layout": layout("Arduino Uno")})
+    down = ["held down: its two terminals are joined"]
+    assert got["over"] is True and got["behind"]["reasons"] == down, got
+    assert got["whileHeld"] == "", got
+    assert got["lead"] is True and got["inFront"]["reasons"] != down, got
+    assert got["inFront"]["wires"] == got["behind"]["wires"] + 1, got
+
+
+def test_a_pad_behind_a_button_does_not_hide_the_lead_in_front_of_it(tmp_path):
+    """**A pad wins over a terminal, and not from behind a button's body.** With
+    pin 2's pad, the switch's body and its lead in one line, a press from the
+    lead's end starts a wire on the lead; the pad, drawn behind both, neither
+    takes it nor hands it to the button. From the pad's end the pad has it, and
+    so it does with the lead in front of it and the body behind them both."""
+    got = run_page(tmp_path, BUTTON_ON_AN_UNO + r"""
+view.scene.updateMatrixWorld(true);
+const pad = view.pads.get("2")[0];
+const toBody = body(button).sub(lead(button, "lead A")).normalize();
+const local = (spot) => view.bench.worldToLocal(spot.clone());
+const bodyAt = (along) => button.position.add(
+  local(pad.getWorldPosition(new THREE.Vector3()).addScaledVector(toBody, along))
+    .sub(local(body(button))));
+const reach = body(button).distanceTo(lead(button, "lead A"));
+button.traverse((object) => {
+  if (object.isMesh && object.userData.terminal === undefined) object.material.side = THREE.DoubleSide;
+});
+const from = {};
+for (const [end, along, away] of [["lead", -20, -10], ["pad", -20, 40], ["both", reach / 2, -10]]) {
+  bodyAt(along);
+  view.scene.updateMatrixWorld(true);
+  const spot = lead(button, "lead A");
+  eye.copy(toBody).multiplyScalar(away);
+  pointer.move(at(spot));
+  const over = view.hovered?.object;
+  press(spot);
+  const post = view.dragging?.post;
+  from[end] = [over, post].map((one) => one === pad ? "pad"
+    : one === button.userData.terminals.get("lead A") ? "lead A" : String(one?.name));
+  from[end].push(button.userData.pressed);
+  release(new THREE.Vector3(500, 500, 500));
+}
+console.log(JSON.stringify(from));
+""", {"layout": layout("Arduino Uno")})
+    assert got == {"lead": ["lead A", "lead A", False], "pad": ["pad", "pad", False],
+                   "both": ["pad", "pad", False]}, got
+
+
+def test_a_button_whose_pointer_is_taken_away_is_let_up(tmp_path):
+    """The browser can end a capture with no `pointerup`: the button is let
+    up as if it had come (OH-460). `mount` listens for it, which is read here,
+    there being no canvas to dispatch it."""
+    got = run_page(tmp_path, BUTTON_ON_AN_UNO + r"""
+press(body(button));
+pointer.lost(at(body(button), 1, 1000));
+const lost = now();
+release(body(button));
+await settled();
+console.log(JSON.stringify({ lost, after: now(), posted }));
+""", {"layout": layout("Arduino Uno")})
+    assert got["lost"]["enabled"] is True and got["lost"]["held"] == []
+    assert got["after"] == got["lost"]
+    assert got["posted"] == ["open", "low", "open"]
+    assert 'addEventListener("lostpointercapture", releaseButton)' in (
+        STATIC / "board3d.js").read_text(encoding="utf-8")
+
+
+def test_a_tapped_button_stays_down_long_enough_for_a_sketch_to_see(tmp_path):
+    """A tap of 5 ms is over before the sketch's next turn, so the button
+    stays down for 400 ms from the press while the pointer and the camera go
+    back at once (OH-460). Pressed again before that, it is held down by the
+    second press alone; taken off the bench, nothing is left to let it up."""
+    got = run_page(tmp_path, BUTTON_ON_AN_UNO + r"""
+const seen = {};
+press(body(button));
+release(body(button), 1, 5);
+seen.tapped = now();
+await wait(300);
+seen.still = now();
+await wait(250);
+seen.up = now();
+press(body(button), 1, 2000);
+release(body(button), 1, 2005);
+press(body(button), 1, 2100);
+await wait(550);
+seen.again = now();
+release(body(button), 1, 2700);
+seen.released = now();
+press(body(button), 1, 3000);
+release(body(button), 1, 3005);
+page.removePart(0);
+seen.gone = now();
+await wait(550);
+seen.later = now();
+await settled();
+console.log(JSON.stringify({ ...seen, posted, warned }));
+""", {"layout": layout("Arduino Uno")})
+    down = ["held down: its two terminals are joined"]
+    assert got["tapped"]["enabled"] is True and got["tapped"]["held"] == []
+    assert got["tapped"]["reasons"] == got["still"]["reasons"] == down
+    assert got["up"]["reasons"] != down and got["up"]["events"] > got["still"]["events"]
+    assert got["again"]["reasons"] == down and got["again"]["held"] == [1]
+    assert got["released"]["reasons"] == got["up"]["reasons"]
+    assert got["later"] == got["gone"], got
+    assert got["posted"] == ["open", "low", "open", "low", "open", "low", "open"]
+    assert got["warned"] == []
+
+
 def test_a_refused_drive_is_reported_once_and_not_retried(tmp_path):
     """The server refuses a bench solved for a board it is not running. The
     page says so in the console, and the next poll does not post the same
@@ -809,10 +1120,30 @@ console.log(JSON.stringify({ seen, warned }));
 """
 
 
-def echoed(tmp_path, core, rows):
+#: The same path with a push button wired once and then pressed and let go
+#: with a pointer (OH-460), where `END_TO_END` wires and unwires a resistor.
+PRESSED_END_TO_END = POINTER + END_TO_END.split("const seen =")[0] + r"""
+const button = await page.addPart("probe_button");
+page.connect(given.input, button, "lead A");
+page.connect(given.rail, button, "lead B");
+const seen = [await poll()];
+press(body(button));
+seen.push(await poll());
+release(body(button));
+seen.push(await poll());
+press(body(button), 1, 2000);
+release(body(button), 1, 2005);
+seen.push(await poll());
+await wait(450);
+seen.push(await poll());
+console.log(JSON.stringify({ seen, warned }));
+"""
+
+
+def echoed(tmp_path, core, rows, probe=END_TO_END):
     """What the page saw, warned and had the session record, for each row of
     `(board, input, output, mode, rail)`: `ECHO_SKETCH` compiled for the
-    board, loaded on a real server, and `END_TO_END` run against it."""
+    board, loaded on a real server, and `probe` run against it."""
     from webui import compile as compiler
     from webui import emulator_server, targets
 
@@ -843,7 +1174,7 @@ def echoed(tmp_path, core, rows):
                 pass
             directory = tmp_path / str(len(watched))
             directory.mkdir()
-            got = run_page(directory, END_TO_END, {
+            got = run_page(directory, probe, {
                 "server": base, "board": board, "input": pin_in, "output": pin_out, "rail": rail})
             record = [levels.get(pin_in) for _, levels, _volts, _devices
                       in server.RequestHandlerClass.boards.session.inputs]
@@ -885,6 +1216,21 @@ def test_the_page_drives_an_uno_sketch_through_the_server(tmp_path):
         ("Arduino Uno", "5V"): (["low", "high", "low"], [], ["open", "high", "open"])}
 
 
+def test_a_button_pressed_on_the_page_reads_low_in_an_uno_sketch(tmp_path):
+    """**A push button and `INPUT_PULLUP`, as a tutorial wires them** (OH-460):
+    a button from pin 2 to GND, and a sketch compiled for the Uno copying pin
+    2 to pin 13. Up, the bench states nothing and the chip's own pull-up reads
+    high; held down with a pointer the sketch reads low; let go, high again. A
+    tap of 5 ms, over before the sketch's next turn, reads low and high too.
+    The levels are the ones `circuit.js` solved, taken by `webui/api.py`'s
+    `BoardSession` through the server, and its record holds them in order."""
+    watched = echoed(tmp_path, "avr", [("Arduino Uno", "2", "13", "INPUT_PULLUP", "GND")],
+                     PRESSED_END_TO_END)
+    assert watched == {("Arduino Uno", "GND"): (
+        ["high", "low", "high", "low", "high"], [],
+        ["open", "low", "open", "low", "open"])}
+
+
 # --- a voltage, end to end (OH-161 step 4) -----------------------------------
 
 #: Prints each code `analogRead(A0)` gives that differs from the last.
diff --git a/tests/webui/test_board3d.py b/tests/webui/test_board3d.py
index 85cdc771..0761ee6d 100644
--- a/tests/webui/test_board3d.py
+++ b/tests/webui/test_board3d.py
@@ -390,13 +390,14 @@ def test_the_pin_table_names_the_pin_first():
 
 def test_hovering_lights_what_a_press_would_grab():
     """Resting the pointer on a pad or terminal lights it and turns the
-    cursor (OH-144), in the SAME `padUnder() ?? terminalUnder()` order the
-    drag uses -- so what glows is exactly what a press takes. The restore
-    runs from every path that could invalidate the lit mesh, because a glow
-    restored only on the next move would outlive a disposed material."""
+    cursor (OH-144), asking the SAME `pressable()` a press asks (OH-460) --
+    so what glows is exactly what a press takes. The restore runs from every
+    path that could invalidate the lit mesh, because a glow restored only on
+    the next move would outlive a disposed material."""
     code = stripped(RENDERER.read_text(encoding="utf-8"))
     body = code.split("function hover() {")[1].split("\n}")[0]
-    assert "padUnder() ?? terminalUnder()" in body, (
+    down = code.split("function onPointerDown(event) {")[1].split("\n}")[0]
+    assert "= pressable();" in body and "= pressable();" in down, (
         "hover picks in a different order than the drag grabs"
     )
     assert "emissive.setScalar(HOVER_GLOW)" in body
@@ -2554,16 +2555,15 @@ def test_the_cold_page_does_not_ask_about_no_board():
 
 def test_the_drag_starts_on_a_part_terminal_too():
     """**The UI half of OH-116, without which the netlist half is dead
-    code.** The drag is a THREE.js raycast with no headless harness -- the
-    OH-215 tests below run `carvePins` under node, but nothing there drives
-    a pointer -- so the wiring is pinned at the source with comments
-    stripped: the press falls through to
-    `terminalUnder`, the drop refuses the wire\'s own starting anchor, the
-    bench wire carries its `from` end, and `removePart` takes the wires
-    that BEGIN on the part with it."""
+    code.** What a press takes is driven under node in test_bench_drive.py
+    (OH-460); the rest of the wiring is pinned at the source with comments
+    stripped: a press asks for a pad and then for a terminal, the drop
+    refuses the wire\'s own starting anchor, the bench wire carries its
+    `from` end, and `removePart` takes the wires that BEGIN on the part with
+    it."""
     source = RENDERER.read_text(encoding="utf-8")
     code = stripped(source)
-    assert "padUnder() ?? terminalUnder()" in code, (
+    assert "[padUnder(), terminalUnder()]" in code, (
         "a drag cannot start on a part terminal"
     )
     assert "terminal !== view.dragging.post" in code, (
diff --git a/tests/webui/test_circuit.py b/tests/webui/test_circuit.py
index ce36ddba..269109b2 100644
--- a/tests/webui/test_circuit.py
+++ b/tests/webui/test_circuit.py
@@ -112,6 +112,14 @@ POT = {
     "model": {"kind": "potentiometer", "ohms": 5500.0},
 }
 
+#: The tactile switch, as `tools/import_3d_model.py`'s `BUTTON_ELECTRICAL`
+#: describes it (OH-460). It states no number: held down it joins its two
+#: terminals and up it does not, and `pressed` on the part says which.
+BUTTON = {
+    "label": "Push button", "terminals": ["lead A", "lead B"],
+    "model": {"kind": "button"},
+}
+
 #: An Uno's power and digital pads, as `webui/api.py` sends them. **Three GND
 #: pads, because an Uno has three** — the pad map carries one on the digital
 #: header and two on the power header, and a circuit has to treat them as one
@@ -212,6 +220,7 @@ def run(tmp_path: pathlib.Path, body: str) -> dict:
         f"const LED = {json.dumps(LED)};\n"
         f"const RESISTOR = {json.dumps(RESISTOR)};\n"
         f"const POT = {json.dumps(POT)};\n"
+        f"const BUTTON = {json.dumps(BUTTON)};\n"
         f"const PADS = {json.dumps(PADS)};\n"
         f"const C3 = {json.dumps(C3)};\n"
         f"const XIAO = {json.dumps(XIAO)};\n"
@@ -1386,8 +1395,26 @@ def test_the_resistor_the_page_loads_carries_the_value_the_tests_use():
     assert part.lens is None
     assert {p.name for p in PARTS if p.lens is None} == {
         part.name, "Potentiometer_Bourns_3266W_Vertical", "MSOP-8_3x3mm_P0.65mm",
+        "SW_PUSH_1P1T_6x3.5mm_H4.3_APEM_MJTP1243",
     }
 
+
+def test_the_button_the_page_loads_is_the_one_the_tests_press():
+    """`BUTTON` above is `tools/import_3d_model.py`'s, or this fails (OH-460).
+
+    It cites no number: a closed contact is a join and an open one is nothing,
+    so a figure appearing here would be one `circuit.js` does not read.
+    """
+    from tools.import_3d_model import BUTTON_ELECTRICAL, PARTS
+
+    assert BUTTON_ELECTRICAL.kind == BUTTON["model"]["kind"]
+    assert BUTTON_ELECTRICAL.cited == {}
+    part = next(p for p in PARTS if p.electrical is BUTTON_ELECTRICAL)
+    assert part.label == BUTTON["label"]
+    assert list(part.terminals) == BUTTON["terminals"]
+    assert part.lens is None
+
+
 def test_a_resistor_on_the_weakest_pin_is_still_well_clear_of_the_threshold(tmp_path):
     """**The paragraph over `LIT_AMPS`, as two numbers rather than a claim.**
 
@@ -2619,3 +2646,169 @@ def test_every_i2c_device_part_names_a_device_the_server_models():
         assert part.electrical.device in BoardSession.DEVICE_PARTS, (
             f"{part.name} names device {part.electrical.device!r}; the server "
             f"models {list(BoardSession.DEVICE_PARTS)}")
+
+
+#: Pin 2 left as an input beside the pads above, and a button's two states.
+BUTTON_BENCH = """
+    const pads = PADS.concat([{name: "2", state: "input"}]);
+    const press = (wires, pressed, more = [], supply = UNO) => analyse({
+      supply, pads, parts: [{...BUTTON, pressed}, ...more], wires});
+    const toGround = [{pad: "2", part: 0, terminal: "lead A"},
+                      {pad: "GND", part: 0, terminal: "lead B"}];
+"""
+
+
+def test_a_button_to_ground_leaves_the_pin_unstated_when_up_and_low_when_down(tmp_path):
+    """**What `INPUT_PULLUP` and a button need of the bench** (OH-460).
+
+    Up, the bench states nothing for pin 2, so the core's own pull-up decides
+    what `digitalRead` returns. Stating "high" there would be this file
+    answering for a resistor inside the chip. Down, the pin is on ground.
+    """
+    got = run(tmp_path, BUTTON_BENCH + """
+        const up = press(toGround, false);
+        const down = press(toGround, true);
+        console.log(JSON.stringify({up, down}));
+    """)
+    assert got["up"]["ok"] and got["down"]["ok"]
+    assert got["up"]["inputs"]["2"] == "open"
+    assert "2" not in got["up"]["volts"]
+    assert got["down"]["inputs"]["2"] == "low"
+    # The pin beside it is on nothing either way.
+    assert got["up"]["inputs"]["11"] == got["down"]["inputs"]["11"] == "open"
+    for state, word in (("up", "apart"), ("down", "joined")):
+        part = got[state]["parts"][0]
+        assert part["drive"] == "off" and part["amps"] is None
+        assert part["reason"].startswith("up" if state == "up" else "held down")
+        assert word in part["reason"]
+        assert got[state]["note"] is None
+
+
+def test_a_button_carries_what_reaches_it_and_stands_in_for_nothing(tmp_path):
+    """A button in series with an LED: dark when up, and when down the current
+    is the one the same circuit has with a wire in the button's place.
+
+    A button taken for a part nobody modelled would be `ASSUMED_OHMS`, which
+    withholds every current on the bench and blinds every input.
+    """
+    got = run(tmp_path, BUTTON_BENCH + """
+        const wires = [
+          {pad: "13", part: 0, terminal: "lead A"},
+          {from: {part: 0, terminal: "lead B"}, part: 1, terminal: "lead A"},
+          {from: {part: 1, terminal: "lead B"}, part: 2, terminal: "anode"},
+          {pad: "GND", part: 2, terminal: "cathode"}];
+        const wire = analyse({supply: UNO, pads, parts: [RESISTOR, LED], wires: [
+          {pad: "13", part: 0, terminal: "lead A"},
+          {from: {part: 0, terminal: "lead B"}, part: 1, terminal: "anode"},
+          {pad: "GND", part: 1, terminal: "cathode"}]});
+        const rest = [RESISTOR, LED];
+        console.log(JSON.stringify({
+          up: press(wires, false, rest).parts[2],
+          down: press(wires, true, rest).parts[2], wire: wire.parts[1]}));
+    """)
+    assert got["up"]["drive"] == "off"
+    assert got["down"]["drive"] == "lit"
+    assert got["down"]["amps"] == pytest.approx(got["wire"]["amps"])
+
+
+def test_a_button_held_between_two_rails_is_a_short(tmp_path):
+    """And up it is not one: the same two wires, and only the press between."""
+    got = run(tmp_path, BUTTON_BENCH + """
+        const rails = [{pad: "5V", part: 0, terminal: "lead A"},
+                       {pad: "GND", part: 0, terminal: "lead B"}];
+        console.log(JSON.stringify({up: press(rails, false),
+                                    down: press(rails, true)}));
+    """)
+    assert got["up"]["ok"] is True
+    assert got["down"]["ok"] is False
+    assert "short circuit" in got["down"]["note"]
+
+
+def test_a_button_held_from_a_driven_pin_to_ground_names_the_pins_current(tmp_path):
+    """Pin 13 driven high and held on ground is 125 mA through the pin."""
+    got = run(tmp_path, BUTTON_BENCH + """
+        const wires = [{pad: "13", part: 0, terminal: "lead A"},
+                       {pad: "GND", part: 0, terminal: "lead B"}];
+        console.log(JSON.stringify({up: press(wires, false).note,
+                                    down: press(wires, true).note}));
+    """)
+    assert got["up"] is None
+    assert "125" in got["down"] and "13" in got["down"]
+
+
+def test_a_button_shorting_a_pin_of_typical_drive_says_so(tmp_path):
+    """A typical supply claims no current and names no limit, so the short is
+    said on the button or nowhere. Two pins held apart are one as well; a high
+    pin on the rail that feeds it, or a low one on ground, is not."""
+    got = run(tmp_path, BUTTON_BENCH + """
+        const wires = (one, other) => [{pad: one, part: 0, terminal: "lead A"},
+                                       {pad: other, part: 0, terminal: "lead B"}];
+        const c3 = [{name: "GND", state: "power"}, {name: "3V3", state: "power"},
+                    {name: "D0", state: "high"}, {name: "D1", state: "low"}];
+        const held = (one, other) => analyse({supply: C3, pads: c3,
+          parts: [{...BUTTON, pressed: true}], wires: wires(one, other)}).parts[0].reason;
+        console.log(JSON.stringify({ground: held("D0", "GND"), pins: held("D0", "D1"),
+          rail: held("D0", "3V3"), low: held("D1", "GND")}));
+    """)
+    plain = "held down: its two terminals are joined"
+    assert got["ground"] == plain + ", and GND and D0 are shorted together"
+    assert got["pins"] == plain + ", and D0 and D1 are shorted together"
+    assert got["rail"] == got["low"] == plain
+
+
+def test_a_button_held_down_carries_an_unanswerable_pad_to_the_part_behind_it(tmp_path):
+    """A0 reads `unknown`. An LED behind a held button is as unanswerable as
+    one wired to A0, and not "nothing is driving it". A rail's voltage is
+    known whatever else is on it, so an LED returning to ground still lights
+    while a button holds A0 on ground."""
+    got = run(tmp_path, BUTTON_BENCH + """
+        const behind = (pressed) => press([
+          {pad: "A0", part: 0, terminal: "lead A"},
+          {from: {part: 0, terminal: "lead B"}, part: 1, terminal: "anode"},
+          {pad: "GND", part: 1, terminal: "cathode"}], pressed, [LED]).parts[1];
+        const beside = press([
+          {pad: "A0", part: 0, terminal: "lead A"},
+          {pad: "GND", part: 0, terminal: "lead B"},
+          {pad: "13", part: 2, terminal: "lead A"},
+          {from: {part: 2, terminal: "lead B"}, part: 1, terminal: "anode"},
+          {pad: "GND", part: 1, terminal: "cathode"}], true, [LED, RESISTOR]).parts[1];
+        console.log(JSON.stringify({up: behind(false), down: behind(true), beside}));
+    """)
+    assert "nothing is driving it" in got["up"]["reason"]
+    assert got["down"]["drive"] == "unanswerable"
+    assert "cannot answer for" in got["down"]["reason"]
+    assert got["beside"]["drive"] == "lit"
+
+
+def test_an_led_a_button_shorts_out_goes_dark(tmp_path):
+    """The button carries the current past the LED, and the resistor in line
+    with both still carries it."""
+    got = run(tmp_path, BUTTON_BENCH + """
+        const wires = [
+          {pad: "13", part: 2, terminal: "lead A"},
+          {from: {part: 2, terminal: "lead B"}, part: 1, terminal: "anode"},
+          {pad: "GND", part: 1, terminal: "cathode"},
+          {from: {part: 1, terminal: "anode"}, part: 0, terminal: "lead A"},
+          {from: {part: 1, terminal: "cathode"}, part: 0, terminal: "lead B"}];
+        const at = (pressed) => press(wires, pressed, [LED, RESISTOR]).parts;
+        console.log(JSON.stringify({up: at(false), down: at(true)}));
+    """)
+    assert got["up"][1]["drive"] == "lit"
+    assert got["down"][1]["drive"] == "off" and got["down"][2]["drive"] == "lit"
+
+
+def test_a_button_on_a_pad_nobody_can_answer_for_decides_no_input(tmp_path):
+    """A0 reads `unknown`, so holding pin 2 on it states nothing of pin 2 --
+    and the button still says it is down, which is not in doubt."""
+    got = run(tmp_path, BUTTON_BENCH + """
+        const wires = [{pad: "2", part: 0, terminal: "lead A"},
+                       {pad: "A0", part: 0, terminal: "lead B"}];
+        const down = press(wires, true);
+        const loose = press([toGround[0]], true);
+        console.log(JSON.stringify({down, loose}));
+    """)
+    assert got["down"]["inputs"]["2"] == "open"
+    assert "held down" in got["down"]["parts"][0]["reason"]
+    # One lead wired is one lead wired, held down or not.
+    assert got["loose"]["inputs"]["2"] == "open"
+    assert "mid-air" in got["loose"]["parts"][0]["reason"]
diff --git a/tools/import_3d_model.py b/tools/import_3d_model.py
index 8de88cc9..b3e0e6fc 100644
--- a/tools/import_3d_model.py
+++ b/tools/import_3d_model.py
@@ -2130,10 +2130,10 @@ class Electrical:
     same way it already carries its own lead positions.
     """
 
-    #: What kind of element this is in the netlist. `diode` is the only one so
-    #: far, and a part with no `Electrical` at all is honestly modelled as a
-    #: conductor of unknown value -- see `analyse`, which then refuses to report
-    #: a current for anything on that bench.
+    #: What kind of element this is in the netlist, by the names `circuit.js`
+    #: tells them apart by. A part with no `Electrical` at all is honestly
+    #: modelled as a conductor of unknown value -- see `analyse`, which then
+    #: refuses to report a current for anything on that bench.
     kind: str
     #: name -> (value in SI units, where the value came from).
     cited: dict[str, tuple[float, str]]
@@ -2432,12 +2432,11 @@ KICAD_FOOTPRINTS = ("https://gitlab.com/kicad/libraries/kicad-footprints/-/raw/"
 #: the vendors' board models and for the reason `rules/licence-hygiene.md`
 #: section 4 gives.
 #:
-#: **Only parts that can honestly show a pin state are here.** A tactile
-#: switch is in the same library and is not: it is an *input*, it would drive
-#: a pin, and OH-73 records at length that driving a pin needs the `PIN`
-#: registers this repository has already written down as unmodelled. A switch
-#: on this bench would be a part that does nothing, which is worse than no
-#: switch at all.
+#: **Only parts that do something here are here.** A part shows a pin's state,
+#: or it changes what a pin reads. A tactile switch does the second, and was
+#: left out while no input on this bench reached a sketch; the page now posts
+#: what the bench puts on each input, and `BUTTON_ELECTRICAL` below is the
+#: switch (OH-460).
 #: **The first three-terminal part, and why its one number is 5,500 and not
 #: 5,000.** Bourns' 3266 series sells the '502' code at 5 kOhm with a +/-10%
 #: element tolerance, and the TOP of that band computes the LEAST current --
@@ -2512,6 +2511,23 @@ MCP9808_ELECTRICAL = Electrical(
     ),
 )
 
+#: **A push button states no number, and that is the whole of its model**
+#: (OH-460). `circuit.js` joins its two terminals while the page holds it down
+#: and does nothing at all while it is up. It never drives a level: up, an
+#: input it is wired to is left to the pin's own pull-up, which is the
+#: board's to answer. Its contact resistance is well under the ohms a pin's
+#: own output has, so it is left out rather than cited for a part this mesh
+#: does not name a grade of.
+BUTTON_ELECTRICAL = Electrical(
+    kind="button",
+    note=(
+        "a momentary normally-open contact: its two terminals are one net "
+        "while it is held down and two while it is up. Contact resistance "
+        "and bounce are not modelled"
+    ),
+    cited={},
+)
+
 PARTS: tuple[Part, ...] = (
     #: All three carry the same electrical model, because all three are the
     #: same die behind a different lens: a 10 mm LED is a 5 mm LED you can see
@@ -2600,6 +2616,17 @@ PARTS: tuple[Part, ...] = (
          footprint="Package_SO.pretty/MSOP-8_3x3mm_P0.65mm.kicad_mod",
          footprint_pin=(4572, "c85207be7edf4b5e1a128249fb05f91b67d622f536fc832d7a9f2a7f1e9a1223"),
          step_pin=(125469, "847c4c5023fe1603fbd36900a5dcc4bd3901ba473f71d42c9a469f0236eaadf3")),
+    #: **The two-legged switch and not the four-legged one** a person may have
+    #: in a drawer. The 6 x 6 mm square ones in the same library stand on four
+    #: legs that are two terminals, one pair joined inside the case, and
+    #: `lead_tips` names one terminal per leg. This one is the same contact on
+    #: two legs, 6.5 mm apart: KiCad's footprint for it calls it a "tactile
+    #: push button, 6x3.5mm" and gives it the two pads "1" and "2". Neither
+    #: leg is a side a current must enter by, so they take the resistor's names.
+    Part("Button_Switch_THT", "SW_PUSH_1P1T_6x3.5mm_H4.3_APEM_MJTP1243",
+         label="Push button", lens=None, terminals=("lead A", "lead B"),
+         electrical=BUTTON_ELECTRICAL,
+         step_pin=(97575, "dd4ac885c4cc67869374a0be3d2fbff0da08697d8e974a30de3d7155cbd807cf")),
 )
 
 
diff --git a/webui/static/board3d.js b/webui/static/board3d.js
index 3320b6a7..45474fd9 100644
--- a/webui/static/board3d.js
+++ b/webui/static/board3d.js
@@ -701,6 +701,9 @@ const view = {
   //: see the animation loop, which is the only thing that writes it.
   ropes: [],
   dragging: null,    // the wire under the pointer, if there is one
+  //: The push button a pointer is holding down, as `{part, pointerId, since}`,
+  //: or null (OH-460). Never set while `dragging` is: one press does one thing.
+  held: null,
   last: 0,           // the previous frame's timestamp, in milliseconds
   palette: {},
   frame: 0,
@@ -1055,6 +1058,7 @@ export function mount(canvas) {
   canvas.addEventListener("pointerup", onPointerUp);
   canvas.addEventListener("pointerleave", dehover);
   canvas.addEventListener("pointercancel", onPointerUp);
+  canvas.addEventListener("lostpointercapture", releaseButton);
 
   resize();
   window.addEventListener("resize", resize);
@@ -1268,6 +1272,8 @@ function release(object) {
  */
 function releasePart(part) {
   dehover();
+  if (view.held?.part === part) letGo();
+  clearTimeout(part.userData.letUp);
   part.userData.lens?.material?.dispose();
   part.traverse((object) => {
     if (object.isMesh && object.userData.terminal !== undefined) release(object);
@@ -2667,6 +2673,9 @@ export async function addPart(kind) {
   if (part.userData.electrical?.kind === "i2c_device") {
     part.userData.celsius = DEFAULT_CELSIUS;
   }
+  // Whether the button is held down, on the part like the temperature above:
+  // `applyCircuit` hands it to the solve, and a part without one is no button.
+  if (part.userData.electrical?.kind === "button") part.userData.pressed = false;
   for (const anchor of part.userData.terminals.values()) {
     makeTarget(anchor, view.palette);
   }
@@ -3058,6 +3067,30 @@ function terminalUnder() {
   return hits.length ? hits[0].object.parent : null;
 }
 
+/**
+ * What a press here takes, as `{handle, button}` with at most one of them set:
+ * a pad or terminal to start a wire from, or a push button (OH-460).
+ *
+ * A pad first, a part terminal second (OH-116): the pads carry the levels, so
+ * where the two overlap on screen the pad wins, which is also what every drag
+ * before part-to-part wiring existed did.
+ *
+ * **A handle behind a button's body is out of reach**, and each is asked for
+ * itself: seen from one end of the switch its far lead's target lies behind
+ * the plunger, and seen from below a pad of the board lies behind its near one.
+ */
+function pressable() {
+  const buttons = view.parts.filter((part) => part.userData.pressed !== undefined);
+  const body = raycaster.intersectObjects(buttons, true)
+    .find(({ object }) => object.userData.terminal === undefined);
+  const handle = [padUnder(), terminalUnder()].find((one) => one && !(body
+    && raycaster.intersectObject(one, true)[0].distance > body.distance)) ?? null;
+  if (handle || !body) return { handle, button: null };
+  let button = body.object;
+  while (!buttons.includes(button)) button = button.parent;
+  return { handle, button };
+}
+
 //: A LUMINANCE, not a colour, for the reason STUDIO's numbers are: a tinted
 //: emissive would shift the vendor's metal toward whichever hue was chosen,
 //: and this cue only says "this one", never a state. `setScalar` takes it,
@@ -3073,16 +3106,21 @@ const HOVER_GLOW = 0.6;
  * pad post is made visible for the stay: on the boards drawn as a bare
  * footprint the pads are colliders nobody can see, and the hover is the
  * one moment the page can honestly point at one.
+ *
+ * **A button's body changes the cursor and does not glow** (OH-460): its
+ * materials are shared with every other button on the bench (`releasePart`),
+ * so lighting one would light them all.
  */
 function hover() {
-  const over = padUnder() ?? terminalUnder();
+  const { handle, button } = pressable();
+  const over = button ?? handle;
   if (over === (view.hovered?.object ?? null)) return;
   dehover();
   if (!over) return;
-  const meshes = (over.isMesh ? [over]
+  const meshes = button ? [] : (over.isMesh ? [over]
     : over.children.filter((child) => child.isMesh))
     .filter((mesh) => mesh.material?.emissive);
-  if (!meshes.length) return;
+  if (!meshes.length && !button) return;
   view.hovered = {
     object: over,
     meshes: meshes.map((mesh) => ({
@@ -3145,34 +3183,79 @@ function announce() {
     new CustomEvent("wires-changed", { bubbles: true }));
 }
 
-function onPointerDown(event) {
-  if (!view.renderer || event.button !== 0) return;
-  aim(event);
-  // A pad first, a part terminal second (OH-116): the pads carry the
-  // levels, so where the two overlap on screen the pad wins, which is also
-  // what every drag before part-to-part wiring existed did.
-  const pad = padUnder() ?? terminalUnder();
-  if (!pad) return;
+/** Take the press from the camera, for a wire or a button. */
+function takePress(event) {
   dehover();
-  // Only now is the camera's press taken away, and only because a wire really
-  // did start. A press that missed every pad still turns the board.
   event.stopPropagation();
   event.preventDefault();
   view.controls.enabled = false;
+  capture(event, true);
+}
+
+//: Milliseconds a button stays down from the moment it is pressed, however
+//: soon the pointer lets go (OH-460). **A sketch runs in turns** (`clock.js`),
+//: and a level posted between two of them is all the next one sees: a tap
+//: that came and went inside one turn would never have happened. A turn is
+//: about 76 ms on an Uno. The rest is for a sketch that debounces, whose 50 ms
+//: are its own clock's and take an Uno some 300 ms of ours. Two taps closer
+//: together than this are one press.
+const LEAST_PRESS_MS = 400;
+
+/** Give the pointer and the camera back from the held button. */
+function letGo() {
+  view.controls.enabled = true;
+  capture(view.held, false);
+  view.held = null;
+}
+
+/** Let up the button this pointer is holding, once it has been down for
+ *  `LEAST_PRESS_MS`. True where there was one. */
+function releaseButton(event) {
+  if (!view.held || event.pointerId !== view.held.pointerId) return false;
+  const { part, since } = view.held;
+  letGo();
+  const up = () => {
+    part.userData.pressed = false;
+    applyCircuit();
+    announce();
+  };
+  const left = since + LEAST_PRESS_MS - event.timeStamp;
+  if (left > 0) part.userData.letUp = setTimeout(up, left);
+  else up();
+  return true;
+}
+
+function onPointerDown(event) {
+  // A second finger does nothing while the first holds a button down.
+  if (!view.renderer || event.button !== 0 || view.held) return;
+  aim(event);
+  const { handle: pad, button } = pressable();
+  if (button && !view.dragging) {
+    takePress(event);
+    view.held = { part: button, pointerId: event.pointerId, since: event.timeStamp };
+    clearTimeout(button.userData.letUp);
+    button.userData.pressed = true;
+    applyCircuit();
+    announce();
+    return;
+  }
+  if (!pad) return;
+  // Only now is the camera's press taken away, and only because a wire really
+  // did start. A press that missed every pad and button still turns the board.
+  takePress(event);
   view.dragging = beginWire(pad);
   // The plane the loose end slides on: through the pad, facing the camera, so
   // that dragging up the screen lifts the wire whatever angle the board is
   // seen from.
   view.camera.getWorldDirection(scratch);
   dragPlane.setFromNormalAndCoplanarPoint(scratch, pad.getWorldPosition(dragPoint));
-  capture(event, true);
 }
 
 function onPointerMove(event) {
   if (!view.renderer) return;
   aim(event);
   if (!view.dragging) {
-    hover();
+    if (!view.held) hover();
     return;
   }
   if (raycaster.ray.intersectPlane(dragPlane, dragPoint)) {
@@ -3181,7 +3264,7 @@ function onPointerMove(event) {
 }
 
 function onPointerUp(event) {
-  if (!view.dragging) return;
+  if (releaseButton(event) || !view.dragging) return;
   aim(event);
   const terminal = terminalUnder();
   // Its own starting anchor is not a landing (OH-116): a wire from a
@@ -3240,6 +3323,7 @@ function applyCircuit() {
       // file's to own -- so the verdict goes out with the bench and comes back
       // on the report, and this is the only line that remembers it.
       destroyed: part.userData.destroyed === true,
+      pressed: part.userData.pressed === true,
     })),
     wires: view.wires
       .filter((wire) => wire.terminal)
diff --git a/webui/static/circuit.js b/webui/static/circuit.js
index 40308ded..536e94fc 100644
--- a/webui/static/circuit.js
+++ b/webui/static/circuit.js
@@ -73,6 +73,13 @@
 // solve: it invents no level, and "open" stays open. A board whose supply
 // states no input levels gets an empty map, and nothing is posted to it.
 //
+// ## A push button is a join or nothing (OH-460)
+//
+// Held down, its two terminals are one net; up, they are two. It stamps no
+// element either way, so an input it reaches while up is still "open" and the
+// pin's own pull-up, which is the board's and not the bench's, decides what
+// the sketch reads. Its contact resistance is not modelled.
+//
 // **And the voltage itself, in `volts`** (OH-161 step 4): every input whose
 // node the solve decided -- past a level or between the two -- carries its
 // solved voltage, which is what an ADC on that pin converts. A pad "open"
@@ -413,7 +420,9 @@ export function milliamps(amps) {
  *           voltage or puts no device on a bus, and taken as true where
  *           absent (OH-444)
  *   pads    `[{name, state}]` — the four states `webui/api.py` defines
- *   parts   `[{label, model}]` — index is the identity, `model` may be null
+ *   parts   `[{label, model}]` — index is the identity, `model` may be null;
+ *           `pressed` as well, true while a button (`model.kind` "button") is
+ *           held down (OH-460)
  *   wires   `[{pad, part, terminal}]` — `part` is an index into `parts`
  *
  * Returns `{ok, note, parts, inputs, volts}` with one entry per part, in the
@@ -495,9 +504,7 @@ export function analyse(bench) {
   // pad the vendor labelled `GND`. **Three GND pads on an Uno are one net**,
   // which is what they are on the board.
   const wiring = nets();
-  const padState = new Map();
   for (const pad of bench.pads) {
-    padState.set(pad.name, pad.state);
     wiring.find(`pad:${pad.name}`);
   }
   for (const wire of bench.wires) {
@@ -509,7 +516,11 @@ export function analyse(bench) {
     wiring.join(far, terminalKey(wire.part, wire.terminal));
   }
   for (const [index, part] of bench.parts.entries()) {
-    for (const name of terminalsOf(part)) wiring.find(terminalKey(index, name));
+    const names = terminalsOf(part);
+    for (const name of names) wiring.find(terminalKey(index, name));
+    if (part.model?.kind === "button" && part.pressed) {
+      wiring.join(terminalKey(index, names[0]), terminalKey(index, names[1]));
+    }
   }
 
   const node = new Map();
@@ -598,6 +609,8 @@ export function analyse(bench) {
     // and blind every group they reach. What the bench states of it is read
     // after the solve, by `readDevices`.
     if (model?.kind === "i2c_device") continue;
+    // A button is a join or nothing, and the join is made above (OH-460).
+    if (model?.kind === "button") continue;
     const a = nodeOf(terminalKey(index, names[0]));
     const b = nodeOf(terminalKey(index, names[1]));
     // `assumed` on the element too, so that no input is read off a node a
@@ -644,12 +657,19 @@ export function analyse(bench) {
   // part with no model (OH-161).
   const drivenGroups = new Set();
   const blindGroups = new Set();
+  //: The nodes a pad this board cannot answer for is joined to, by a wire or
+  //: by a button held down (OH-460). Not one a rail holds: its voltage is known.
+  const blindNodes = new Set();
   for (const pad of bench.pads) {
     if (RAILS[pad.name] !== undefined) continue;
-    const group = grouped.group(nodeOf(`pad:${pad.name}`));
+    const where = nodeOf(`pad:${pad.name}`);
+    const group = grouped.group(where);
     if (group === null) continue;
     if (pad.state === "high" || pad.state === "low") drivenGroups.add(group);
-    if (pad.state === "unknown") blindGroups.add(group);
+    if (pad.state === "unknown") {
+      blindGroups.add(group);
+      blindNodes.add(where);
+    }
   }
   for (const element of elements) {
     if (!element.assumed) continue;
@@ -711,10 +731,10 @@ export function analyse(bench) {
         (wire.part === index && wire.terminal === name)
         || (wire.from?.part === index && wire.from?.terminal === name)));
     // A part touching a pad this repository cannot answer for is a part this
-    // repository cannot answer for. The same distinction every pad keeps.
-    const blind = bench.wires.some((wire) =>
-      wire.part === index && padState.get(wire.pad) === "unknown"
-      && RAILS[wire.pad] === undefined);
+    // repository cannot answer for. The same distinction every pad keeps. Not
+    // a button: whether it is down is known, whatever its pads read.
+    const blind = part.model?.kind !== "button" && names.some((name) =>
+      blindNodes.has(nodeOf(terminalKey(index, name))));
     if (blind) {
       entry.reason = "wired to a pad this board description cannot answer for";
       continue;
@@ -731,6 +751,17 @@ export function analyse(bench) {
       continue;
     }
     const model = part.model;
+    if (model?.kind === "button") {
+      // No current is claimed: the solve has none for a join.
+      entry.drive = "off";
+      const short = part.pressed
+        ? shortedAt(supply, bench.pads, nodeOf, nodeOf(terminalKey(index, names[0])))
+        : null;
+      entry.reason = !part.pressed
+        ? "up: its two terminals are apart until it is pressed in the picture"
+        : "held down: its two terminals are joined" + (short ? `, and ${short}` : "");
+      continue;
+    }
     // **A three-terminal part's number is its busiest leg** (OH-126): the
     // two halves carry different currents whenever the wiper is wired, and
     // the smaller one under-reports what the part is doing.
@@ -1066,6 +1097,24 @@ function driveOhms(supply, name, state) {
                           : (own?.sinkOhms ?? supply.sinkOhms);
 }
 
+/**
+ * Which pads on one node drive it to different voltages, in words, or null.
+ * `analyse` refuses two rails on a net before it solves, so one of these is a
+ * driven pin. On a typical supply its current is given no number and no limit
+ * is held against it, so this sentence is all a reader has (OH-460).
+ */
+function shortedAt(supply, pads, nodeOf, node) {
+  const held = new Map();
+  for (const pad of pads) {
+    if (nodeOf(`pad:${pad.name}`) !== node) continue;
+    const volts = RAILS[pad.name]
+      ?? { high: supply.volts, low: 0 }[pad.state];
+    if (volts !== undefined && !held.has(volts)) held.set(volts, pad.name);
+  }
+  return held.size > 1
+    ? `${[...held.values()].join(" and ")} are shorted together` : null;
+}
+
 /** The two names a part's wires may land on. */
 function terminalsOf(part) {
   return part.terminals ?? (part.model ? [part.model.from, part.model.to] : []);
diff --git a/webui/static/parts.js b/webui/static/parts.js
index 88051c38..95c52f14 100644
--- a/webui/static/parts.js
+++ b/webui/static/parts.js
@@ -23,9 +23,10 @@
 // OH-435 -- `circuit.js` solves what the bench puts on each input and
 // `board3d.js` posts it to the board (OH-444): a resistor from an input to
 // ground changes what its `digitalRead` sees. A SAMD21's `IN` is unmapped, so
-// a sketch that reads it stops there and nothing is posted. A part is still
-// only a consumer; the solve and the post are the parts of the page that
-// drive a pin.
+// a sketch that reads it stops there and nothing is posted. A push button is
+// the same (OH-460): `board3d.js` keeps whether it is held down, and the solve
+// joins its two terminals while it is. A part is still only a consumer; the
+// solve and the post are the parts of the page that drive a pin.
 //
 // ## The part is a real part
 //
```

**Note 2026-12-31:** Still waiting, per MOI's blocked sweep: it waits on OH-444 to be done, OH-161 to stop claiming webui/static/parts.js, OH-161 to stop claiming webui/static/circuit.js, OH-161 to stop claiming webui/static/board3d.js, OH-536 to stop claiming tests/webui/test_circuit.py, and nothing new on that has been written on the ticket since 2026-12-24. The sweep rechecks it on 2027-01-07; if that is not what blocks it, add a note saying what does.
