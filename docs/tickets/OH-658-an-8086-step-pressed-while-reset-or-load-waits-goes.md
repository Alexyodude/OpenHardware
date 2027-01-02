---
id: OH-658
title: An 8086 Step pressed while Reset or Load waits goes ahead of it
status: blocked
priority: P2
owner: worker/oh-658
created: '2026-12-25'
---

Found by OH-650's reviewer by reading, over OH-650's patch in webui/static/emulator.js.

Since OH-650 the 8086's Reset and Load wait for every press before them. A Step or an address does not wait for them. So with a run's burst out, Reset and then Step are asked for as step, reset: the Step acts on the machine the Reset was meant to replace, and the Reset undoes it. It takes two presses within one burst, which is milliseconds on this server. Run, Load, Run and Run, Reset, Run are not part of this: OH-652's patch mends those.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-650 and OH-652. No claim is made here, because the claim check allows a file one open ticket.

Done when a test holds a run's burst, presses Reset and then Step, and Load and then Step, and finds the Step asked for after the Reset or the Load; and fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by batch-oh-658 and set back open, P2: the fix needs webui/static/emulator.js, which in-progress OH-536 claims (checked with tickets.py owner). Nothing is written for it. Master's own reset listener still posts at once, without waiting, so what is described here arrives with OH-650's patch; it goes in after OH-650 and OH-652, as the body says.

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of the local branch oh-650-owner with OH-652's patch over it; both wait for the same file.

## Milestones

- [x] 1. A test holds a run's burst, presses Reset and then Step, and finds the Step asked for after the Reset. It fails without the fix.
- [x] 2. The same test passes for Load and then Step, and fails without the fix.
- [x] 3. A test has the waiting Reset, and then the Load, refused, and finds that the Step behind it steps nothing and the reason is still on the detail line, and that a Step pressed after that is taken.
- [x] 4. A test finds that a Step pressed during a run, with no Reset or Load out, still steps at once.
- [x] 5. In a real Chromium on the served page, Run, Reset, Step leaves the 8086 one step on from its reset, and does not without the fix.
- [x] 6. The whole of tests/webui passes over the patches under this one, or fails only where that fails without this change.
- [x] 7. An opus reviewer who did not write it approves the change.

## The fix

The page keeps the 8086's last Reset or Load, or its own first load, while that is out (`replacing8086`). A Step waits for it, and is refused with it if it is refused. The newest is enough to wait for, because since OH-650 it waits for the older ones itself.

Two things were decided, and an opus critic approved both before the work:

- A Step does not wait for a run, which it steps along with, as before.
- A Step behind a refused Reset or Load is dropped. The machine it was for never came, and its state would clear the reason from the detail line.

A change of the memory address is left as it was: OH-664.

### What was checked

All over OH-503, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595, OH-596, OH-624, OH-626, OH-642, OH-647, OH-646, OH-649, OH-650 and OH-652.

- tests/webui/test_run_loops.py: 8 passed, 4 of them new. tests/webui/test_refused_state_load.py: 30 passed. With the page as it was, the tests for a Step after Reset or Load, and behind a refused one, fail. The test of a Step during a run passes either way, and fails when Step is made to wait for every press.
- Mutations: 9, all caught, 8 of them by test_run_loops.py. The ninth, a Reset or Load not counted among the presses, is caught only by test_refused_state_load.py.
- Real Chromium on the served page, each of the six samples, with Reset and with Load: without the fix the page asked for run, step, then reset or load, and ended at 0 steps. With it the Step came last, and the 8086 was 1 step on.
- The whole of tests/webui: 1158 passed, 353 skipped, 9 expected failures, none failed. OH-656 measured 1154, 353 and 9 without this commit. After that run only a comment in emulator.js and the order and comments of the test file changed, and the two files above were run again. The skips are for tools and builds this copy does not have.
- check_deltas, check_banned_symbols, check_licenses, check_board_claims and check_facts pass. check_layering, check_board_contract and check_part_schemas skip, having no PICSimLab source here.
- An opus reviewer who did not write it approved d3c81bb0. It played 1000 random orders of presses, none of them refused: none wrong with the fix, 537 without the wait. Its two minor findings were left: `replace8086` could be two lines shorter, and the probe cannot refuse a held Load, which no test asks for.

### What it does not cover

- An address typed while a Reset or Load waits: OH-664.
- By reading: a Step pressed before the list of programs has come goes ahead of the page's own first load, as before. The first load is counted from when it starts.
- By reading: when a Reset is done but the redraw after it is refused, the Step behind it is dropped too, with the reason shown.

### To land it

1. Land OH-503, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595, OH-596, OH-624, OH-626, OH-642, OH-647, OH-646, OH-649, OH-650 and OH-652. The fault comes with OH-650, and the test file with OH-652.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-26 OH-536 does, lent by OH-161), then `tickets.py set OH-658 --touch webui/static/emulator.js tests/webui/test_run_loops.py`.
3. Cherry-pick the last commit of the local branch `oh-658-owner`, d3c81bb0, or take the patch out of this file and `git apply --3way` it.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

How it goes with the other waiting patches, each tried alone over this one, with test_run_loops.py and test_refused_state_load.py passing:

- **OH-657** (8f425ce4 on 2026-12-26; it may still change), OH-655 (from `oh-655-over-650`), OH-455's two commits, OH-471's emulator.js part and OH-591's patch go on without conflict. OH-657 alone does not mend this: the tests for a Step after a Reset or a Load still fail with it.
- **OH-653** conflicts at the Load listener. The local branch `oh-658-over-653`, afe9ba43, has it resolved: OH-653's listener, through `replace8086`, which hands the press's number on to `press8086`.
- **OH-656** conflicts in the probe of test_run_loops.py only. The local branch `oh-658-over-656`, fbdb777a, has it resolved by keeping both sides.
- OH-651 conflicts with OH-650 and OH-652 themselves, and that was not resolved here.
- OH-659, OH-660 and OH-662 are being worked and may touch the same lines; there was nothing of theirs to try.

## The patch

```diff
diff --git a/tests/webui/test_run_loops.py b/tests/webui/test_run_loops.py
index f9382966..9c4d8d8c 100644
--- a/tests/webui/test_run_loops.py
+++ b/tests/webui/test_run_loops.py
@@ -1,4 +1,5 @@
-# OpenHardware — however the 8086's Run is pressed, one loop runs it (OH-652).
+# OpenHardware — however the 8086's Run is pressed, one loop runs it (OH-652), and
+# a Step pressed after Reset or Load goes after it (OH-658).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -25,17 +26,23 @@ PRESSES = ["click", "F5", "r"]
 #: The ways to end a run whose first burst is out. Stop is off until that is drawn.
 ENDS = ["Escape", "reset"]
 
+#: What gives the 8086 a new start, and what each asks the server for.
+REPLACES = {"reset": "reset", "load": "load", "first load": "load"}
+
 #: Plays one case and prints, after each move of it, how many bursts are out,
 #: whether the page says a run is going, and the registers marked as moved. A
 #: move is a way to press Run, a button's id, a key, "address" for the memory
 #: panel's, whose change redraws the page, or "answer" or "refuse" for the burst
 #: that has been out longest. "hold" keeps the frames the page asks for from
-#: coming, and "frame" lets them come again.
+#: coming, and "frame" lets them come again. "first load" is the load the page does
+#: on its own when it opens. "refuse reset" and "refuse load" refuse the next one,
+#: and "hold load" has the next answered as a burst is. With ASKED it prints
+#: instead what each move had the page ask of the 8086, and the detail line.
 PROBE = r"""
 import { readFileSync } from "node:fs";
 import vm from "node:vm";
 
-const [SCRIPT, MOVES] = process.argv.slice(2);
+const [SCRIPT, MOVES, ASKED] = process.argv.slice(2);
 
 const element = () => {
   const handlers = {};
@@ -60,11 +67,23 @@ const registers = Object.fromEntries(
    "ip", "flags"].map((name) => [name, 0]));
 const out = [];
 let held = null;
+const refused = new Set();
+let holdLoad = false;
+const unless = (name) => () => {
+  if (refused.delete(name)) throw new Error(`${name} refused`);
+  return {};
+};
+let asked = [];
 const routes = {
   "/api/samples": () => ({ samples: [
     { name: "a sample", hex: "40", watch: 512, listing: [] }] }),
-  "/api/load": () => ({}),
-  "/api/reset": () => ({}),
+  "/api/load": () => {
+    if (!holdLoad) return unless("load")();
+    holdLoad = false;
+    return new Promise((answer) => out.push({ answer: () => answer({}) }));
+  },
+  "/api/reset": unless("reset"),
+  "/api/step": () => ({}),
   "/api/run": () => new Promise((answer, refuse) => out.push({
     answer() { registers.ax += 1; answer({ steps: 20000 }); }, refuse })),
   "/api/state": () => ({ status: "running", steps: 0, detail: "",
@@ -72,7 +91,8 @@ const routes = {
     memory: { address: 512, bytes: [] } }),
 };
 
-vm.runInNewContext(readFileSync(SCRIPT, "utf-8"), {
+const source = readFileSync(SCRIPT, "utf-8");
+const page = vm.createContext({
   document: { getElementById: $, createElement: element,
               createDocumentFragment: element, documentElement: element(), body,
               addEventListener(_, handler) { keydown = handler; } },
@@ -80,11 +100,14 @@ vm.runInNewContext(readFileSync(SCRIPT, "utf-8"), {
   requestAnimationFrame: (draw) => { held ? held.push(draw) : setImmediate(draw); },
   fetch: async (url) => {
     const route = routes[url.split("?")[0]];
+    const work = /^\/api\/(load|reset|step|run)$/.exec(url);
+    if (work) asked.push(work[1]);
     if (!route) return { ok: false, status: 404, json: async () => ({}) };
     const body = await route();
     return { ok: true, status: 200, json: async () => body };
   },
 });
+vm.runInContext(source, page);
 
 const quiet = async () => {
   for (let i = 0; i < 9; i++) await new Promise((resolve) => setImmediate(resolve));
@@ -95,32 +118,39 @@ const move = (name) => {
   else if (name === "hold") held = [];
   else if (name === "frame") { held.forEach(setImmediate); held = null; }
   else if (name === "click") $("run").click();
-  else if (["stop", "reset"].includes(name)) $(name).click();
+  else if (["stop", "reset", "load", "step"].includes(name)) $(name).click();
+  else if (name === "first load") vm.runInContext(source.trim().split("\n").at(-1), page);
+  else if (name === "hold load") holdLoad = true;
+  else if (name.startsWith("refuse ")) refused.add(name.slice(7));
   else if (name === "address") { $("at").value = "512"; $("at").handlers.change(); }
   else keydown({ key: name, target: element(), preventDefault() {} });
 };
 
 await quiet();       // the page loads its first sample on its own
+asked = [];
 const seen = [];
 // The moves of one step come together, before anything is answered.
 for (const step of JSON.parse(MOVES)) {
   step.forEach(move);
   await quiet();
-  seen.push([out.length, !$("stop").disabled, $("registers").children
+  if (ASKED) seen.push([asked.splice(0), $("detail").textContent]);
+  else seen.push([out.length, !$("stop").disabled, $("registers").children
     .filter((cell) => cell.classes.includes("moved")).length]);
 }
 console.log(JSON.stringify(seen));
 """
 
 
-def play(tmp_path, *steps: list[str]) -> list:
-    """What `PROBE` prints for each step: [bursts out, running, registers marked]."""
+def play(tmp_path, *steps: list[str], asked: bool = False) -> list:
+    """What `PROBE` prints for each step: [bursts out, running, registers marked],
+    or with `asked` [what was asked of the 8086, the detail line]."""
     node = shutil.which("node")
     if node is None:
         pytest.skip("no node on PATH; the run loop is the page's own JS")
     probe = tmp_path / "probe.mjs"
     probe.write_text(PROBE, encoding="utf-8")
-    done = subprocess.run([node, str(probe), str(SCRIPT), json.dumps(steps)],
+    done = subprocess.run([node, str(probe), str(SCRIPT), json.dumps(steps),
+                           *(["asked"] if asked else [])],
                           check=False, capture_output=True, text=True, timeout=60)
     assert done.returncode == 0, done.stderr
     return json.loads(done.stdout)
@@ -141,6 +171,39 @@ def test_run_can_be_pressed_again_once_a_run_has_ended(tmp_path):
                 press, end, seen)
 
 
+def test_a_step_pressed_after_reset_or_load_goes_after_it(tmp_path):
+    """Before OH-658 it went at once, to the machine about to be replaced, and
+    the Reset or Load, waiting for the run's burst, undid it."""
+    for button, work in REPLACES.items():
+        seen = play(tmp_path, ["click"], [button], ["step"], ["answer"], asked=True)
+        assert [asked for asked, _ in seen] == [["run"], [], [], [work, "step"]], (
+            button, seen)
+
+
+def test_a_step_waits_for_a_load_that_outlasts_the_reset_before_it(tmp_path):
+    seen = play(tmp_path, ["click"], ["hold load", "reset", "load"], ["answer"],
+                ["step"], ["answer"], asked=True)
+    assert [asked for asked, _ in seen] == [["run"], [], ["reset", "load"], [], ["step"]], seen
+
+
+def test_a_step_behind_a_refused_reset_or_load_is_not_taken(tmp_path):
+    """The machine it was for never came, and its state would clear the reason.
+    The next Step is taken."""
+    for button, work in REPLACES.items():
+        seen = play(tmp_path, ["click"], [f"refuse {work}", button], ["step"],
+                    ["answer"], ["step"], asked=True)
+        assert [asked for asked, _ in seen] == [["run"], [], [], [work], ["step"]], (
+            button, seen)
+        assert [detail for _, detail in seen[3:]] == [f"{work} refused", ""], (
+            button, seen)
+
+
+def test_a_step_pressed_during_a_run_goes_at_once(tmp_path):
+    """It waits for no burst, only for a Reset or a Load."""
+    seen = play(tmp_path, ["click"], ["step"], asked=True)
+    assert [asked for asked, _ in seen] == [["run"], ["step"]], seen
+
+
 def test_a_run_ended_with_its_burst_out_gives_way_to_the_next(tmp_path):
     """Its burst's answer is drawn, and it neither asks again nor ends the new
     run, nor leaves a snapshot for the new run to mark registers against."""
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index c4d0a5bb..461bc923 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -277,7 +277,21 @@ function press8086(work) {
   return done;
 }
 
+/** The 8086's last Reset or Load, or the page's own first load, while it is out. */
+let replacing8086 = null;
+
+/** Press what gives the 8086 a new start. A Step pressed after it is for that. */
+function replace8086(work) {
+  replacing8086 = work;
+  const done = press8086(work);
+  done.then(() => { if (replacing8086 === work) replacing8086 = null; });
+  return done;
+}
+
+/** Waits for a Reset or a Load pressed before it, and is refused with it, but not
+ *  for a run, which it steps along with (OH-658). */
 async function stepOnce() {
+  await replacing8086;
   previous = (await api("/api/state?at=0&len=1")).registers;
   await api("/api/step", {});
   await refresh(false);
@@ -1524,9 +1538,9 @@ function wire() {
   $("stop").addEventListener("click", () => { running = false; });
   $("reset").addEventListener("click", async () => {
     running = false;
-    await press8086(resetSample());
+    await replace8086(resetSample());
   });
-  $("load").addEventListener("click", () => press8086(loadSelected(++presses)));
+  $("load").addEventListener("click", () => replace8086(loadSelected(++presses)));
   // These report into their own panel, not through `report`, which writes to
   // the disassembly panel's detail line -- invisible from the view this
   // control lives in.
@@ -1620,4 +1634,4 @@ wire();
 // them would leave the selector empty whenever a sample failed.
 fillTargets().catch(report);
 fillBoards().catch(report);
-fillSamples().then(() => press8086(loadSelected())).catch(report);
+fillSamples().then(() => replace8086(loadSelected())).catch(report);
```

**Note 2026-12-26:** Landing came back at refusal: the hand-off stopped before pushing, because another worker had filed an OH-663 meanwhile. The follow-up was renumbered OH-664 and the landing run again.

**Note 2026-12-26:** Blocked on OH-536, which claims webui/static/emulator.js (lent by OH-161). The fix is written, tested and approved: local branch `oh-658-owner`, commit d3c81bb0, files webui/static/emulator.js and tests/webui/test_run_loops.py. It goes in after OH-650 and OH-652. Nothing is left to do here until that file is free; then follow "To land it".

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-650 to be done, OH-652 to be done, OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-650 to be done, OH-652 to be done, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
