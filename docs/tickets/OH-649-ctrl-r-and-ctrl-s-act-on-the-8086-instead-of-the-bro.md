---
id: OH-649
title: Ctrl+R and Ctrl+S act on the 8086 instead of the browser
status: blocked
priority: P2
owner: worker/oh-649
created: '2026-12-25'
---

Found while fixing OH-647, and run in Chromium on 2026-12-25 on the page webui/emulator_server.py serves, with the 8086 loaded.

The `keydown` handler in `wire` in webui/static/emulator.js looks at the key and not at Ctrl, Alt or the Mac's Command. So Ctrl+R ran the 8086 to its end, asking for /api/run, and its default was prevented, so the page would not reload. Command+R and Ctrl+S had their default prevented too. With a board loaded the reload is still prevented after OH-647's patch, and nothing else happens.

F5 is the Run key on purpose and is not part of this.

The fix needs webui/static/emulator.js, which OH-503 claims since OH-536 gave it back on 2026-12-29, and goes in after OH-647, whose patch changes the same two lines. No claim is made here, because the claim check allows a file one open ticket.

Done when a test presses r and s with each of Ctrl, Alt and Command held, and finds that the 8086 was asked for nothing and the browser's own action was not prevented; that the bare keys still work; and that it fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-647's local branch, which waits for the same file.

## Milestones

- [x] 1. A test presses r and s with each of Ctrl, Alt and Command held, and finds that the 8086 was asked for nothing and the press's default was not prevented. It fails without the fix.
- [x] 2. A test finds that the bare r, s, F5 and F10 still run and step the 8086, and that their default is prevented.
- [x] 3. In a real Chromium on the served page, Ctrl+R reloads the page and the server gets no /api/run, and a bare r still runs the 8086. The first half fails without the fix.
- [x] 4. The whole of tests/webui passes over OH-647's patch and the ones under it, or fails only where that fails without this change.
- [x] 5. An opus reviewer who did not write it approves the change.

## The fix

The `keydown` handler in webui/static/emulator.js returns before it looks for its own keys when Ctrl, Alt or Command is held. So the 8086 is asked for nothing, nothing is prevented, and the browser does what it does with that key. Escape is looked at first, so it still ends a run whatever else is held, as before.

Two things follow from that:

- Ctrl+F5 reloads the page again, since F5 is one of the four keys.
- Over a loaded board Ctrl+R now reloads the page, and the board is lost, as with the browser's own button. A bare F5 there is still prevented (OH-647).

### What was checked

- tests/webui/test_refused_state_load.py, on a page for each of the two board Loads and Build: each of the four keys, with each of the three held, over a loaded board and with the 8086 back, asks the server for nothing, is not prevented and changes nothing on the page. The test of the bare keys now also checks that they are prevented. The new test fails without the fix.
- Seven single changes to the fix, each caught by a named test.
- Real key presses, sent by xdotool to a windowed Chromium, on the page webui/emulator_server.py serves, with the 8086 loaded. With the fix Ctrl+R reloaded the page and asked for no /api/run; bare s asked for /api/step and bare r for /api/run; Ctrl+S, Alt+R, Alt+S and Super+R were not prevented and asked for nothing. Without the fix Ctrl+R asked for /api/run and did not reload, and the others were prevented. Over a board this was run only against the test's fake page.
- The whole of tests/webui in the copy, over OH-647's patch and the eleven under it on master at 73a209c4, run in five parts: 1141 passed, 359 skipped, 9 expected failures, none failed. Nothing under webui, tests/webui or core changed on master since. check_deltas, check_banned_symbols, check_licenses, check_facts and check_board_claims pass. The three checks that need PICSimLab's source and checkall were not run.
- An opus reviewer who did not write it approved it, with its own Chromium run of the first version. After that Escape was moved above the check, which the reviewer read and approved too, and one comment it found untrue was taken out.
- OH-646's commit goes on over it without conflict, and so do OH-455's two commits from `oh-455-over-547`, OH-471's emulator.js part and OH-591's patch together. test_refused_state_load.py passes with each of the two sets.

### What it does not cover

- Shift+F5 runs the 8086 and Shift+F10 steps it, instead of the browser's reload and context menu: OH-655.

### To land it

1. These land first, in this order: OH-503, OH-694, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595, OH-596, OH-624, OH-626, OH-642 and OH-647; this patch sits on top of them. OH-694 only has to be in before OH-511: without its change to tests/webui/test_trace_seams.py, one test there fails from OH-511 on. OH-646 may go in before or after it.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; since 2026-12-29 OH-503 does, and each ticket of step 1 claims it in its turn), then `tickets.py set OH-649 --touch webui/static/emulator.js tests/webui/test_refused_state_load.py`.
3. Cherry-pick the last commit of the local branch `oh-649-owner`, f5f27e7f, or take the patch out of this file and `git apply --3way` it. That branch holds the twelve earlier patches too, on master at 73a209c4.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index caeb9d66..cb8bdc10 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -8,7 +8,8 @@
 # a board's pressed while the 8086's is out keeps them too (OH-624). An older
 # answer about the 8086 is not drawn over a newer one (OH-626), and an older
 # refusal is not reported over one, nor a newer refusal lost to an older answer
-# (OH-642). The Run and Step keys do only what their buttons would (OH-647).
+# (OH-642). The Run and Step keys do only what their buttons would (OH-647), and
+# with Ctrl, Alt or Command held they are the browser's (OH-649).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -56,6 +57,9 @@ GIVES_WAY = [["board-step"], ["board-go", "board-step"],
 #: The keys that press a button of the 8086's, and the button.
 KEYS = {"F10": "step", "s": "step", "F5": "run", "r": "run"}
 
+#: What makes a key the browser's when held with it: Ctrl, Alt and Command.
+MODIFIERS = ["ctrlKey", "altKey", "metaKey"]
+
 #: For each of `LOADS`, on a page of its own: press it with each of `UNPICKED`
 #: before the boards are listed; list them; press it with a load the server
 #: refuses, before anything is loaded; load the board
@@ -105,8 +109,9 @@ KEYS = {"F10": "step", "s": "step", "F5": "run", "r": "run"}
 #: and over a board.
 #:
 #: And with a board loaded, then with the 8086 back, its Run held between two
-#: bursts, and its program over, press each of `KEYS`. Prints what each asked the
-#: server for, and the panes before and after.
+#: bursts, and its program over, press each of `KEYS`. Over the board and with the
+#: 8086 back, press each with each of `MODIFIERS` held first. Prints what each
+#: asked the server for, and the panes before and after.
 PROBE = r"""
 import { register } from "node:module";
 import { pathToFileURL } from "node:url";
@@ -116,7 +121,7 @@ import vm from "node:vm";
 
 const [STATIC, HOOKS, CASE] = process.argv.slice(2);
 register(pathToFileURL(HOOKS).href, { data: { static: STATIC } });
-const { board, pins, button, route, says, unpicked, givesWay, keys } = JSON.parse(readFileSync(CASE, "utf-8"));
+const { board, pins, button, route, says, unpicked, givesWay, keys, modifiers } = JSON.parse(readFileSync(CASE, "utf-8"));
 
 const paint = () => new Proxy({}, {
   get: (_, name) => name === "measureText" ? () => ({ width: 0 }) : () => {},
@@ -702,18 +707,25 @@ const beforeRefusal = shown();
 overtaken.open("older refused");
 await quiet();
 after["8086 step refused after board"] = { before: beforeRefusal, after: shown() };
-const pressKey = async (when, key) => {
+const pressKey = async (when, key, modifier) => {
   const before = shown();
   const asked = fetched.length;
   let prevented = false;
   for (const hear of keydowns) {
-    hear({ key, target: element(), preventDefault() { prevented = true; } });
+    hear({ key, [modifier]: true, target: element(), preventDefault() { prevented = true; } });
   }
   await quiet();
-  after[`${key} ${when}`] = { before, after: shown(), prevented, fetched: fetched.slice(asked) };
+  after[`${modifier ? `${modifier} ` : ""}${key} ${when}`] =
+    { before, after: shown(), prevented, fetched: fetched.slice(asked) };
 };
 await press("again");
+const pressModified = async (when) => {
+  for (const modifier of modifiers) for (const key of keys) await pressKey(when, key, modifier);
+};
+await pressModified("over a board");
 for (const key of keys) await pressKey("over a board", key);
+await tap("load");
+await pressModified("with the 8086 back");
 for (const key of keys) {
   await tap("load");
   // A run's burst is held once one has been asked for, or it would never end.
@@ -756,7 +768,8 @@ def seen(tmp_path_factory):
                                     "route": route, "says": says,
                                     "unpicked": UNPICKED[button],
                                     "givesWay": GIVES_WAY,
-                                    "keys": list(KEYS)}), encoding="utf-8")
+                                    "keys": list(KEYS),
+                                    "modifiers": MODIFIERS}), encoding="utf-8")
         done = subprocess.run([node, str(script), str(STATIC), str(hooks), str(case)],
                               capture_output=True, text=True, check=False, timeout=120)
         assert done.returncode == 0, f"{button}: {done.stderr}"
@@ -1106,6 +1119,7 @@ def test_the_run_and_step_keys_work_once_the_8086_is_back(seen):
             assert f"/api/{pressed}" in told["fetched"], (button, key, told)
             assert told["after"]["count"] != told["before"]["count"], (button, key, told)
             assert told["after"]["detail"] == "", (button, key, told)
+            assert told["prevented"], (button, key, told)
             # Run has the 8086 running, and Step leaves it stopped.
             running = pressed == "run"
             assert told["after"]["toolbar"] == [False, running, not running], (button, key, told)
@@ -1119,3 +1133,14 @@ def test_a_key_does_nothing_where_its_button_is_off(seen):
             told = seen[button][name]
             assert told["fetched"] == [], (button, name, told)
             assert told["after"] == told["before"], (button, name, told)
+
+
+def test_a_key_held_with_ctrl_alt_or_command_is_the_browsers(seen):
+    """Before OH-649 Ctrl+R ran the 8086 to its end and the page did not reload."""
+    for button, *_ in LOADS:
+        for when in ("over a board", "with the 8086 back"):
+            for name in [f"{modifier} {key} {when}" for modifier in MODIFIERS for key in KEYS]:
+                told = seen[button][name]
+                assert not told["prevented"], (button, name, told)
+                assert told["fetched"] == [], (button, name, told)
+                assert told["after"] == told["before"], (button, name, told)
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index fc82aacb..ea036436 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -1566,11 +1566,13 @@ function wire() {
     // The step and run keys are for the emulator. Firing them while the
     // targets list is showing would advance a processor the reader cannot see.
     if (document.body.dataset.view !== "emulator") return;
+    if (event.key === "Escape") running = false;
+    // With one of these held it is the browser's: Ctrl+R reloads (OH-649).
+    if (event.ctrlKey || event.altKey || event.metaKey) return;
     // So a key presses its button, and `click` does nothing on a disabled one,
     // as Step and Run are while a board has the panes (OH-647).
     if (event.key === "F10" || event.key === "s") { event.preventDefault(); $("step").click(); }
     if (event.key === "F5" || event.key === "r") { event.preventDefault(); $("run").click(); }
-    if (event.key === "Escape") running = false;
   });
 }
 
```

**Note 2026-12-25:** Blocked on OH-536, which claims webui/static/emulator.js (lent by OH-161). The fix is written, tested and approved: local branch `oh-649-owner`, commit f5f27e7f, files webui/static/emulator.js and tests/webui/test_refused_state_load.py. It goes in after OH-647. Nothing is left to do here until that file is free; then follow "To land it".

**Note 2026-12-25:** Landing came back at claim check: the commit filing OH-655 was checked in one push with this ticket's own, under OH_TICKET=OH-649. A new ticket's file belongs to its own id, so OH-655's commit goes first, checked and pushed alone under OH_TICKET=OH-655, and this ticket's follows under its own.

**Note 2026-12-28:** Reopened by MOI's blocked sweep: it waits on a step MOI can take itself: Check and push OH-655's commit alone under OH_TICKET=OH-655, then check and push commit f5f27e7f under OH_TICKET=OH-649.

**Note 2026-12-29:** Blocked on OH-536, still in progress, which claims webui/static/emulator.js (lent by OH-161). The step the sweep named is not one a worker can take: OH-655's commit was already pushed alone (08af2ca7), and the claim check allows a file one open ticket, so f5f27e7f cannot go in while OH-536 holds that file. On 2026-12-29 no running session was named for OH-536 or OH-161, and master had nothing of OH-536's after 2026-12-25, so the owner may want to end OH-536 or have it give the file back; that frees this whole queue. Checked again the same day: f5f27e7f with the twelve patches under it merges into master at 5d673436 without conflict. tests/webui there: 1206 passed, 356 skipped, 9 expected failures and 1 failed, which is OH-694's, fails from OH-511's patch on and so without this change too, and passes with OH-694's patch. test_refused_state_load.py: 27 passed. check_deltas, check_banned_symbols, check_licenses, check_facts and check_board_claims pass. The Chromium run was not repeated. Nothing is left to do here until OH-536 is done or gives the file back; then follow "To land it": branch oh-649-owner, commit f5f27e7f, files webui/static/emulator.js and tests/webui/test_refused_state_load.py.

**Note 2026-12-29:** Blocked on OH-503, no longer on OH-536. OH-536 gave webui/static/emulator.js back today and OH-503, first of the queue for that file, claims it and is open. The landing order is OH-503, OH-694, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595, OH-596, OH-624, OH-626, OH-642, OH-647, then this ticket. OH-694 needs another file and may go in at any time before OH-511; a worker has it. OH-503 being done does not free this ticket: the file then goes to OH-511, and so on down the list, one open ticket at a time. So while any of them is not done, set this blocked on the first that is not. Once OH-647 is done, follow "To land it" from step 2: branch oh-649-owner, commit f5f27e7f, files webui/static/emulator.js and tests/webui/test_refused_state_load.py.
