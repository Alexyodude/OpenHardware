---
id: OH-666
title: The 8086's "not an address" stays after a Load has replaced the address
status: blocked
priority: P2
owner: worker/oh-666
created: '2026-12-26'
---

Found by OH-664's reviewer and played with the probe of tests/webui/test_run_loops.py on 2026-12-26, with and without OH-664's patch.

On the 8086, type zz into the memory address box (`#at` in webui/static/emulator.js): the note beside it reads "not an address". Press Load. The Load writes its sample's address, 0200, into the box and draws that memory, and the note still says "not an address", now of a good address. Only typing an address clears it: nothing in `loadSelected` touches `#memnote`.

The fix needs webui/static/emulator.js, which OH-536 claims (lent by OH-161). No claim is made here, because the claim check allows a file one open ticket. If it goes in after OH-664, the note is to be cleared where the Load writes the box.

Done when a test types a bad address, presses Load and finds the note empty, and fails without the fix.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-26:** Skipped, nothing written: the fix is in `loadSelected` of webui/static/emulator.js, which OH-536 still claims (in progress on 2026-12-26). Unclaimed files cannot do it rightly: a second listener on the Load button would also clear the note after a refused Load, whose box still holds the bad address. Once OH-536 is done: claim webui/static/emulator.js and tests/webui/test_run_loops.py, put the queued OH-664 patch in first (branch `oh-664-owner`, 196bc523), then clear `#memnote` where its `loadSelected` writes `#at`, inside `typed === before`.

**Note 2026-12-26:** Taken. webui/static/emulator.js is still claimed by OH-536 (lent by OH-161), so nothing is claimed here. The fix is built and tested in a copy outside the repository, on top of the local branch oh-664-owner, which holds the earlier patches waiting for the same file.

## Milestones

- [x] 1. A test types a bad address, presses Load, and finds the sample's address in the box and the note empty. It fails without the fix.
- [x] 2. A test finds that a refused Load leaves the bad address and its note, and so does a Load that keeps an address typed while it was out.
- [x] 3. In a real Chromium on the served page the note goes with the Load, and stays without the fix.
- [x] 4. The whole of tests/webui passes over the patches under this one, or fails only where that fails without this change.
- [x] 5. The other patches waiting for the same file still go on over it, or their conflicts are named in this ticket.
- [x] 6. An opus reviewer who did not write it approves the change.

## The fix

`loadSelected` empties `#memnote` in the same block that writes the sample's address into `#at`. Where the Load is refused, or keeps an address typed while it was out, it does not write the box, and the note stays with what is in it.

## What was checked

All on 2026-12-26, on the local branch `oh-666-owner`, commit a92f0b2d, over OH-664's 196bc523.

- Two new tests in tests/webui/test_run_loops.py. The first types a bad address before a Load, or while it is out, and fails without the fix: the box reads 0200 and the note "not an address". The second holds what the fix must leave alone, and passes without it. It fails when the note is cleared outside the block or before the request.
- The probe's address value now has the note after it, so a stray note fails the older tests of that value too.
- In a real Chromium on the page emulator_server.py serves: zz, then Load gives 0200 and no note with the fix, and 0200 with "not an address" without it. A refused Load keeps zz and the note in both. This ran on 0f17d4c4, whose emulator.js is the same; only the tests moved since.
- The whole of tests/webui passes, run in four parts: 1164 passed, 353 skipped, 9 expected failures. OH-664's ticket records 1162, 353 and 9 without this commit.
- check_deltas, check_banned_symbols, check_licenses, check_board_claims and check_facts pass in the copy. check_layering was skipped for want of PICSimLab's source. check_board_contract and check_part_schemas were not run.
- An opus reviewer who did not write it approved a92f0b2d. In 3998 random orders of typing, Load, Reset, refusals and late answers, the note and the box disagreed in 783 without the fix and in none with it. Its one optional remark is that the comment above `PROBE` still says "the address in the box" without the note. That was left, because OH-656 and others rewrite the same lines; the comment where the probe prints the value says it.

### What it does not cover

- A bad address typed while a Load is out is replaced when the Load answers, and its note goes with it. The box was replaced there before too: only good addresses are kept (OH-664).

### To land it

1. Land OH-664 and what is under it. Its ticket lists them, and the branch holds all of them.
2. Check that no other ticket claims webui/static/emulator.js (`tickets.py owner` on it; on 2026-12-26 OH-536 does, lent by OH-161), then `tickets.py set OH-666 --touch webui/static/emulator.js tests/webui/test_run_loops.py`.
3. Cherry-pick the last commit of the local branch `oh-666-owner`, a92f0b2d, or take the patch out of this file and `git apply --3way` it.
4. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

The other waiting patches were each tried over this one, with test_run_loops.py and test_refused_state_load.py run on the result:

- No conflict, and both files pass: OH-653 (`oh-658-over-653`) with OH-661 (fcafdf47) over it, OH-655 (`oh-655-over-650`), OH-656 (`oh-656-over-664`), OH-657 (f610177a) with OH-663 (`oh-663-over-664-r2`) over it, OH-659 (`oh-659-over-664`), OH-455, OH-471's part of emulator.js, and OH-591's patch.
- OH-662 (`oh-662-over-664`, over OH-656) conflicts in one place in the probe of test_run_loops.py: keep both sides, `refusing = false;` first. The local branch `oh-662-over-666` has it settled, and both files pass.
- OH-651 conflicts in emulator.js and test_refused_state_load.py, in the `finally` of a run and an opening comment, and not in this patch's lines. It was not resolved here, so OH-660, which stands on it, was not tried.
- OH-667 was still being written and was not tried.

### The patch

```diff
diff --git a/tests/webui/test_run_loops.py b/tests/webui/test_run_loops.py
index 21a8d7be..2f59b35a 100644
--- a/tests/webui/test_run_loops.py
+++ b/tests/webui/test_run_loops.py
@@ -150,7 +150,9 @@ const seen = [];
 for (const step of JSON.parse(MOVES)) {
   step.forEach(move);
   await quiet();
-  if (ASKED) seen.push([asked.splice(0), $("detail").textContent, $("at").value, askedAt]);
+  // The address in the box, with any note beside it.
+  const at = `${$("at").value} ${$("memnote").textContent}`.trim();
+  if (ASKED) seen.push([asked.splice(0), $("detail").textContent, at, askedAt]);
   else seen.push([out.length, !$("stop").disabled, $("registers").children
     .filter((cell) => cell.classes.includes("moved")).length]);
 }
@@ -161,7 +163,7 @@ console.log(JSON.stringify(seen));
 def play(tmp_path, *steps: list[str], asked: bool = False) -> list:
     """What `PROBE` prints for each step: [bursts out, running, registers marked],
     or with `asked` [what was asked of the 8086, the detail line, the address in
-    the box, the address last asked for]."""
+    the box and any note beside it, the address last asked for]."""
     node = shutil.which("node")
     if node is None:
         pytest.skip("no node on PATH; the run loop is the page's own JS")
@@ -238,6 +240,22 @@ def test_an_address_typed_before_the_samples_arrive_is_kept(tmp_path):
     assert seen == [[["load"], "", "300", "300"]], seen
 
 
+def test_a_load_clears_the_note_about_the_address_it_replaces(tmp_path):
+    """Typed before the Load is pressed, or while it is out (OH-666)."""
+    for moves in (["at zz"], ["load"]), (["hold load", "load", "at zz"], ["answer"]):
+        seen = play(tmp_path, *moves, asked=True)
+        assert [at for *_, at, _ in seen][-2:] == ["zz not an address", "0200"], (
+            moves, seen)
+
+
+def test_a_load_that_leaves_a_bad_address_leaves_its_note(tmp_path):
+    """It is refused, or an address was typed while it was out and a bad one after."""
+    for moves in ((["at zz"], ["refuse load", "load"]),
+                  (["hold load", "load", "at 300", "at zz"], ["answer"])):
+        seen = play(tmp_path, *moves, asked=True)
+        assert [at for *_, at, _ in seen][-2:] == ["zz not an address"] * 2, (moves, seen)
+
+
 def test_each_of_two_loads_keeps_only_an_address_typed_since_it(tmp_path):
     seen = play(tmp_path, ["click"], ["load", "at 300", "load"], ["answer"], asked=True)
     assert seen[-1] == [["load", "load"], "", "0200", "200"], seen
diff --git a/webui/static/emulator.js b/webui/static/emulator.js
index 74c0f716..f05e1178 100644
--- a/webui/static/emulator.js
+++ b/webui/static/emulator.js
@@ -1502,6 +1502,7 @@ async function loadSelected(press = 0) {
   if (typed === before) {
     watching = sample.watch;
     $("at").value = hex(watching, 4);
+    $("memnote").textContent = "";
   }
   previous = null;
   if (press >= lastLoaded) {
```

**Note 2026-12-26:** Blocked on OH-536, which claims webui/static/emulator.js (lent by OH-161). The fix is written, tested and approved: local branch `oh-666-owner`, commit a92f0b2d, files webui/static/emulator.js and tests/webui/test_run_loops.py. It goes in after OH-664. Nothing is left to do here until that file is free; then follow "To land it".

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-664 to be done, OH-557 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-664 to be done, OH-664 to stop claiming webui/static/emulator.js, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
