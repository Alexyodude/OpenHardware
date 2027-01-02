---
id: OH-659
title: The 8086's Load after a refused list of programs writes a JavaScript error
status: blocked
priority: P2
owner: worker/oh-659
created: '2026-12-25'
---

Found by OH-650's reviewer in Chromium on 2026-12-25, with /api/samples refused by Playwright. It is older than OH-650, and it is not OH-653, which is about where an 8086 button's refusal is written.

Where the page's own /api/samples is refused, the list of programs stays empty, and the 8086's Load then writes "Cannot read properties of undefined (reading 'hex')" on the detail line. `loadSelected` in webui/static/emulator.js reads the picked sample without asking whether there is one.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-650. No claim is made here, because the claim check allows a file one open ticket.

Done when a test has /api/samples refused, presses the 8086's Load, and finds a message that says the programs could not be listed, or finds them listed again and the first one loaded; and fails without the fix.

**Note 2026-12-25:** Skipped by batch-oh-658 and set back open, P2: the fix needs webui/static/emulator.js, which in-progress OH-536 claims (checked with tickets.py owner). Nothing is written for it. On master, loadSelected still reads the picked sample without asking whether there is one; it goes in after OH-650, as the body says.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-650's local branch, which waits for the same file.

## Milestones

- [x] 1. A test has /api/samples refused, presses the 8086's Load, and finds a detail line that says the programs could not be listed. It fails without the fix.
- [x] 2. A test lets /api/samples answer at the next Load, and finds the programs listed and the first one loaded. It fails without the fix.
- [x] 3. In a real Chromium on the served page, both hold with the fix, and without it Load writes the JavaScript error.
- [x] 4. The whole of tests/webui passes over OH-650's patch and the ones under it, or fails only where that fails without this change.
- [x] 5. An opus reviewer who did not write it approves the change.

## The fix

Load now asks for the list again where there is none. If that is refused too, the detail line says "The programs could not be listed (REASON). Press Load to try again.", with the server's own reason in the brackets. If it is answered, the picker fills and the first program loads.

`fillSamples` in webui/static/emulator.js keeps its one request, so a Load pressed while the page's own is still out waits for that one. A refused request is forgotten, so the next Load asks again. `loadSelected` waits for the list only after `pressed8086`: the other way round, the press would wait on itself. It asks only where `SAMPLES` is empty, because tests/webui/test_refused_state_load.py fills `SAMPLES` itself while it holds /api/samples. The picked program is still the one that was picked when Load was pressed.

### What was checked

All on 2026-12-26, on the local branch `oh-659-owner`, over OH-650's cfe6bdc1.

- tests/webui/test_sample_list.py: five tests, all passing. Without the fix three of them fail; the first then finds the ticket's JavaScript error. The other two guard what OH-650 already did: no second list, and the program picked at the press.
- Six changes to the fix, each made alone, are each caught by at least one of the five: never forgetting a refusal, always asking again, not waiting for the list, reading the pick after the wait, always loading the first, and swapping the two waits.
- The whole of tests/webui passes, run in five parts.
- In a real Chromium on the page emulator_server.py serves, with Playwright refusing /api/samples: Load writes the message above, and once the route answers, the next Load lists six programs and loads the first, and Step works. Without the fix Load writes "Cannot read properties of undefined (reading 'hex')" both times and lists nothing.
- An opus reviewer who did not write it asked for changes on the first version, which broke three tests in test_refused_state_load.py, and approved this one.

### What it does not cover

- Load pressed while the page's own list is still out: the program is loaded twice, by that press and by the page's first load. A Step pressed between the two is undone. That takes about one request's time, and before this fix such a Load failed.
- The static build, where the Python runtime failed to start: every request is refused until the page is reloaded, so "Press Load to try again" does not help there. The reason in the brackets is still the right one.
- An answer of 200 with no `samples` in it would bring a JavaScript error back at the next Load. The server always sends them.

### To land it

1. Land the patches this one sits on, in the order OH-653's ticket gives, up to and including OH-650.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-26 OH-536 does, lent by OH-161), then `tickets.py set OH-659 --touch webui/static/emulator.js tests/webui/test_sample_list.py`.
3. Cherry-pick the last commit of the local branch `oh-659-owner`, 48d2fa1e, or take the patch out of this file and `git apply --3way` it. That branch holds the earlier patches too, on master at 73a209c4.
4. The other waiting patches may go in before or after this one. Each of these was put on over it, and test_sample_list.py and test_refused_state_load.py pass with it: OH-652, OH-653, OH-655 (`oh-655-over-650`), OH-656 and OH-657 (each with OH-652 under it), OH-658 with OH-656 and with OH-653, and OH-455 (its two commits on `oh-455-over-547`). OH-651 conflicts only in the opening comment of test_refused_state_load.py: keep both sentences. OH-471's part of emulator.js and OH-591's patch apply without conflict.
5. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_sample_list.py b/tests/webui/test_sample_list.py
new file mode 100644
index 00000000..5309a1ea
--- /dev/null
+++ b/tests/webui/test_sample_list.py
@@ -0,0 +1,154 @@
+# OpenHardware — the 8086's Load lists the programs where they are not (OH-659).
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+#
+# The page asks for the 8086's programs once, as it opens. Where that is refused,
+# or still out, the picker is empty and Load has no program to send. These run the
+# page's own `emulator.js` under node, against a server of a few lines, and press
+# its Load.
+
+import json
+import pathlib
+import shutil
+import subprocess
+
+import pytest
+
+SCRIPT = (pathlib.Path(__file__).resolve().parents[2]
+          / "webui" / "static" / "emulator.js")
+
+REFUSED = "The programs could not be listed (no list). Press Load to try again."
+
+#: Opens the page with its list of programs held, makes each move given, and
+#: prints after each the detail line, the programs in the picker, the ones loaded
+#: so far and how often the list has been asked for. A move is "load" to press
+#: Load, "answer" or "refuse" for the list held, a number to pick a program, "step"
+#: to press Step or "stepped" to answer it.
+PROBE = r"""
+import { readFileSync } from "node:fs";
+import vm from "node:vm";
+
+const [SCRIPT, MOVES] = process.argv.slice(2);
+
+const element = () => {
+  const handlers = {};
+  return {
+    textContent: "", children: [], value: "", dataset: {}, handlers,
+    classList: { add() {} },
+    addEventListener(name, handler) { handlers[name] = handler; },
+    append(...added) { this.children.push(...added); },
+    replaceChildren(...added) { this.children = added; } };
+};
+const found = {};
+const $ = (id) => (found[id] ??= element());
+// As a browser has it: a list put in anew has its first entry picked.
+$("sample").replaceChildren = function (...added) {
+  this.children = added;
+  this.value = added[0].value;
+};
+
+const registers = Object.fromEntries(
+  ["ax", "bx", "cx", "dx", "si", "di", "bp", "sp", "cs", "ds", "es", "ss",
+   "ip", "flags"].map((name) => [name, 0]));
+const says = (status, body) => ({ ok: status === 200, status, json: async () => body });
+const lists = [];
+let asked = 0;
+const loaded = [];
+let stepped;
+const routes = {
+  "/api/samples": () => {
+    asked += 1;
+    return new Promise((answer) => lists.push(answer));
+  },
+  "/api/load": (body) => { loaded.push(body.hex); return says(200, {}); },
+  "/api/step": () => new Promise((answer) => { stepped = answer; }),
+  "/api/state": () => says(200, { status: "running", steps: 0, detail: "",
+    registers, flags: {}, disassembly: [], memory: { address: 512, bytes: [] } }),
+  "/api/targets": () => says(200, { targets: [] }),
+  "/api/boards": () => says(200, { boards: [], waiting: [] }),
+};
+
+vm.runInNewContext(readFileSync(SCRIPT, "utf-8"), {
+  document: { getElementById: $, createElement: element,
+              createDocumentFragment: element, documentElement: element(),
+              addEventListener() {} },
+  window: { matchMedia: () => ({ matches: false }) },
+  fetch: async (url, options = {}) => {
+    const route = routes[url.split("?")[0]];
+    return route ? route(options.body && JSON.parse(options.body)) : says(404, {});
+  },
+});
+
+const quiet = async () => {
+  for (let i = 0; i < 9; i++) await new Promise((resolve) => setImmediate(resolve));
+};
+const programs = { samples: ["first", "second"].map(
+  (name) => ({ name, hex: `${name}'s`, watch: 512, listing: [] })) };
+const moves = {
+  load: () => { $("load").handlers.click(); },
+  step: () => { $("step").handlers.click(); },
+  stepped: () => stepped(says(200, {})),
+  answer: () => lists.shift()?.(says(200, programs)),
+  refuse: () => lists.shift()?.(says(400, { error: "no list" })),
+};
+
+await quiet();
+const seen = [];
+for (const move of JSON.parse(MOVES)) {
+  if (move in moves) moves[move]();
+  else $("sample").value = move;
+  await quiet();
+  seen.push({ detail: $("detail").textContent, loaded: [...loaded], asked,
+              listed: $("sample").children.map((option) => option.textContent) });
+}
+console.log(JSON.stringify(seen));
+"""
+
+
+def play(tmp_path, *moves: str) -> list[dict]:
+    """What `PROBE` prints for each move."""
+    node = shutil.which("node")
+    if node is None:
+        pytest.skip("no node on PATH; the picker is filled by the page's own JS")
+    probe = tmp_path / "probe.mjs"
+    probe.write_text(PROBE, encoding="utf-8")
+    done = subprocess.run([node, str(probe), str(SCRIPT), json.dumps(moves)],
+                          check=False, capture_output=True, text=True, timeout=60)
+    assert done.returncode == 0, done.stderr
+    return json.loads(done.stdout)
+
+
+def test_a_load_with_the_list_refused_says_so(tmp_path):
+    """Before OH-659 it said "Cannot read properties of undefined (reading 'hex')",
+    and never asked for the list again."""
+    opened, pressed, refused = play(tmp_path, "refuse", "load", "refuse")
+    assert opened == {"detail": REFUSED, "loaded": [], "asked": 1, "listed": []}
+    assert pressed["asked"] == 2
+    assert refused == {"detail": REFUSED, "loaded": [], "asked": 2, "listed": []}
+
+
+def test_a_load_lists_the_programs_again_and_loads_the_first(tmp_path):
+    *_, seen = play(tmp_path, "refuse", "load", "refuse", "load", "answer")
+    assert seen == {"detail": "", "loaded": ["first's"], "asked": 3,
+                    "listed": ["first", "second"]}
+
+
+def test_a_load_pressed_while_the_list_is_out_waits_for_it(tmp_path):
+    pressed, answered = play(tmp_path, "load", "answer")
+    assert (pressed["detail"], pressed["asked"]) == ("", 1)
+    # Load's own, and the page's first load.
+    assert answered == {"detail": "", "loaded": ["first's"] * 2, "asked": 1,
+                        "listed": ["first", "second"]}
+
+
+def test_a_picked_program_is_loaded_with_no_second_list(tmp_path):
+    *_, seen = play(tmp_path, "answer", "1", "load")
+    assert seen == {"detail": "", "loaded": ["first's", "second's"], "asked": 1,
+                    "listed": ["first", "second"]}
+
+
+def test_a_load_takes_the_program_picked_when_it_was_pressed(tmp_path):
+    *_, held, _, seen = play(tmp_path, "answer", "1", "step", "load", "0", "stepped")
+    assert held["loaded"] == ["first's"]
+    assert (seen["detail"], seen["loaded"]) == ("", ["first's", "second's"])
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index ce719753..0e8458eb 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -1433,7 +1433,22 @@ function renderBoardConsole(uart) {
 
 // --- wiring -------------------------------------------------------------------
 
-async function fillSamples() {
+/** The programs, asked for once. One request, so a Load pressed while the page's
+ *  own is out waits for that one, and no second answer puts the picker back to the
+ *  first under a choice. A refused one is forgotten, so the next Load asks again
+ *  (OH-659). */
+let listed = null;
+
+function fillSamples() {
+  listed ??= listSamples().catch((error) => {
+    listed = null;
+    throw new Error(`The programs could not be listed (${error.message}). `
+      + "Press Load to try again.");
+  });
+  return listed;
+}
+
+async function listSamples() {
   SAMPLES = (await api("/api/samples")).samples;
   const select = $("sample");
   select.replaceChildren(...SAMPLES.map((sample, index) => {
@@ -1451,9 +1466,11 @@ async function fillSamples() {
  *  and has loaded (OH-624). The page's own first load, which nobody pressed, is
  *  before them all. */
 async function loadSelected(press = 0) {
-  const sample = SAMPLES[Number($("sample").value)];
+  const picked = Number($("sample").value);  // 0, the first, while none is listed
   running = false;
   await pressed8086;
+  if (!SAMPLES.length) await fillSamples();
+  const sample = SAMPLES[picked];
   // No origin: the server decides, and it puts programs clear of the
   // interrupt vector table. Naming one here overrode that -- and did it
   // with the very address the server had just been corrected away from.
```

**Note 2026-12-26:** Blocked on OH-536, which claims webui/static/emulator.js (lent by OH-161). The fix is written, tested and approved: local branch `oh-659-owner`, commit 48d2fa1e, files webui/static/emulator.js and tests/webui/test_sample_list.py. It goes in after OH-650. Nothing is left to do here until that file is free; then follow "To land it".

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-650 to be done, OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-650 to be done, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
