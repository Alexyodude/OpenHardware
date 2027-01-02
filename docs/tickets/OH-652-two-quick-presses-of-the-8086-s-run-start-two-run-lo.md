---
id: OH-652
title: Two quick presses of the 8086's Run start two run loops
status: blocked
priority: P2
owner: worker/oh-652
created: '2026-12-25'
---

Found by OH-647's reviewer by reading, and then run on 2026-12-25 in a scratch copy of the probe of tests/webui/test_refused_state_load.py, over OH-647's patch.

Run is disabled only by `renderStatus`, at the first redraw after the first burst has been answered. Pressed twice before that, by a double click or by F5 or r twice, it starts `runContinuously` in webui/static/emulator.js twice. In the probe, two presses at once asked for /api/run twice, and both loops went on asking after the first redraw. So the 8086 gets two bursts for each redraw, and the first loop to end clears `running` for the other.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-647. No claim is made here, because the claim check allows a file one open ticket.

Done when a test presses Run twice before the first burst is answered, and finds one loop asking for /api/run; that Run can be pressed again once that run has ended; and that it fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by batch-oh-652 and set back open, P2: the fix needs webui/static/emulator.js, which in-progress OH-536 claims (checked with tickets.py owner). Nothing is written for it. It waits for that claim, and goes in after OH-647.

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-649's local branch, which holds OH-647's patch and waits for the same file.

## Milestones

- [x] 1. A test presses Run twice before the first burst is answered, and finds one loop asking for /api/run. It fails without the fix.
- [x] 2. A test finds that Run can be pressed again once that run has ended.
- [x] 3. A test ends a run while its burst is out, presses Run again, and finds that the old loop asks for nothing more and does not end the new one. It fails without the fix.
- [x] 4. In a real Chromium on the served page, a double click on Run asks for one burst at a time, and two without the fix.
- [x] 5. The whole of tests/webui passes over the patches under this one, or fails only where that fails without this change.
- [x] 6. An opus reviewer who did not write it approves the change.

## The fix

`runContinuously` in webui/static/emulator.js now returns at once if a run is going, so a second press starts nothing. Each run also takes a number, and its loop goes on only while its number is the last. So a run that was ended, and followed by a new one before it had noticed, asks for nothing more and leaves the new run's `running` and redraws alone.

Two things follow from that:

- A run ended between two bursts, while it waits for the frame, asks for no more. It used to ask for one burst more, even after Reset.
- Disabling Run at the press was not enough: it does not cover Run, Escape, Run, and with the connection lost the button would stay off (OH-651).

### What was checked

- tests/webui/test_run_loops.py, new, plays the page's own script under node with each burst held until it is let go. Its four tests press Run by the button, F5 and r. All four fail on the script without the fix.
- Nine single changes to the fix, each caught by at least one of the four.
- Chromium, on the page webui/emulator_server.py serves, with an endless program and each burst's answer held back 150 ms: for a double click on Run, F5 twice, and Run, Reset, Run, at most one burst was out at a time with the fix, and two without it. Stop ended the run and Run started it again.
- The whole of tests/webui in the copy, over the thirteen patches under this one on master at 9a31cb08: 1147 passed, 359 skipped, 9 expected failures, none failed; after that run only a comment changed. check_deltas, check_banned_symbols, check_licenses, check_facts and check_board_claims pass. The three checks that need PICSimLab's source and checkall were not run.
- The commit goes on over OH-650's (local branch `oh-650-owner`, cfe6bdc1) without conflict: the whole of tests/webui gives 1148 passed, 359 skipped, 9 expected failures, none failed. There Run, Load, Run and Run, Reset, Run within one burst, which OH-650 alone leaves with two loops, settle to one. The Chromium run was the same over 976933da, that branch's commit before.
- OH-646's commit, OH-455's two commits from `oh-455-over-547`, OH-471's emulator.js part and OH-591's patch go on over it without conflict, all together, and test_run_loops.py passes there.
- An opus reviewer who did not write it approved it, and approved it again after the tests were changed to hold over OH-650 too.

### What it does not cover

- With the connection lost during a run, Run stays off: OH-651.
- A new run can mark registers against the last run's or Reset's snapshot: OH-656.
- An ended run's late answer clears the next run's error: OH-657.
- No test here ends a run by the program halting. Those conditions in the loop are older than this fix and unchanged.

### To land it

1. Land OH-503, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595, OH-596, OH-624, OH-626, OH-642, OH-647 and OH-649, in that order; this patch sits on top of them. OH-646 and OH-650 may go in before or after it.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-25 OH-536 does, lent by OH-161), then `tickets.py set OH-652 --touch webui/static/emulator.js tests/webui/test_run_loops.py`.
3. Cherry-pick the last commit of the local branch `oh-652-owner`, 62b5bc46, or take the patch out of this file and `git apply --3way` it. That branch holds the thirteen earlier patches too.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_run_loops.py b/tests/webui/test_run_loops.py
new file mode 100644
index 00000000..f9382966
--- /dev/null
+++ b/tests/webui/test_run_loops.py
@@ -0,0 +1,166 @@
+# OpenHardware — however the 8086's Run is pressed, one loop runs it (OH-652).
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+#
+# The page runs the 8086 in bursts, each asked for once the last is answered
+# and drawn. Two loops would give it two bursts for each frame, and the first
+# to end would stop the other. These run the page's own `emulator.js` under
+# node, against a server of a few lines that holds each burst until it is let
+# go, and count the bursts that are out.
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
+#: The ways to press Run: the button, and its two keys.
+PRESSES = ["click", "F5", "r"]
+
+#: The ways to end a run whose first burst is out. Stop is off until that is drawn.
+ENDS = ["Escape", "reset"]
+
+#: Plays one case and prints, after each move of it, how many bursts are out,
+#: whether the page says a run is going, and the registers marked as moved. A
+#: move is a way to press Run, a button's id, a key, "address" for the memory
+#: panel's, whose change redraws the page, or "answer" or "refuse" for the burst
+#: that has been out longest. "hold" keeps the frames the page asks for from
+#: coming, and "frame" lets them come again.
+PROBE = r"""
+import { readFileSync } from "node:fs";
+import vm from "node:vm";
+
+const [SCRIPT, MOVES] = process.argv.slice(2);
+
+const element = () => {
+  const handlers = {};
+  const classes = [];
+  return {
+    textContent: "", children: [], value: "", dataset: {}, handlers, classes,
+    classList: { add: (name) => classes.push(name) },
+    addEventListener(name, handler) { handlers[name] = handler; },
+    append(...added) { this.children.push(...added); },
+    replaceChildren(...added) { this.children = added; },
+    // As a browser has it: a disabled button hears nothing.
+    click() { if (!this.disabled) handlers.click(); } };
+};
+const found = {};
+const $ = (id) => (found[id] ??= element());
+const body = element();
+body.dataset.view = "emulator";
+let keydown;
+
+const registers = Object.fromEntries(
+  ["ax", "bx", "cx", "dx", "si", "di", "bp", "sp", "cs", "ds", "es", "ss",
+   "ip", "flags"].map((name) => [name, 0]));
+const out = [];
+let held = null;
+const routes = {
+  "/api/samples": () => ({ samples: [
+    { name: "a sample", hex: "40", watch: 512, listing: [] }] }),
+  "/api/load": () => ({}),
+  "/api/reset": () => ({}),
+  "/api/run": () => new Promise((answer, refuse) => out.push({
+    answer() { registers.ax += 1; answer({ steps: 20000 }); }, refuse })),
+  "/api/state": () => ({ status: "running", steps: 0, detail: "",
+    registers: { ...registers }, flags: {}, disassembly: [],
+    memory: { address: 512, bytes: [] } }),
+};
+
+vm.runInNewContext(readFileSync(SCRIPT, "utf-8"), {
+  document: { getElementById: $, createElement: element,
+              createDocumentFragment: element, documentElement: element(), body,
+              addEventListener(_, handler) { keydown = handler; } },
+  window: { matchMedia: () => ({ matches: false }) },
+  requestAnimationFrame: (draw) => { held ? held.push(draw) : setImmediate(draw); },
+  fetch: async (url) => {
+    const route = routes[url.split("?")[0]];
+    if (!route) return { ok: false, status: 404, json: async () => ({}) };
+    const body = await route();
+    return { ok: true, status: 200, json: async () => body };
+  },
+});
+
+const quiet = async () => {
+  for (let i = 0; i < 9; i++) await new Promise((resolve) => setImmediate(resolve));
+};
+const move = (name) => {
+  if (name === "answer") out.shift().answer();
+  else if (name === "refuse") out.shift().refuse(new Error("refused"));
+  else if (name === "hold") held = [];
+  else if (name === "frame") { held.forEach(setImmediate); held = null; }
+  else if (name === "click") $("run").click();
+  else if (["stop", "reset"].includes(name)) $(name).click();
+  else if (name === "address") { $("at").value = "512"; $("at").handlers.change(); }
+  else keydown({ key: name, target: element(), preventDefault() {} });
+};
+
+await quiet();       // the page loads its first sample on its own
+const seen = [];
+// The moves of one step come together, before anything is answered.
+for (const step of JSON.parse(MOVES)) {
+  step.forEach(move);
+  await quiet();
+  seen.push([out.length, !$("stop").disabled, $("registers").children
+    .filter((cell) => cell.classes.includes("moved")).length]);
+}
+console.log(JSON.stringify(seen));
+"""
+
+
+def play(tmp_path, *steps: list[str]) -> list:
+    """What `PROBE` prints for each step: [bursts out, running, registers marked]."""
+    node = shutil.which("node")
+    if node is None:
+        pytest.skip("no node on PATH; the run loop is the page's own JS")
+    probe = tmp_path / "probe.mjs"
+    probe.write_text(PROBE, encoding="utf-8")
+    done = subprocess.run([node, str(probe), str(SCRIPT), json.dumps(steps)],
+                          check=False, capture_output=True, text=True, timeout=60)
+    assert done.returncode == 0, done.stderr
+    return json.loads(done.stdout)
+
+
+def test_two_presses_of_run_start_one_loop(tmp_path):
+    for press in PRESSES:
+        seen = play(tmp_path, [press, press], ["answer"], ["answer"], ["stop", "answer"])
+        assert [bursts for bursts, *_ in seen] == [1, 1, 1, 0], (press, seen)
+
+
+def test_run_can_be_pressed_again_once_a_run_has_ended(tmp_path):
+    for press in PRESSES:
+        for end in (["Escape", "answer"], ["refuse"]):
+            seen = play(tmp_path, [press, press], ["answer"], end, [press], ["answer"])
+            assert [bursts for bursts, *_ in seen] == [1, 1, 0, 1, 1], (press, end, seen)
+            assert [going for _, going, _ in seen[1:]] == [True, False, False, True], (
+                press, end, seen)
+
+
+def test_a_run_ended_with_its_burst_out_gives_way_to_the_next(tmp_path):
+    """Its burst's answer is drawn, and it neither asks again nor ends the new
+    run, nor leaves a snapshot for the new run to mark registers against."""
+    for press in PRESSES:
+        for end in ENDS:
+            seen = play(tmp_path, [press], [end], [press], ["answer"], ["answer"],
+                        ["answer"])
+            assert [bursts for bursts, *_ in seen] == [1, 1, 2, 1, 1, 1], (press, end, seen)
+            assert [going for _, going, _ in seen[3:]] == [True] * 3, (press, end, seen)
+            if end == "Escape":  # Reset takes a snapshot of its own.
+                assert [marked for *_, marked in seen[3:]] == [0] * 3, (press, seen)
+
+
+def test_a_run_ended_between_two_bursts_asks_for_no_more(tmp_path):
+    """Ended while it waits for the frame before its next burst, with Run pressed
+    again before that comes or not. A redraw is what turns Run back on."""
+    for press in PRESSES:
+        ended = [[press], ["hold", "answer"], ["Escape", "address"]]
+        seen = play(tmp_path, *ended, ["frame"])
+        assert [bursts for bursts, *_ in seen] == [1, 0, 0, 0], (press, seen)
+        assert [going for _, going, _ in seen] == [False, True, False, False], (press, seen)
+        seen = play(tmp_path, *ended, [press], ["frame"])
+        assert [bursts for bursts, *_ in seen] == [1, 0, 0, 1, 1], (press, seen)
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index ea036436..5a4ae36f 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -205,6 +205,9 @@ function showMachine(name) {
 // --- the loop -----------------------------------------------------------------
 
 let running = false;
+/** How many runs have been started. One that is not the last gives way: it was
+ *  stopped, and Run pressed again, before it had noticed (OH-652). */
+let runs = 0;
 let watching = 0x0200;
 
 //: Which machine owns the shared panes -- "i8086", or a loaded board's name
@@ -271,20 +274,28 @@ async function stepOnce() {
  *
  *  Not one long request: a program with a loop that never exits would hold
  *  the connection open for as long as it ran, and there would be no moment
- *  at which the Stop button could be noticed. */
+ *  at which the Stop button could be noticed.
+ *
+ *  Run can be pressed while a run is going: it stays on until the first burst
+ *  is answered and drawn, and Load can turn it on again. Such a press starts
+ *  nothing (OH-652). */
 async function runContinuously() {
+  if (running) return;
   running = true;
+  const run = ++runs;
   previous = null;
   try {
-    for (;;) {
+    while (running && run === runs) {
       const result = await api("/api/run", { steps: 20000 });
       const state = await refresh(false);
       if (!running || state.status !== "running" || result.steps === 0) break;
       await new Promise((resolve) => requestAnimationFrame(resolve));
     }
   } finally {
-    running = false;
-    await refresh();
+    if (run === runs) {
+      running = false;
+      await refresh();
+    }
   }
 }
 
```

**Note 2026-12-25:** Blocked on OH-536, which claims webui/static/emulator.js (lent by OH-161). The fix is written, tested and approved: local branch `oh-652-owner`, commit 62b5bc46, files webui/static/emulator.js and tests/webui/test_run_loops.py. It goes in after OH-649. Nothing is left to do here until that file is free; then follow "To land it".

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-649 to be done, OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-649 to be done, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
