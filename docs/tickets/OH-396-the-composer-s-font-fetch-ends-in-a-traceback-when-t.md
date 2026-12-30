---
id: OH-396
title: The composer's font fetch ends in a traceback when the server closes the connection
  partway
status: blocked
priority: P2
owner: oh-396-worktree
created: '2026-12-24'
---

Found under OH-393. That ticket's patch makes `main()` in `tools/compose_board_3d.py` catch `OSError` around `fetch_newstroke()`, which covers a server that cannot be reached and one that goes silent. A server that states a length and closes the connection before sending that much raises `http.client.IncompleteRead`, an `HTTPException` and not an `OSError`, so it still ends the run in a traceback with no board composed.

Seen on 2026-12-24 with `NEWSTROKE` pointed at a local plain-http server that stated 210057 bytes, sent 3 and closed: `IncompleteRead(3 bytes read, 210054 more expected)`, with OH-393's patch and without it.

The fix is to catch `http.client.HTTPException` there as well. Done when `test_a_font_server_that_fails_or_goes_silent_does_not_stop_the_run` in `tests/rules/test_compose_board_3d.py` has a case whose `read()` raises `IncompleteRead`, which fails without the fix.

Waits for OH-393, which brings that test, for OH-199, which claims `tools/compose_board_3d.py`, and for OH-397, which claims `tests/rules/test_compose_board_3d.py`; claim both files when those tickets are done. The fix is written and waits below as a patch.

## Milestones

- [x] 1. The font test has a case whose `read()` raises `IncompleteRead`: it fails with a traceback on master with OH-393's patch, and passes with the fix.
- [x] 2. A real local server that states a length and closes partway ends in the "not fetched" line with the fix, and in a traceback without it.
- [x] 3. `tests/rules/test_compose_board_3d.py` and every row of `tools/checkall.py` are as on master with the fix, but for the claim check on the files OH-199 and OH-397 hold.
- [x] 4. The patch in this ticket applies with `git apply -3` to origin/master after OH-393's, with OH-390's in either order.
- [ ] 5. The change is on origin/master, once OH-199 lets go of `tools/compose_board_3d.py`, OH-397 lets go of its test file and OH-393 has landed, and the test passes there.

**Note 2026-12-24:** Skipped by the batch-oh-396 small-ticket run and raised to P2: the fix is in main() of tools/compose_board_3d.py, which OH-199 (in progress) claims, and the test this ticket extends is not on master yet, since OH-393 (blocked on the same file) brings it. Nothing was edited. tests/rules/test_compose_board_3d.py was unclaimed when read.

**Note 2026-12-24:** Taken. OH-199 (in progress) still claims tools/compose_board_3d.py and OH-393 (blocked) has not landed, so neither file is claimed or edited here. The fix is built and tested on a scratch clone, on top of OH-393's patch.

**Note 2026-12-24:** Milestone 1: on master with OH-393's patch the new case ends
in `IncompleteRead`; with the fix it passes. Milestone 2: a local plain-http
server that stated 210057 bytes, sent 3 and closed ended `main` in the same
exception without the fix. With it `main` printed "newstroke not fetched from
...: IncompleteRead(3 bytes read, 210054 more expected)", went on to compose, and
left no archive behind.

**Note 2026-12-24:** Milestone 3: with the cores built every test passes, and so
does every other row of `tools/checkall.py`, but for the three that need
PICSimLab's source, which were skipped. In a clone with no built core, five tests in
`tests/webui/test_board_catalogue.py` fail on master and with the fix alike, so run
`python tools/build_core.py` first. Milestone 4: checked on affd478c. A read-only
review by a second agent approved the patch; its two wording points are in it.

**Note 2026-12-24:** Landing came back: the fix is in `tools/compose_board_3d.py`,
which OH-199 claims, and its test extends one that OH-393 has yet to land, so the
patch below waits. Whoever lands OH-393 can land this straight after it.

**Note 2026-12-24:** OH-397 claimed `tests/rules/test_compose_board_3d.py` while
this was in hand, so this waits for it as well. A second review found that; the
patch applies after OH-393's on 57c7ba1e, which is before OH-397's change.

## To land it

1. When OH-199 no longer claims `tools/compose_board_3d.py`, OH-397 no longer claims
   `tests/rules/test_compose_board_3d.py` and OH-393 is done,
   `start` this ticket, which leaves it `blocked`, and then run `python
   tools/tickets.py set OH-396 --status in-progress --touch
   tools/compose_board_3d.py tests/rules/test_compose_board_3d.py`.
2. Apply the patch below from the repository root with `git apply -3`. It needs
   OH-393's patch under it, and applied with OH-390's before or after it.
3. Run `python tools/build_core.py`, `pytest tests/rules/test_compose_board_3d.py`,
   then `python tools/checkall.py`.
4. Push, tick milestone 5, and set the ticket done.

## The patch

```diff
diff --git a/tests/rules/test_compose_board_3d.py b/tests/rules/test_compose_board_3d.py
index 0768043b..91d45ed2 100644
--- a/tests/rules/test_compose_board_3d.py
+++ b/tests/rules/test_compose_board_3d.py
@@ -10420,9 +10420,11 @@ def test_a_font_server_that_fails_or_goes_silent_does_not_stop_the_run(
     """**A silent wiki costs the lettering and not the run** (OH-393).
     `urlopen` wraps a failure to connect in `URLError` and nothing later, so
     a server that takes the request and never answers it, or stops partway
-    through the file, raises a bare `TimeoutError`. Each of the three is named
-    with the font's address, leaves no archive behind, and the boards still
-    compose."""
+    through the file, raises a bare `TimeoutError`. One that states a
+    length and closes the connection short of it raises `IncompleteRead`,
+    which is no `OSError` (OH-396). Each of the four is named with the font's
+    address, leaves no archive behind, and the boards still compose."""
+    import http.client
     import io
     import urllib.error
 
@@ -10430,6 +10432,10 @@ def test_a_font_server_that_fails_or_goes_silent_does_not_stop_the_run(
         def read(self, *_args):
             raise TimeoutError("timed out")
 
+    class ClosesPartway(io.BytesIO):
+        def read(self, *_args):
+            raise http.client.IncompleteRead(b"abc", 210054)
+
     def never_answers(url, timeout=None):
         raise TimeoutError("timed out")
 
@@ -10441,7 +10447,9 @@ def test_a_font_server_that_fails_or_goes_silent_does_not_stop_the_run(
     for urlopen, said in (
             (unreachable, "<urlopen error no route to host>"),
             (never_answers, "timed out"),
-            (lambda url, timeout=None: StopsPartway(), "timed out")):
+            (lambda url, timeout=None: StopsPartway(), "timed out"),
+            (lambda url, timeout=None: ClosesPartway(),
+             "IncompleteRead(3 bytes read, 210054 more expected)")):
         composed = []
         monkeypatch.setattr(compose.urllib.request, "urlopen", urlopen)
         monkeypatch.setattr(compose, "compose",
diff --git a/tools/compose_board_3d.py b/tools/compose_board_3d.py
index 5c76b4e8..d024506d 100644
--- a/tools/compose_board_3d.py
+++ b/tools/compose_board_3d.py
@@ -84,6 +84,7 @@ import argparse
 import dataclasses
 import functools
 import hashlib
+import http.client
 import itertools
 import math
 import pathlib
@@ -7826,8 +7827,9 @@ def main(argv: list[str] | None = None) -> int:
         try:
             fetch_newstroke()
         # `OSError` and not only its `URLError`: a server that connects and
-        # then goes silent raises a bare `TimeoutError` (OH-393).
-        except OSError as exc:
+        # then goes silent raises a bare `TimeoutError` (OH-393). One that
+        # closes partway raises `IncompleteRead`, which is no `OSError` (OH-396).
+        except (OSError, http.client.HTTPException) as exc:
             print(f"newstroke not fetched from {NEWSTROKE[0]}: {exc}")
 
     total = 0
```

**Note 2026-12-31:** Still waiting, per MOI's blocked sweep: it waits on OH-393 to be done, OH-536 to stop claiming tools/compose_board_3d.py, OH-536 to stop claiming tests/rules/test_compose_board_3d.py, and nothing new on that has been written on the ticket since 2026-12-24. The sweep rechecks it on 2027-01-07; if that is not what blocks it, add a note saying what does.
