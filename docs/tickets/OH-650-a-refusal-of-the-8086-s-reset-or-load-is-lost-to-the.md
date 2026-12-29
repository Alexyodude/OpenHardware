---
id: OH-650
title: A refusal of the 8086's Reset or Load is lost to the run still going
status: open
priority: P2
owner: worker/oh-650
created: '2026-12-25'
---

Seen in Chromium on 2026-12-25 on the served page, over OH-646's patch, with the refusals made by Playwright and /api/run answered half a second late.

Press the 8086's Run, and while a burst is out press Reset and have /api/reset refused. The reason comes up on the detail line, and the burst's own state, asked for after it, clears it. The same with the 8086's Load and a refused /api/load. With no run going, both reasons stay up.

`renderStatus` writes the detail line from every state drawn. `refused`, which since OH-642 keeps a refused state's message over an older answer, does not help: the refusal is not a state's, and the run's state is the newer one. Reset has also told the run to stop by then, so nothing after it brings the reason back.

What to do is a choice. Either Reset and Load wait for the run to end before they ask, as the board's Load does with `stopBoardClock`, or the line keeps a pressed button's error until the next press. Whether a Load that is refused should end the run is part of it; today it does not.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-646. No claim is made here, because the claim check allows a file one open ticket.

Done when a test presses Reset, and then Load, while a run's burst is out, has each refused, lets the burst go, and finds the reason still on the detail line, and fails without the fix.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of OH-647's local branch and OH-646's patch, which wait for the same file.

## Milestones

- [x] 1. A test presses the 8086's Reset while a run's burst is out, has /api/reset refused, lets the burst go, and finds the reason still on the detail line. It fails without the fix.
- [x] 2. The same test passes for the 8086's Load and a refused /api/load, and fails without the fix.
- [x] 3. A test finds that the kept reason goes at the next press that is taken, so that it does not stand under a machine that has moved on.
- [x] 4. In a real Chromium on the served page, both reasons are still up after the held burst's state is drawn, and neither is without the fix.
- [x] 5. The whole of tests/webui passes over OH-646's and OH-647's patches and the ones under them, or fails only where that fails without this change.
- [x] 6. An opus reviewer who did not write it approves the change.

## The fix

Every press of the 8086's Step, Run, Reset, Load and Address in webui/static/emulator.js goes through `press8086`, and so does the page's own first load. Reset and Load end the run and then wait for everything pressed before them, so no earlier state is left to clear their refusal. This is the first of the two choices above. It covers a Step's or an address's late state too, which lost the reason in the same way.

Two things follow from that:

- A refused Load now ends the run, as a board's Load does. Before, the run went on.
- Reset and Load are sent only once the burst that is out has been answered.

The kept reason goes at the next press that is taken, as before.

### What was checked

- Two tests in tests/webui/test_refused_state_load.py. In one, each of a Run's burst, its state, a Step's state, an address's state, the page's first load's state, and a burst with an address typed and answered since is held while Reset, and then Load, is pressed and refused; the reason is still there once all is let go, and goes at the next press taken. In the other, no run goes on into what Reset or Load left. Both fail without the fix. OH-646's case of an older state drawn after a Reset whose state was refused is gone from that file, because Reset now waits and it cannot happen.
- Ten single changes to the fix, each caught: eight by a failed test, and the two that leave the run going by the probe never settling, so that it runs into its limit.
- Chromium on the page webui/emulator_server.py serves, with the refusals made by Playwright and /api/run held. With the fix "reset refused" and "load refused" are still up after the burst's state, and go at the next press taken. Without it both lines are empty, and after the refused Load the run went on.
- The whole of tests/webui in the copy, over OH-649's patch and the ones under it on master at 73a209c4, run in five parts: 1144 passed, 359 skipped, 9 expected failures, none failed. The only change under webui, tests/webui, core or tools on master since is OH-654's tests/webui/test_register_marks.py. It passes over the fix. ruff, check_deltas, check_banned_symbols, check_licenses, check_facts and check_board_claims pass. The three checks that need PICSimLab's source and checkall were not run.
- An opus reviewer who did not write it approved it. It also found that the page's first load could lose the reason in the same way, which is now fixed and tested.
- OH-455's two commits from `oh-455-over-547`, OH-471's emulator.js part and OH-591's patch go on over it without conflict, and test_refused_state_load.py, test_editor.py and test_board_reset.py pass with all of them. The Reset handler keeps its three lines for this: OH-455 adds to the top of it, and a one-line handler conflicts.

### What it does not cover

- Run, Load, Run within one burst: the second Run keeps the first loop going, and the Load waits until Stop is pressed. Run, Reset, Run within one burst: the second Run is lost. Both come from OH-652's cause, one run flag for every loop. OH-652's patch, on local branch `oh-652-owner`, mends both over this one, as its worker reports.
- A Step pressed while Reset or Load waits goes ahead of it: OH-658.
- With no list of programs, Load writes a JavaScript error, as before: OH-659.

### To land it

1. Land OH-503, OH-511, OH-528, OH-547, OH-549, OH-557, OH-595, OH-596, OH-624, OH-626, OH-642, OH-647, OH-646 and OH-649, in that order; this patch sits on top of them.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-25 OH-536 does, lent by OH-161), then `tickets.py set OH-650 --touch webui/static/emulator.js tests/webui/test_refused_state_load.py`.
3. Cherry-pick the last commit of the local branch `oh-650-owner`, cfe6bdc1, or take the patch out of this file and `git apply --3way` it. That branch holds the fourteen earlier patches too, on master at 73a209c4.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

## The patch

```diff
diff --git a/tests/webui/test_refused_state_load.py b/tests/webui/test_refused_state_load.py
index 970e3c03..11ae64ec 100644
--- a/tests/webui/test_refused_state_load.py
+++ b/tests/webui/test_refused_state_load.py
@@ -9,7 +9,8 @@
 # answer about the 8086 is not drawn over a newer one (OH-626), and an older
 # refusal is not reported over one, nor a newer refusal lost to an older answer
 # (OH-642). The Run and Step keys do only what their buttons would (OH-647), and
-# with Ctrl, Alt or Command held they are the browser's (OH-649).
+# with Ctrl, Alt or Command held they are the browser's (OH-649). The 8086's Reset
+# and Load wait for what was pressed before them (OH-650).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -108,6 +109,10 @@ MODIFIERS = ["ctrlKey", "altKey", "metaKey"]
 #: the held state refused instead of let go: over a newer one, over nothing newer,
 #: and over a board.
 #:
+#: And hold a Run's burst or its state, a Step's state, an address's, the page's own
+#: first load's, or a burst with an address typed and answered since, press the
+#: 8086's Reset, then its Load, and have each refused and then taken.
+#:
 #: And with a board loaded, then with the 8086 back, its Run held between two
 #: bursts, and its program over, press each of `KEYS`. Over the board and with the
 #: 8086 back, press each with each of `MODIFIERS` held first. Prints what each
@@ -172,6 +177,7 @@ let tickHeld = null;
 let refuseStep = false;
 let sampleHeld = null;
 let sampleStateHeld = null;
+let burstHeld = null;
 let refuseSample = false;
 let refuseSampleState = false;
 let refuseReset = false;
@@ -278,6 +284,7 @@ globalThis.fetch = async (url, options = {}) => {
   }
   if (url === "/api/step" || url === "/api/run") {
     sampleSteps += 1;
+    await burstHeld?.shut;
     return says200({ steps: 1 });
   }
   if (url === "/api/board/state?words=0x2") {
@@ -644,10 +651,10 @@ const shown = () => ({ registers: text($("registers")), count: $("counter").text
                        status: $("status").textContent,
                        toolbar: ["step", "run", "stop"].map((id) => $(id).disabled) });
 /** Press `id` on the 8086 and wait until the state it draws from is held. */
-const holdState = async (id) => {
+const holdState = async (id, start = () => tap(id)) => {
   const before = askedAt.length;
   const held = sampleStateHeld = gate();
-  tap(id);
+  start();
   await until(() => askedAt.length > before);
   sampleStateHeld = null;
   return held;
@@ -706,7 +713,7 @@ const alone = await holdState("run");
 alone.open("older refused");
 await quiet();
 after["8086 run refused after nothing"] = shown();
-// Reset refused, then only its state, over a Step's held one, then neither.
+// Reset refused, then only its state, then neither.
 /** Press Reset, and keep what its handler threw, which a browser tells nobody. */
 const reset = async (name) => {
   const before = shown();
@@ -720,14 +727,64 @@ await tap("step");
 refuseReset = true;
 await reset("8086 reset refused");
 refuseReset = false;
-const beforeReset = await holdState("step");
 refuseSampleState = true;
 await reset("8086 reset, state refused");
 refuseSampleState = false;
-beforeReset.open();
-await quiet();
-after["8086 reset, state refused, then an older state"] = shown();
 await reset("8086 reset");
+/** The page's own first load, by the line of emulator.js that starts it. */
+const [firstLoad] = readFileSync(path.join(STATIC, "emulator.js"), "utf-8").match(/^fillSamples\(\).*$/m);
+/** Leave the 8086 with something `out`, and return what lets it go. */
+const leave = {
+  burst: async () => {
+    const held = burstHeld = gate();
+    const asked = sampleSteps;
+    tap("run");
+    await until(() => sampleSteps > asked);
+    burstHeld = null;
+    return held;
+  },
+  "run's state": () => holdState("run"),
+  "step's state": () => holdState("step"),
+  "first load's state": () => holdState(null, () => vm.runInContext(firstLoad, page)),
+  "address's state": async () => {
+    const held = sampleStateHeld = gate();
+    typeAddress("0x300");
+    sampleStateHeld = null;
+    return held;
+  },
+  "burst, and an address done since": async () => {
+    const held = await leave.burst();
+    typeAddress("0x200");
+    await quiet();
+    return held;
+  },
+};
+for (const id of ["reset", "load"]) {
+  for (const out of Object.keys(leave)) {
+    await tap("load");
+    const held = await leave[out]();
+    const from = fetched.length;
+    refuseReset = refuseSample = true;
+    tap(id);
+    await quiet();
+    const waiting = fetched.slice(from);
+    held.open();
+    await quiet();
+    refuseReset = refuseSample = false;
+    after[`8086 ${id} refused over a ${out}`] = {
+      waiting, fetched: fetched.slice(from), after: shown() };
+    await tap(id);
+    await quiet();
+    after[`8086 ${id} taken after a ${out}`] = shown();
+  }
+  await tap("load");
+  const held = await leave.burst();
+  const from = fetched.length;
+  tap(id);
+  held.open();
+  await quiet();
+  after[`8086 ${id} over a burst`] = { fetched: fetched.slice(from), after: shown() };
+}
 await tap("load");
 const overtaken = await holdState("step");
 await press("again");
@@ -1097,20 +1154,46 @@ def test_a_refused_address_keeps_its_message_over_an_older_state(seen):
 
 def test_a_refused_8086_reset_says_why(seen):
     """Before OH-646 the button said nothing: not of a Reset refused, nor of one
-    taken whose state was, where an older state drawn after it now leaves the
-    reason up too. The next Reset clears it."""
+    taken whose state was. The next Reset clears it."""
     for button, *_ in LOADS:
         for name, reason in (("8086 reset refused", "reset refused"),
                              ("8086 reset, state refused", "state refused")):
             told = seen[button][name]
             assert told["threw"] == "", (button, name, told)
             assert told["after"] == {**told["before"], "detail": reason}, (button, name, told)
-        older = seen[button]["8086 reset, state refused, then an older state"]
-        assert older["detail"] == "state refused", (button, older)
         told = seen[button]["8086 reset"]["after"]
         assert (told["detail"], told["count"]) == ("", "86 steps"), (button, told)
 
 
+def test_an_8086_reset_or_load_refused_over_an_earlier_press_says_why(seen):
+    """Before OH-650 the state the earlier press asked for, drawn after the refusal,
+    cleared its reason from the detail line."""
+    for button, *_ in LOADS:
+        for pressed, reason in (("reset", "reset refused"), ("load", "sample refused")):
+            for out in ("burst", "run's state", "step's state", "address's state",
+                        "first load's state", "burst, and an address done since"):
+                told = seen[button][f"8086 {pressed} refused over a {out}"]
+                assert told["after"]["detail"] == reason, (button, pressed, out, told)
+                assert told["waiting"] == [], (button, pressed, out, told)
+                assert told["fetched"][-1] == f"/api/{pressed}", (button, pressed, out, told)
+                # The run is over, and Run and Step can be pressed again.
+                assert told["after"]["toolbar"] == [False, False, True], (
+                    button, pressed, out, told)
+                taken = seen[button][f"8086 {pressed} taken after a {out}"]
+                assert taken["detail"] == "", (button, pressed, out, taken)
+
+
+def test_no_8086_run_goes_on_into_what_reset_or_load_left(seen):
+    """Before OH-650 a Run went on into the program a Load brought."""
+    for button, *_ in LOADS:
+        for pressed in ("reset", "load"):
+            told = seen[button][f"8086 {pressed} over a burst"]
+            asked = told["fetched"]
+            assert "/api/run" not in asked, (button, pressed, told)
+            assert asked.count(f"/api/{pressed}") == 1, (button, pressed, told)
+            assert told["after"]["toolbar"] == [False, False, True], (button, pressed, told)
+
+
 def test_an_8086_run_goes_on_past_a_state_it_did_not_draw(seen):
     """The run asks `refresh` whether the 8086 still runs, drawn or not. Before
     OH-642 it ended where that state was refused, though a newer one was up."""
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index f9e2b31e..ce719753 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -261,6 +261,19 @@ async function refresh(rememberPrevious = true) {
   return state;
 }
 
+/** Every press so far of the 8086's Step, Run, Reset, Load and Address, and the
+ *  page's own first load: done, and what went wrong reported, so it never rejects.
+ *  Reset and Load wait for those before them, or an earlier one's state would clear
+ *  their refusal (OH-650). */
+let pressed8086 = Promise.resolve();
+
+function press8086(work) {
+  const done = work.catch(report);
+  const before = pressed8086;
+  pressed8086 = done.then(() => before);
+  return done;
+}
+
 async function stepOnce() {
   previous = (await api("/api/state?at=0&len=1")).registers;
   await api("/api/step", {});
@@ -288,6 +301,13 @@ async function runContinuously() {
   }
 }
 
+async function resetSample() {
+  await pressed8086;
+  await api("/api/reset", {});
+  previous = null;
+  await refresh();
+}
+
 // --- targets ------------------------------------------------------------------
 //
 // The selector and the "Runnable now" panel are both built from /api/targets,
@@ -1425,11 +1445,15 @@ async function fillSamples() {
   }));
 }
 
-/** Load the picked sample. The panes stay a board's where its Load or Build was
- *  pressed after this one and has loaded (OH-624). The page's own first load,
- *  which nobody pressed, is before them all. */
+/** Load the picked sample, once every press before is done: a run would go on into
+ *  the new one, or draw over a refusal. A refused Load ends it too, as a board's does.
+ *  The panes stay a board's where its Load or Build was pressed after this one
+ *  and has loaded (OH-624). The page's own first load, which nobody pressed, is
+ *  before them all. */
 async function loadSelected(press = 0) {
   const sample = SAMPLES[Number($("sample").value)];
+  running = false;
+  await pressed8086;
   // No origin: the server decides, and it puts programs clear of the
   // interrupt vector table. Naming one here overrode that -- and did it
   // with the very address the server had just been corrected away from.
@@ -1484,20 +1508,14 @@ function wire() {
   $("tab-emulator").addEventListener("click", () => showView("emulator"));
   $("tab-targets").addEventListener("click", () => showView("targets"));
 
-  $("step").addEventListener("click", () => stepOnce().catch(report));
-  $("run").addEventListener("click", () => runContinuously().catch(report));
+  $("step").addEventListener("click", () => press8086(stepOnce()));
+  $("run").addEventListener("click", () => press8086(runContinuously()));
   $("stop").addEventListener("click", () => { running = false; });
   $("reset").addEventListener("click", async () => {
     running = false;
-    try {
-      await api("/api/reset", {});
-      previous = null;
-      await refresh();
-    } catch (error) {
-      report(error);
-    }
+    await press8086(resetSample());
   });
-  $("load").addEventListener("click", () => loadSelected(++presses).catch(report));
+  $("load").addEventListener("click", () => press8086(loadSelected(++presses)));
   // These report into their own panel, not through `report`, which writes to
   // the disassembly panel's detail line -- invisible from the view this
   // control lives in.
@@ -1555,7 +1573,7 @@ function wire() {
     }
     $("memnote").textContent = "";
     watching = parsed;
-    refresh(false).catch(report);
+    press8086(refresh(false));
   });
 
   document.addEventListener("keydown", (event) => {
@@ -1591,4 +1609,4 @@ wire();
 // them would leave the selector empty whenever a sample failed.
 fillTargets().catch(report);
 fillBoards().catch(report);
-fillSamples().then(() => loadSelected()).catch(report);
+fillSamples().then(() => press8086(loadSelected())).catch(report);
```

**Note 2026-12-25:** Blocked on OH-536, which claims webui/static/emulator.js (lent by OH-161). The fix is written, tested and approved: local branch `oh-650-owner`, commit cfe6bdc1, files webui/static/emulator.js and tests/webui/test_refused_state_load.py. It goes in after OH-646 and OH-649. Nothing is left to do here until that file is free; then follow "To land it".

**Note 2026-12-30:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: nobody claims webui/static/emulator.js.
