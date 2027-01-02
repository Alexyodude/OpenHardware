---
id: OH-667
title: An older state's failure replaces what a newer 8086 refusal says, and is then
  blanked
status: blocked
priority: P2
owner: worker/oh-667
created: '2026-12-26'
---

Found by OH-664 and played with the probe of tests/webui/test_run_loops.py on 2026-12-26, over OH-664's patch.

On the 8086, `refresh` in webui/static/emulator.js numbers the states it asks for, and OH-642 keeps a refusal's reason from the answer of an older one. An older one's failure is not kept from it. Press Run, then Reset, and let the run's burst be answered. While the state the run ends on is out, type 0300 and then 0310. Then the run's state is answered and the Reset refused, the state for 0300 fails, and the state for 0310 is answered. The detail line reads "reset refused", then the failure of 0300, then nothing, so why the Reset was refused is lost.

By reading: `refresh` sets `refused = question` on a failure even where `question` is lower than `refused`, which moves `refused` back, and throws, so `report` writes the older error over the newer.

It takes a refusal and a failure of the server together within milliseconds, so it is rare.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161), and goes in after OH-664. No claim is made here, because the claim check allows a file one open ticket.

Done when a test plays the order above and finds "reset refused" still shown at the end, and fails without the fix.

**Note 2026-12-26:** Skipped, nothing written: the fix is in `refresh` of webui/static/emulator.js, which OH-536 still claims (in progress on 2026-12-26). Once OH-536 is done: claim webui/static/emulator.js and tests/webui/test_run_loops.py and put the queued OH-664 patch in first (branch `oh-664-owner`, 196bc523). There the catch in `refresh` still sets `refused = question` and throws where `question` is lower than `refused`: such a failure should neither move `refused` back nor reach `report`. `runContinuously` reads the status of what `refresh` returns, and `latest` is unset until a state has been drawn.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-26:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of the local branch oh-664-owner, which holds the earlier patches waiting for the same file.

## Milestones

- [x] 1. A test plays the order above, for a refused Reset and a refused Load, and finds the reason still on the detail line at the end. It fails without the fix.
- [x] 2. A test finds that of two addresses whose states both fail, the newer one's failure stays, whichever fails last. It fails without the fix.
- [x] 3. A test finds that a run whose state fails after a newer address's still ends, and that the detail line says why.
- [x] 4. The whole of tests/webui passes over the patches under this one, or fails only where that fails without this change.
- [x] 5. The other patches waiting for the same file still go on over it, or their conflicts are named in this ticket.
- [x] 6. A reviewer who did not write it approves the change.

## The fix

In webui/static/emulator.js, two lines and their comments:

- `refresh` no longer moves `refused` back when a state older than the refusal shown fails.
- `report` does not write such a failure while that refusal is still on the detail line. Once a newer state has been drawn the refusal is gone, and the failure is written.

The older failure is still thrown, and not dropped in `refresh`, because a run has to end on it. That run's last redraw clears the newer refusal, and then its own failure is all that says why it ended.

### What was checked

All over the patches the branch `oh-664-owner` holds.

- tests/webui/test_run_loops.py: 15 passed, 3 of them new. With the page as it was, the tests of milestones 1 and 2 fail. The test of milestone 3 passes there too: it guards against dropping the failure.
- Mutations: 10, all caught by test_run_loops.py.
- Real Chromium on the served page, the order above. "reset refused" and "load refused" stay through the failure of 0300 and the answer of 0310, and a later address clears them. Without the fix the line read "300 failed", then nothing. Of 0300 and 0320 both failing, 0320's failure stays, where 0300's replaced it.
- The whole of tests/webui: 1165 passed, 353 skipped, 9 expected failures, none failed. That is OH-664's count and the three new tests. The skips are for tools and builds this copy does not have.
- check_deltas, check_banned_symbols, check_licenses, check_board_claims and check_facts pass. check_layering skips, having no PICSimLab source here; check_board_contract and check_part_schemas were not run.
- An opus reviewer who did not write it approved cf7aad06. They played about 106,000 random orders against the page without it: the same requests, and once all was answered no failure lost that was shown before. They asked for two small things, and 2c82586a is that commit with them: one word in the comment on `refused`, and a test of a run's last redraw that has the same number as the Reset refused just before it. They did not read it again, having said it needed no second review.

### What it does not cover

- When a run's state fails and an address's state typed before it then fails too, the line does not show the address's failure while the run's last redraw is out. After that redraw it shows the run's. The reviewer found this and advised no code for it.
- A failed Step or Run burst carries no number, so the answer of an older state can still clear its reason, as before. OH-663 is about that for a Step.

### To land it

1. Land OH-664 and all it stands on; its ticket lists them. The branch holds all of them.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-26 OH-536 does, lent by OH-161), then `tickets.py set OH-667 --touch webui/static/emulator.js tests/webui/test_run_loops.py`.
3. Cherry-pick the last commit of the local branch `oh-667-owner`, 2c82586a, or take the patch out of this file and `git apply --3way` it.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

How it goes with the other waiting patches, each put on after this one, with test_run_loops.py and test_refused_state_load.py passing:

- **OH-666** (a92f0b2d), **OH-653** (afe9ba43), **OH-655** (189bf2ac), **OH-659** (24f42b21), and OH-455's two commits (e20e61d9, 39f7bd4c) with OH-471's emulator.js part and OH-591's patch, go on without conflict.
- **OH-656** conflicts in a comment of test_run_loops.py only. The local branch `oh-656-over-667`, f7938abf, has it resolved. **OH-662** over that conflicts in the same comment: `oh-662-over-667`, 10ef3282.
- **OH-663** with OH-657 conflicts in test_run_loops.py only, and both sides are kept: `oh-663-over-667`, f198e095.
- **OH-661** with OH-653 conflicts in `report`, which both change: `oh-661-over-667`, 45b9f625, has this one's check first and then OH-661's `say`.
- **OH-651** conflicts in emulator.js and test_refused_state_load.py with and without this patch. It was not resolved here, so OH-660 over OH-651 was not tried.

They were tried in the groups named here, not all at once.

## The patch

```diff
diff --git a/tests/webui/test_run_loops.py b/tests/webui/test_run_loops.py
index 21a8d7be..f15c95af 100644
--- a/tests/webui/test_run_loops.py
+++ b/tests/webui/test_run_loops.py
@@ -1,6 +1,7 @@
 # OpenHardware — however the 8086's Run is pressed, one loop runs it (OH-652), and
 # a Step pressed after Reset or Load goes after it (OH-658). An address typed while
-# either is out is kept, and leaves the reason it is refused for (OH-664).
+# either is out is kept, and leaves the reason it is refused for (OH-664), and so
+# does the failure of a state asked for before that (OH-667).
 #
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
@@ -38,9 +39,9 @@ REPLACES = {"reset": "reset", "load": "load", "first load": "load"}
 #: coming, and "frame" lets them come again. "first load" is the load the page does
 #: on its own when it opens. "refuse reset" and "refuse load" refuse the next one,
 #: and "hold load" has the next answered as a burst is, as "hold state" has the next
-#: redraw's state. "at 300" types that address. With ASKED it prints instead what
-#: each move had the page ask of the 8086, the detail line, the address in the box,
-#: and the one last asked for.
+#: redraw's state. "refuse newest" refuses what was asked for last. "at 300" types
+#: that address. With ASKED it prints instead what each move had the page ask of the
+#: 8086, the detail line, the address in the box, and the one last asked for.
 PROBE = r"""
 import { readFileSync } from "node:fs";
 import vm from "node:vm";
@@ -98,10 +99,11 @@ const routes = {
       memory: { address: 512, bytes: [] } };
     // A Step asks for one byte first, which draws nothing.
     if (query.get("len") === "1") return state;
-    askedAt = Number(query.get("at")).toString(16);
+    const at = askedAt = Number(query.get("at")).toString(16);
     if (!holdState) return state;
     holdState = false;
-    return new Promise((answer) => out.push({ answer: () => answer(state) }));
+    return new Promise((answer, refuse) => out.push({ answer: () => answer(state),
+      refuse: () => refuse(new Error(`${at} refused`)) }));
   },
 };
 
@@ -129,6 +131,7 @@ const quiet = async () => {
 const move = (name) => {
   if (name === "answer") out.shift().answer();
   else if (name === "refuse") out.shift().refuse(new Error("refused"));
+  else if (name === "refuse newest") out.pop().refuse(new Error("refused"));
   else if (name === "hold") held = [];
   else if (name === "frame") { held.forEach(setImmediate); held = null; }
   else if (name === "click") $("run").click();
@@ -259,6 +262,44 @@ def test_an_address_typed_while_a_reset_or_load_waits_leaves_its_reason(tmp_path
                             [[], "", "400", "400"]], (button, seen)
 
 
+def test_an_older_state_that_fails_leaves_why_a_reset_or_load_was_refused(tmp_path):
+    """Two addresses typed while the state a run ends on is out. The first one's
+    state fails and the second one's is answered, once the reason is shown."""
+    for button, work in REPLACES.items():
+        seen = play(tmp_path, ["click"], [f"refuse {work}", button],
+                    ["hold state", "answer"], ["hold state", "answer"],
+                    ["hold state", "at 300"], ["hold state", "at 310"],
+                    ["answer"], ["refuse"], ["answer"], ["at 400"], asked=True)
+        assert [detail for _, detail, *_ in seen[6:]] == [f"{work} refused"] * 3 + [""], (
+            button, seen)
+
+
+def test_of_two_states_that_fail_the_newer_ones_failure_stays(tmp_path):
+    """Whichever fails last, and past the answer to one asked for between them."""
+    asks = [["hold state", f"at {at}"] for at in ("300", "310", "320")]
+    seen = play(tmp_path, *asks, ["refuse"], ["refuse"], ["refuse"], asked=True)
+    assert [detail for _, detail, *_ in seen[3:]] == [
+        "300 refused", "310 refused", "320 refused"], seen
+    seen = play(tmp_path, *asks, ["refuse newest"], ["refuse"], ["answer"], asked=True)
+    assert [detail for _, detail, *_ in seen[3:]] == ["320 refused"] * 3, seen
+
+
+def test_a_run_ended_by_an_older_state_that_fails_says_why(tmp_path):
+    """The redraw it ends on clears the newer failure, so its own is written."""
+    moves = [["click"], ["answer"], ["hold state", "answer"], ["hold state", "at 300"],
+             ["refuse newest"], ["hold state", "refuse"], ["answer"]]
+    seen = play(tmp_path, *moves, asked=True)
+    assert [detail for _, detail, *_ in seen[4:]] == [
+        "300 refused", "300 refused", "200 refused"], seen
+    assert [going for _, going, _ in play(tmp_path, *moves)[4:]] == [True, True, False]
+    # And where that redraw is numbered as the Reset refused just before it was.
+    seen = play(tmp_path, ["click"], ["refuse reset", "reset"], ["click"],
+                ["hold state", "answer"], ["hold state", "answer"], ["answer"],
+                ["hold state", "refuse"], ["answer"], asked=True)
+    assert [detail for _, detail, *_ in seen[5:]] == [
+        "reset refused", "reset refused", "200 refused"], seen
+
+
 def test_a_run_ended_with_its_burst_out_gives_way_to_the_next(tmp_path):
     """Its burst's answer is drawn, and it neither asks again nor ends the new
     run, nor leaves a snapshot for the new run to mark registers against."""
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index 74c0f716..4e7197c8 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -223,7 +223,7 @@ let panes = "i8086";
  *  the latest asked for of those that have been. The answers can come in any
  *  order, and one asked for before what is drawn may be a state the 8086 has
  *  left, or of an address no longer watched (OH-626). `latest` is the state
- *  drawn, and `refused` the question refused last, whose error the detail line
+ *  drawn, and `refused` the latest question refused, whose error the detail line
  *  has (OH-642). A refused Reset or Load counts as the next question, so what was
  *  asked while it was out leaves its error there (OH-664). */
 let asked = 0;
@@ -247,8 +247,10 @@ async function refresh(rememberPrevious = true) {
     // 8086 state, so neither is an error. A run goes by the newer state.
     if (panes !== "i8086") return null;
     if (question < drawn) return latest;
-    refused = question;
-    throw error;
+    // Nor does an older failure take the detail line from a newer refusal; see
+    // `report`. It is still thrown, as a run ends on it (OH-667).
+    refused = Math.max(refused, question);
+    throw Object.assign(error, { question });
   }
   // And a board can have been drawn while the answer was on its way (OH-624).
   if (panes !== "i8086") return null;
@@ -1643,6 +1645,9 @@ function wire() {
 }
 
 function report(error) {
+  // A state older than the refusal shown failed. Once a newer one has been drawn
+  // that refusal is gone, and this may be all that says why a run ended (OH-667).
+  if (error.question < refused && refused > drawn) return;
   $("detail").textContent = String(error.message || error);
 }
 
```

**Note 2026-12-26:** Blocked on OH-536, which claims webui/static/emulator.js (lent by OH-161). The fix is written, tested and approved: local branch `oh-667-owner`, commit 2c82586a, files webui/static/emulator.js and tests/webui/test_run_loops.py. It goes in after OH-664. Nothing is left to do here until that file is free; then follow "To land it".

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-664 to be done, OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-664 to be done, OH-664 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
