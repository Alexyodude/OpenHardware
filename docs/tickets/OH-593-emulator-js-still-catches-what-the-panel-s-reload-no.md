---
id: OH-593
title: emulator.js still catches what the panel's reload no longer throws
status: done
priority: P2
owner: worker/oh-593
created: '2026-12-25'
touches:
- tests/webui/test_bench_board_change.py
- webui/static/emulator.js
---

Since OH-556, window.boardPins.reload logs what it throws and resolves. So the .catch(() => {}) on it in webui/static/emulator.js never runs: one after the start-up board lookup, one in the board picker's change listener. The comment over the picker listener still says the error is swallowed like the start-up call's, which is no longer true. Done when both catches and that comment say what now happens, with the node tests of tests/webui/test_bench_board_change.py and test_emulator.py passing.

**Note 2026-12-25:** The fix is in webui/static/emulator.js, which OH-536 (in progress) claims, so the claim check refuses it here and touches is empty. Claim it once OH-536 is done.

**Note 2026-12-25:** Skipped by batch worker/batch-oh-568, no code changed. The only file to change, webui/static/emulator.js, is still OH-536's (in progress), read with tickets owner today. The two .catch(() => {}) calls on window.boardPins.reload and the comment over the board picker's listener are still there.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## The patch

It takes both catches off, corrects the comment over the picker's listener, and drops the `dropped` step of tests/webui/test_bench_board_change.py, which stood for those two catches. Apply it with `git apply --3way`.

```diff
diff --git a/tests/webui/test_bench_board_change.py b/tests/webui/test_bench_board_change.py
index 0914aad6..3121d7ab 100644
--- a/tests/webui/test_bench_board_change.py
+++ b/tests/webui/test_bench_board_change.py
@@ -52,9 +52,8 @@ export async function load(url, context, next) {
 """
 
 #: `steps` is a list of `[verb, argument]`: `pick` chooses a board and leaves
-#: what the call throws uncaught, as the load paths in `emulator.js` do,
-#: `dropped` drops it, as the picker's listener and the start-up lookup there
-#: do, `answer` answers that board's oldest pins request and
+#: what the call throws uncaught, as `emulator.js` does,
+#: `answer` answers that board's oldest pins request and
 #: waits for the drawing it was for, and `poll` has the board state answer
 #: those pins and paints it, calling the panel as `emulator.js` does. The state
 #: names the board the session runs, or the board given after the pins.
@@ -156,10 +155,6 @@ for (const [verb, what, board = runs] of given.steps) {
     document.getElementById("board-pick").value = what;
     (drawing[what] ??= []).push(window.boardPins.reload());
   }
-  if (verb === "dropped") {
-    document.getElementById("board-pick").value = what;
-    (drawing[what] ??= []).push(window.boardPins.reload().catch(() => {}));
-  }
   if (verb === "answer") {
     held[what].shift()();
     await drawing[what].shift();
@@ -469,13 +464,11 @@ def test_a_retry_that_cannot_redraw_the_board_says_so(tmp_path):
 
 
 def test_a_redraw_asked_for_from_outside_the_panel_logs_what_it_cannot_do(tmp_path):
-    """**The start-up lookup and the picker in `emulator.js` drop what
-    `reload` throws**, so a board that could not be drawn said nothing there
-    (OH-556). Its other calls catch nothing, so what the panel has logged must
-    not reach them to be printed a second time: the call resolves."""
-    for verb in ("dropped", "pick"):
-        after = run_page(tmp_path, [
-            [verb, OLD], ["break", None], ["answer", OLD], ["warned", None],
-        ])
-        said = [line for line in after[-1] if "no element" in line]
-        assert len(said) == 1, (verb, after)
+    """**No call of `reload` in `emulator.js` catches what it throws**
+    (OH-593), so the panel logs a board that could not be drawn (OH-556), once,
+    and the call resolves: thrown on, it would be printed a second time."""
+    after = run_page(tmp_path, [
+        ["pick", OLD], ["break", None], ["answer", OLD], ["warned", None],
+    ])
+    said = [line for line in after[-1] if "no element" in line]
+    assert len(said) == 1, after
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index 232e89e9..4b4f9fe2 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -479,7 +479,7 @@ function fillBoardPicker(boards) {
     .then((view) => { if (view.board) select.value = view.board; })
     .then(() => reflectBuildability())
     .catch(() => {})
-    .finally(() => window.boardPins?.reload().catch(() => {}));
+    .finally(() => window.boardPins?.reload());
 }
 
 /** Which of the three facts is missing, said as the reason it is not runnable.
@@ -1372,12 +1372,11 @@ function wire() {
   // load. Where a board's pads are does not depend on what is running on it,
   // and a reader who picks a board expects to see one.
   //
-  // Swallowed like the panel's own start-up call, and for the same reason:
-  // there is nothing to report to, `reload` puts any refusal in its own
-  // caption, and a board that cannot be drawn is not an error in the picker.
+  // Nothing is caught here, nor at the start-up call in `fillBoardPicker`: the
+  // panel's `reload` logs what it throws and resolves (OH-556).
   $("board-pick").addEventListener("change", () => {
     reflectBuildability();
-    window.boardPins?.reload().catch(() => {});
+    window.boardPins?.reload();
   });
   $("board-step").addEventListener("click", () =>
     stepLoadedBoard().catch((error) => boardSays($("board-report").textContent, String(error.message || error))));
```

## Milestones

- [x] 1. A patch that takes both catches off `window.boardPins.reload` in `webui/static/emulator.js`, and corrects the comment over the picker's listener, is written and applies to origin/master
- [x] 2. With the patch, tests/webui/test_bench_board_change.py, test_emulator.py and test_board3d.py pass, and a start-up lookup and a pick whose redraw fails each log once and leave no unhandled rejection
- [x] 3. A reviewer who did not write the patch approves it
- [x] 4. The change is on origin/master, in `webui/static/emulator.js`

**Note 2026-12-25:** Milestones 1 to 3 ticked; blocked on OH-536, which holds webui/static/emulator.js and is in progress. 1: the patch, read back out of this ticket, applies to master. 2: with it the three test files give 204 passed and 6 skipped; in Chromium, with a pins answer that makes the redraw throw, the start-up lookup and a pick each log one line and leave no unhandled rejection, as on master. With the panel's own catch in redraw() taken out, the same check gives one unhandled rejection and no log line for each, and test_bench_board_change.py fails. No test fails without the patch, because nothing a reader sees changes. 3: an architect reviewer approved it.

**Note 2026-12-25:** To finish, once OH-536 is done or gives webui/static/emulator.js up: claim it with tickets set --touch, apply the patch, run the three test files (build the cores first), land, tick 4 and set this done. The test half needs tests/webui/test_bench_board_change.py, which OH-597 (open) claims: if it still does, land only the emulator.js half, which passes the same tests alone, and leave the test half to a ticket after OH-597. The emulator.js half also applies as it is on the branches oh-503-owner, oh-511-owner, oh-528-owner and oh-471-owner; on oh-547-owner, oh-549-owner, oh-557-owner and oh-455-over-547 plain git apply refuses it, so make the same three edits by hand. Any of those tickets may take it along.

**Note 2026-12-29:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: nobody claims webui/static/emulator.js.

**Note 2026-12-30:** OH-597 is done, so the test half is claimed now. OH-511 holds webui/static/emulator.js on master since 2026-12-30 and is landing; this ticket claims the file once OH-511 is done. The patch still applies to master.

**Note 2026-12-30:** The patch above is applied: both catches and the old comment are gone, and test_bench_board_change.py lost its dropped step. An architect reviewer approved it again. The three test files pass (208 passed, 6 skipped), as do eight others that read emulator.js; with the panel's own catch taken out, two tests of test_bench_board_change.py fail.

**Note 2026-12-30:** Landed on master as a1d31fdf (OH-593).
