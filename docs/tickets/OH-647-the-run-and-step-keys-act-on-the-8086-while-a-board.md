---
id: OH-647
title: The Run and Step keys act on the 8086 while a board is loaded
status: blocked
priority: P2
owner: worker/oh-647
created: '2026-12-25'
---

Raised by OH-642's reviewer by reading, and then run on 2026-12-25 in a scratch copy of the probe of tests/webui/test_refused_state_load.py, which runs the page's own webui/static/emulator.js against a fake server, over OH-642's patch.

A loaded board takes the panes, and `showMachine` disables the 8086's Step, Run, Stop, Reset and Address (OH-137). The keys F5 and r, and F10 and s, do not ask whose panes they are: the `keydown` handler in `wire` checks only the view and that no text box has the focus. With a board loaded, calling what F5 calls, `runContinuously`, ran a burst on the 8086 nobody sees and wrote "Cannot read properties of null (reading 'status')" on the board's detail line. The key press itself was not sent, as the probe's page has no key events. By reading, F10 and s step the unseen 8086 without a word.

A comment in `refresh` says `runContinuously` never dereferences the null it returns; that holds only while the keys cannot start a run over a board.

The keys should do nothing where their buttons are disabled. The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-642. No claim is made here, because the claim check allows a file one open ticket.

Done when a test loads a board, presses F5, r, F10 and s, and finds that the 8086 was asked for nothing and the detail line is as it was, that the keys still work once the 8086 has the panes back, and fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-642's local branch oh-642-owner (d98574aa), which waits for the same file.

## Milestones

- [x] 1. A test loads a board, presses F5, r, F10 and s, and finds that the 8086 was asked for nothing and the detail line is as it was. It fails without the fix.
- [x] 2. A test finds that each of the four keys still does what its button does once the 8086 has the panes back.
- [x] 3. The same keys, pressed in a real Chromium on the served page, ask the 8086 for nothing over a loaded board, and run and step it otherwise.
- [x] 4. The whole of tests/webui passes over OH-642's eleven patches on current master, or fails only where that fails without this change.
- [x] 5. An opus reviewer who did not write it approves the change.

## The fix

In the `keydown` handler in webui/static/emulator.js, F10 and s press the Step button and F5 and r press Run, through the button's own `click()`. `click()` does nothing on a disabled button, and `showMachine` and `renderStatus` already disable both where they mean nothing. So nothing new decides whose panes they are, and a key can do nothing its button cannot.

Two things follow from that:

- Run's keys do nothing while the 8086 runs, and none of the four does anything once it has halted, as their buttons do not.
- F5 over a board still does not reload the page, as before: a reload would lose the board.

The comment in `refresh` that says `runContinuously` never dereferences its null now holds for the keys too.

### What was checked

- Three tests in tests/webui/test_refused_state_load.py, on a page for each of the two board Loads and Build: over a loaded board each of the four keys asks the server for nothing and changes nothing on the page; with the 8086 back each does what its button does; and where a button is off, its key does nothing. The first and the last fail without the fix.
- Eight single changes to the fix, each caught.
- Chromium on the page webui/emulator_server.py serves, with an Uno and tests/avr/blink/blink.bin. With the fix the four keys over the board sent nothing, the detail line stayed empty and the 8086's step count did not move; before the board and after the 8086 was loaded again F5 and r ran it and F10 and s stepped it. Without the fix, F5 and r over the board asked for /api/run and wrote "Cannot read properties of null (reading 'status')", and F10 and s asked for /api/step without a word.
- The whole of tests/webui in the copy, over OH-642's eleven patches on master at 73a209c4, run in four parts: 1146 passed, 353 skipped, 9 expected failures, none failed. Nothing under webui or tests/webui changed on master since. check_deltas, check_banned_symbols, check_licenses, check_facts and check_board_claims pass. The three checks that need PICSimLab's source and checkall were not run.
- An opus reviewer who did not write it approved it, with its own Chromium run.
- OH-455's two commits from `oh-455-over-547`, OH-471's emulator.js part and OH-591's patch go on over it without conflict, and test_refused_state_load.py and test_editor.py pass with all three. test_board_reset.py was not run there.

### What it does not cover

- Ctrl+R, Ctrl+S and the same with Alt or Cmd reach the same handler, so they act on the 8086 instead of the browser, or are swallowed: OH-649.
- A refused Reset says nothing: OH-646.
- When the connection is lost during a run, Run stays disabled, and now F5 and r with it: OH-651.
- Two presses before the first redraw start two run loops, as before: OH-652.

### To land it

1. Land OH-503, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595, OH-596, OH-624, OH-626 and OH-642, in that order; this patch sits on top of them.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-25 OH-536 does, lent by OH-161), then `tickets.py set OH-647 --touch webui/static/emulator.js tests/webui/test_refused_state_load.py`.
3. Cherry-pick the last commit of the local branch `oh-647-owner`, 63a84336, or take the patch out of this file and `git apply --3way` it. That branch holds the eleven earlier patches too, on master at 73a209c4.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index f5edc15c..caeb9d66 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -8,7 +8,7 @@
 # a board's pressed while the 8086's is out keeps them too (OH-624). An older
 # answer about the 8086 is not drawn over a newer one (OH-626), and an older
 # refusal is not reported over one, nor a newer refusal lost to an older answer
-# (OH-642).
+# (OH-642). The Run and Step keys do only what their buttons would (OH-647).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -53,6 +53,9 @@ UNPICKED = {"board-load": [[NO_BOARD, {"board-pick": ""}],
 GIVES_WAY = [["board-step"], ["board-go", "board-step"],
              ["board-go", "board-go", "board-step"], ["load"]]
 
+#: The keys that press a button of the 8086's, and the button.
+KEYS = {"F10": "step", "s": "step", "F5": "run", "r": "run"}
+
 #: For each of `LOADS`, on a page of its own: press it with each of `UNPICKED`
 #: before the boards are listed; list them; press it with a load the server
 #: refuses, before anything is loaded; load the board
@@ -100,6 +103,10 @@ GIVES_WAY = [["board-step"], ["board-go", "board-step"],
 #: hold a Run's state, type an address, let it go, and let the run end. And with
 #: the held state refused instead of let go: over a newer one, over nothing newer,
 #: and over a board.
+#:
+#: And with a board loaded, then with the 8086 back, its Run held between two
+#: bursts, and its program over, press each of `KEYS`. Prints what each asked the
+#: server for, and the panes before and after.
 PROBE = r"""
 import { register } from "node:module";
 import { pathToFileURL } from "node:url";
@@ -109,7 +116,7 @@ import vm from "node:vm";
 
 const [STATIC, HOOKS, CASE] = process.argv.slice(2);
 register(pathToFileURL(HOOKS).href, { data: { static: STATIC } });
-const { board, pins, button, route, says, unpicked, givesWay } = JSON.parse(readFileSync(CASE, "utf-8"));
+const { board, pins, button, route, says, unpicked, givesWay, keys } = JSON.parse(readFileSync(CASE, "utf-8"));
 
 const paint = () => new Proxy({}, {
   get: (_, name) => name === "measureText" ? () => ({ width: 0 }) : () => {},
@@ -122,15 +129,20 @@ const element = () => {
     addEventListener(name, handler) { handlers[name] = handler; },
     append(...added) { this.children.push(...added); },
     replaceChildren(...added) { this.children = added; },
+    // As a browser has it: a disabled button hears nothing.
+    click() { if (!this.disabled) handlers.click?.(); },
     scrollIntoView() {}, getContext: paint };
 };
 const text = (node) => node.children
   ? node.textContent + node.children.map(text).join("") : String(node);
 const found = {};
+const keydowns = [];
 const $ = (id) => (found[id] ??= element());
 globalThis.document = {
   getElementById: $, createElement: element, createDocumentFragment: element, body: element(),
-  documentElement: element(), addEventListener() {} };
+  documentElement: element(),
+  addEventListener(name, handler) { if (name === "keydown") keydowns.push(handler); } };
+document.body.dataset.view = "emulator";
 globalThis.window = { addEventListener() {}, matchMedia: () => ({ matches: false }) };
 
 let session = 0;
@@ -181,7 +193,10 @@ const state = () => ({ board, chip: "c6", status: "running", detail: "", retired
                 listing: { present: false, note: `listing ${session}` } });
 const says200 = (body) => ({ ok: true, status: 200, json: async () => structuredClone(body) });
 const says400 = (error) => ({ ok: false, status: 400, json: async () => ({ error }) });
+/** Every address asked for, in turn. */
+const fetched = [];
 globalThis.fetch = async (url, options = {}) => {
+  fetched.push(url);
   if (url === "/models/index.json") return says200({ boards: {} });
   if (url === "/api/board/drive") {
     if (!session) return says400("nothing loaded");
@@ -687,6 +702,36 @@ const beforeRefusal = shown();
 overtaken.open("older refused");
 await quiet();
 after["8086 step refused after board"] = { before: beforeRefusal, after: shown() };
+const pressKey = async (when, key) => {
+  const before = shown();
+  const asked = fetched.length;
+  let prevented = false;
+  for (const hear of keydowns) {
+    hear({ key, target: element(), preventDefault() { prevented = true; } });
+  }
+  await quiet();
+  after[`${key} ${when}`] = { before, after: shown(), prevented, fetched: fetched.slice(asked) };
+};
+await press("again");
+for (const key of keys) await pressKey("over a board", key);
+for (const key of keys) {
+  await tap("load");
+  // A run's burst is held once one has been asked for, or it would never end.
+  const drawn = askedAt.length;
+  const held = gate();
+  const bursts = until(() => askedAt.length > drawn).then(
+    () => { sampleStateHeld = held; }, () => {});     // a deaf key is told below
+  await pressKey("with the 8086 back", key);
+  await bursts;
+  sampleStateHeld = null;
+  if ($("run").disabled) for (const again of ["F5", "r"]) await pressKey(`behind ${key}`, again);
+  sampleOver = true;
+  held.open();
+  await quiet();
+  await tap("load");
+  for (const again of keys) await pressKey("once halted", again);
+  sampleOver = false;
+}
 console.log(JSON.stringify(after));
 """
 
@@ -710,7 +755,8 @@ def seen(tmp_path_factory):
         case.write_text(json.dumps({"board": BOARD, "pins": pins, "button": button,
                                     "route": route, "says": says,
                                     "unpicked": UNPICKED[button],
-                                    "givesWay": GIVES_WAY}), encoding="utf-8")
+                                    "givesWay": GIVES_WAY,
+                                    "keys": list(KEYS)}), encoding="utf-8")
         done = subprocess.run([node, str(script), str(STATIC), str(hooks), str(case)],
                               capture_output=True, text=True, check=False, timeout=120)
         assert done.returncode == 0, f"{button}: {done.stderr}"
@@ -1039,3 +1085,37 @@ def test_an_8086_refusal_with_nothing_newer_drawn_is_reported(seen):
         ended = seen[button]["8086 run refused after nothing"]
         assert ended["detail"] == "older refused", (button, ended)
         assert ended["toolbar"] == [False, False, True], (button, ended)
+
+
+def test_the_run_and_step_keys_do_nothing_over_a_board(seen):
+    """Before OH-647 they ran and stepped the 8086 nobody sees, and Run wrote an
+    error on the board's detail line."""
+    for button, *_ in LOADS:
+        for key in KEYS:
+            told = seen[button][f"{key} over a board"]
+            assert told["fetched"] == [], (button, key, told)
+            assert told["after"] == told["before"], (button, key, told)
+            # Nor is F5 the browser's reload, which would lose the board.
+            assert told["prevented"], (button, key, told)
+
+
+def test_the_run_and_step_keys_work_once_the_8086_is_back(seen):
+    for button, *_ in LOADS:
+        for key, pressed in KEYS.items():
+            told = seen[button][f"{key} with the 8086 back"]
+            assert f"/api/{pressed}" in told["fetched"], (button, key, told)
+            assert told["after"]["count"] != told["before"]["count"], (button, key, told)
+            assert told["after"]["detail"] == "", (button, key, told)
+            # Run has the 8086 running, and Step leaves it stopped.
+            running = pressed == "run"
+            assert told["after"]["toolbar"] == [False, running, not running], (button, key, told)
+
+
+def test_a_key_does_nothing_where_its_button_is_off(seen):
+    """Run is off while the 8086 runs, and both are once its program is over."""
+    for button, *_ in LOADS:
+        for name in [*(f"{key} behind {first}" for first in ("F5", "r") for key in ("F5", "r")),
+                     *(f"{key} once halted" for key in KEYS)]:
+            told = seen[button][name]
+            assert told["fetched"] == [], (button, name, told)
+            assert told["after"] == told["before"], (button, name, told)
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index 485f1ea7..fc82aacb 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -1566,8 +1566,10 @@ function wire() {
     // The step and run keys are for the emulator. Firing them while the
     // targets list is showing would advance a processor the reader cannot see.
     if (document.body.dataset.view !== "emulator") return;
-    if (event.key === "F10" || event.key === "s") { event.preventDefault(); stepOnce().catch(report); }
-    if (event.key === "F5" || event.key === "r") { event.preventDefault(); runContinuously().catch(report); }
+    // So a key presses its button, and `click` does nothing on a disabled one,
+    // as Step and Run are while a board has the panes (OH-647).
+    if (event.key === "F10" || event.key === "s") { event.preventDefault(); $("step").click(); }
+    if (event.key === "F5" || event.key === "r") { event.preventDefault(); $("run").click(); }
     if (event.key === "Escape") running = false;
   });
 }
```

**Note 2026-12-25:** Blocked on OH-536, which claims webui/static/emulator.js (lent by OH-161). The fix is written, tested and approved: local branch `oh-647-owner`, commit 63a84336, files webui/static/emulator.js and tests/webui/test_refused_state_load.py. It goes in after OH-642. Nothing is left to do here until that file is free; then follow "To land it".

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-642 to be done, OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-642 to be done, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
