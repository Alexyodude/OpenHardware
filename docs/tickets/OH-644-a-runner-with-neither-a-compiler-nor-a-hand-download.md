---
id: OH-644
title: A runner with neither a compiler nor a hand download names only the compiler's
  boards in the committed-board-files skip
status: blocked
priority: P2
owner: session/oh-644
created: '2026-12-25'
---

Found by OH-610, carried by OH-643. tests/rules/test_import_pindefs.py::test_the_committed_board_files_match_the_generator raises the compiler skip before the unfetched one, so on a runner with neither, the skip line names only the boards left out for the compiler and not the ones left out for want of a download. The skip should name both. OH-536 claimed the file when this was filed.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by the batch-oh-644 worker, set open at P2. The fix is wholly in tests/rules/test_import_pindefs.py (test_the_committed_board_files_match_the_generator and its two _skip_the_* helpers), which OH-536 holds in progress, so it waits until OH-536 gives that file back. No branch and no code. The shape: build one message from unread and unfetched and call pytest.skip once, naming both, in that test and in test_the_real_tree_never_resolves_a_pad_from_nothing, which raises the two skips in the same order.

## Milestones

- [x] 1. A test that leaves boards out for both reasons at once finds both sets of boards, and both commands that would read them, in the one skip of `test_the_committed_board_files_match_the_generator` and of `test_the_real_tree_never_resolves_a_pad_from_nothing`. It needs no fetch and no compiler, and fails without the fix.
- [x] 2. With the fetched packages on disk, no hand download and no arm-none-eabi-g++, `pytest -rs` prints both sets of boards for those two tests.
- [x] 3. tests/rules/test_import_pindefs.py and test_import_pindefs_captions.py give the same results with the fix as without it, but for the new test and the skips' words.
- [x] 4. A reviewer who did not write it approves the change.
- [x] 5. The fix is on origin/master, or is in this ticket as a patch that applies to it, with the ticket it waits for named.

**Note 2026-12-25:** The fix is written and reviewed, and waits for OH-536 alone, which is in progress and claims tests/rules/test_import_pindefs.py, the only file it changes. The commit is 6b852f60 on the local branch `oh-644-owner`; the same diff is below. `_skip_the_unread` takes both lists and skips once, and `_skip_the_unfetched` is gone. Measured in a clone with third_party/bsp, no download and no PlatformIO arm-none-eabi-g++: before, both tests named the KB2040 and the Glyph Mini RP2040 alone; now both also name the 26 boards without their download, and how to get each. The two pindefs files go from 112 passed, 50 skipped to 113 passed, 50 skipped, the one more being the new test, and every other test has the outcome it had. The new test fails with either caller put back to two skips. A sonnet reviewer approved it. The patch also applies to OH-536's own version of the file (local branch `oh-536-snap5`).

To land once OH-536 is done: claim tests/rules/test_import_pindefs.py, `git apply --3way` the diff, check that OH-536 added no new call to `_skip_the_unfetched`, and run tests/rules/test_import_pindefs.py and tests/rules/test_import_pindefs_captions.py.

```diff
diff --git a/tests/rules/test_import_pindefs.py b/tests/rules/test_import_pindefs.py
index f12439a8..f04cc284 100644
--- a/tests/rules/test_import_pindefs.py
+++ b/tests/rules/test_import_pindefs.py
@@ -677,8 +677,7 @@ def test_the_real_tree_never_resolves_a_pad_from_nothing():
             else:
                 assert pad["index"] is None
                 assert "reason" in pad, f"{name} {pad['label']} is null with no reason"
-    _skip_the_unread(unread)
-    _skip_the_unfetched(unfetched)
+    _skip_the_unread(unread, unfetched)
 
 
 def _unread_without_a_compiler() -> list[str]:
@@ -691,12 +690,19 @@ def _unread_without_a_compiler() -> list[str]:
             if any(source.reads_checkout for source in BOARDS[name].sources)]
 
 
-def _skip_the_unread(unread: list[str]) -> None:
-    """A skip naming the boards left out and the command that would read them."""
+def _skip_the_unread(unread: list[str], unfetched: dict[str, list[str]] | None = None) -> None:
+    """One skip naming every board left out, for want of the compiler
+    (`unread`) or of a download (`unfetched`), and how to get each. One,
+    because `pytest.skip` ends the test: a second would never be raised."""
+    left_out = []
     if unread:
-        pytest.skip(f"SKIPPED for {unread} only, every other board checked: no "
-                    f"arm-none-eabi-g++ installed; pio pkg install --global --tool "
-                    f"{pindefs._PICO_COMPILERS['arm-none-eabi-g++']}")
+        left_out.append(f"{unread}: no arm-none-eabi-g++ installed; pio pkg install "
+                        f"--global --tool {pindefs._PICO_COMPILERS['arm-none-eabi-g++']}")
+    if unfetched:
+        hows = sorted({how for hows in unfetched.values() for how in hows})
+        left_out.append(f"{sorted(unfetched)}: {hows}")
+    if left_out:
+        pytest.skip(f"SKIPPED, every other board checked. {'. '.join(left_out)}")
 
 
 def _unfetched() -> dict[str, list[str]]:
@@ -718,13 +724,6 @@ def _unfetched() -> dict[str, list[str]]:
     return missing
 
 
-def _skip_the_unfetched(unfetched: dict[str, list[str]]) -> None:
-    """A skip naming the boards left out for want of a download, and each one."""
-    if unfetched:
-        pytest.skip(f"SKIPPED for {sorted(unfetched)} only, every other board "
-                    f"checked: {sorted({how for hows in unfetched.values() for how in hows})}")
-
-
 def test_a_board_the_registry_does_not_know_is_an_error():
     with pytest.raises(PindefError) as caught:
         resolve("Arduino Uno")
@@ -1156,6 +1155,28 @@ def test_the_fetch_skip_names_only_the_packages_its_caller_reads(tmp_path, monke
     assert "seeed-samd" in message and "arduino-esp32" in message
 
 
+def test_a_board_left_out_for_either_reason_is_named_in_the_one_skip(monkeypatch):
+    """OH-644: with neither the compiler nor a download, the compiler's skip
+    was raised first and the boards without their download went unnamed.
+    Every board is left out here, so nothing is read and nothing need be
+    fetched."""
+    import sys
+
+    module = sys.modules[__name__]
+    compiled, *downloaded = sorted(BOARDS)
+    monkeypatch.setattr(module, "_needs_the_fetched_packages", lambda *packages: None)
+    monkeypatch.setattr(module, "_unread_without_a_compiler", lambda: [compiled])
+    monkeypatch.setattr(module, "_unfetched",
+                        lambda: {name: ["cad: how to get it"] for name in downloaded})
+    for whole_tree in (test_the_committed_board_files_match_the_generator,
+                       test_the_real_tree_never_resolves_a_pad_from_nothing):
+        with pytest.raises(pytest.skip.Exception) as caught:
+            whole_tree()
+        message = str(caught.value)
+        for said in (*BOARDS, "toolchain-gccarmnoneeabi", "cad: how to get it"):
+            assert said in message, (whole_tree.__name__, said)
+
+
 #: ` @ 0a2e408` in a citation, and the `revision` field of a board file's
 #: `pindefs.packages`. Blanked before the two comparisons below.
 _CITED_REVISION = re.compile(r" @ [0-9a-f]{4,40}\b")
@@ -1294,7 +1315,7 @@ def test_the_committed_modules_match_the_generator():
         assert _pins_only(text[start:stop]) == _pins_only(
             pindefs.render_header(pindefs.header_table(chip))
         ), chip
-    _skip_the_unfetched(left_out)
+    _skip_the_unread([], left_out)
 
 
 def test_the_committed_board_files_match_the_generator():
@@ -1315,8 +1336,7 @@ def test_the_committed_board_files_match_the_generator():
         assert _document_pins_only(pindefs.filled_board(name)) == _document_pins_only(
             on_disk
         ), name
-    _skip_the_unread(unread)
-    _skip_the_unfetched(unfetched)
+    _skip_the_unread(unread, unfetched)
 
 
 def test_every_registered_board_file_carries_the_join():
```

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-536 to stop claiming tests/rules/test_import_pindefs.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
