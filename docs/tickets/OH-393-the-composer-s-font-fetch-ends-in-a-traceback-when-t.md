---
id: OH-393
title: The composer's font fetch ends in a traceback when the author's wiki connects
  and goes silent
status: blocked
priority: P2
owner: oh-393-worktree
created: '2026-12-24'
---

Found under OH-390. `main()` in `tools/compose_board_3d.py` fetches the
newstroke font before composing and catches `urllib.error.URLError`, so that a
wiki that does not answer leaves each KiCad board with text SKIPPED and the
rest compose. `urlopen` wraps only a failure to connect or to send in
`URLError`, and a TLS handshake that never finishes is one of those. A server
that finishes the handshake and then sends nothing, or stops partway through the
file, raises a bare `TimeoutError`, which goes past the `except` and ends the run
in a traceback with no board composed.

Seen on 2026-12-24 by pointing `NEWSTROKE` at a local plain-http socket that
accepts and never answers, with `FETCH_TIMEOUT_S` at 1: `main` raised
`TimeoutError: timed out`. The address it really uses is https, so `urlopen` was
also run against a local TLS server: silent after the handshake, and stopped
partway through the body, each raised `TimeoutError`; no handshake at all raised
`URLError`.

The fix is to catch `OSError` there, which both are. Done when a test in
`tests/rules/test_compose_board_3d.py` that raises `TimeoutError` from `urlopen`
shows `main` naming the fetch and going on; it fails today.

Waits for OH-199, which claims `tools/compose_board_3d.py`; claim that file and
`tests/rules/test_compose_board_3d.py` once it is done. The fix is written and
waits below as a patch.

## Milestones

- [x] 1. A test runs `main` with `urlopen` raising `TimeoutError`, on connecting and partway through the body: it fails with a traceback on today's master, and with the fix `main` names the fetch and goes on to compose.
- [x] 2. A real local server that accepts and goes silent, and one that stops partway, each end in the "not fetched" line with the fix and not a traceback.
- [x] 3. `tests/rules/test_compose_board_3d.py` and every row of `tools/checkall.py` are as on master with the fix, but for the claim check on the file OH-199 holds.
- [ ] 4. The change is on origin/master, once OH-199 lets go of `tools/compose_board_3d.py`, and the test passes there.

**Note 2026-12-24:** Skipped by the batch-oh-393 small-ticket run and raised to P2: the fix is in main() of tools/compose_board_3d.py, which OH-199 (in progress) claims, so it cannot be landed now. Nothing was edited. tests/rules/test_compose_board_3d.py was unclaimed when read (OH-392 is done). The except is the one around fetch_newstroke() in main(); OH-390's waiting patch does not change it.

**Note 2026-12-24:** Taken. OH-199 (in progress) still claims
`tools/compose_board_3d.py`, so the fix was built and tested on a scratch clone of
master at 0f65f9ee. `tools/tickets.py` has no milestone command, so the milestones
are the list above.

**Note 2026-12-24:** Milestone 1: against master's composer the new test ends in
`TimeoutError`; with the fix it passes. Its third case is an unreachable server,
so catching `TimeoutError` alone fails it, as catching `URLError` alone does.
Milestone 2: local plain-http servers, one silent and one that stopped after 3
bytes, each raised `TimeoutError` out of master's `main`, and with the fix each
printed "newstroke not fetched from ..." and went on to compose. Milestone 3:
`tools/checkall.py` passed but for the claim check, and its three rows that need
PICSimLab's source were skipped, there being none here. OH-396 is what is left: a
server that closes the connection partway raises `IncompleteRead`, which is not
an `OSError`.

**Note 2026-12-24:** Landing came back: the fix is in `tools/compose_board_3d.py`,
which OH-199 claims, and borrowing it is the owner's to allow, so the patch below
waits.

## To land it

1. When OH-199 no longer claims `tools/compose_board_3d.py`, `start` this ticket,
   which leaves it `blocked`, and then run `python tools/tickets.py set OH-393
   --status in-progress --touch tools/compose_board_3d.py
   tests/rules/test_compose_board_3d.py`. Both paths go after one `--touch`; a
   second one replaces the first.
2. Apply the patch below from the repository root with `git apply -3`. It applied
   cleanly with OH-390's waiting patch, in either order.
3. Run `pytest tests/rules/test_compose_board_3d.py`, then `python tools/checkall.py`.
4. Push, tick milestone 4, and set the ticket done.

## The patch

```diff
diff --git a/tests/rules/test_compose_board_3d.py b/tests/rules/test_compose_board_3d.py
index 59169704..0768043b 100644
--- a/tests/rules/test_compose_board_3d.py
+++ b/tests/rules/test_compose_board_3d.py
@@ -10415,6 +10415,44 @@ def test_a_run_of_the_tool_fetches_the_font_before_it_composes(monkeypatch):
     assert calls == ["fetch", board], calls
 
 
+def test_a_font_server_that_fails_or_goes_silent_does_not_stop_the_run(
+        tmp_path, monkeypatch, capsys):
+    """**A silent wiki costs the lettering and not the run** (OH-393).
+    `urlopen` wraps a failure to connect in `URLError` and nothing later, so
+    a server that takes the request and never answers it, or stops partway
+    through the file, raises a bare `TimeoutError`. Each of the three is named
+    with the font's address, leaves no archive behind, and the boards still
+    compose."""
+    import io
+    import urllib.error
+
+    class StopsPartway(io.BytesIO):
+        def read(self, *_args):
+            raise TimeoutError("timed out")
+
+    def never_answers(url, timeout=None):
+        raise TimeoutError("timed out")
+
+    def unreachable(url, timeout=None):
+        raise urllib.error.URLError("no route to host")
+
+    board = compose.COMPOSITIONS[0].board
+    monkeypatch.setattr(compose, "FONT_CACHE", tmp_path)
+    for urlopen, said in (
+            (unreachable, "<urlopen error no route to host>"),
+            (never_answers, "timed out"),
+            (lambda url, timeout=None: StopsPartway(), "timed out")):
+        composed = []
+        monkeypatch.setattr(compose.urllib.request, "urlopen", urlopen)
+        monkeypatch.setattr(compose, "compose",
+                            lambda spec, deflection, check: composed.append(spec.board) or 0)
+        assert compose.main(["--check", "--board", board]) == 0
+        out = capsys.readouterr().out
+        assert f"newstroke not fetched from {compose.NEWSTROKE[0]}: {said}" in out, out
+        assert composed == [board], composed
+        assert not list(tmp_path.iterdir()), list(tmp_path.iterdir())
+
+
 # --- OH-216: the header pads a model is set by --------------------------------
 
 
diff --git a/tools/compose_board_3d.py b/tools/compose_board_3d.py
index 7c6dc030..5c76b4e8 100644
--- a/tools/compose_board_3d.py
+++ b/tools/compose_board_3d.py
@@ -89,7 +89,6 @@ import math
 import pathlib
 import re
 import sys
-import urllib.error
 import urllib.request
 from collections.abc import Sequence
 from fractions import Fraction
@@ -7826,7 +7825,9 @@ def main(argv: list[str] | None = None) -> int:
     if newstroke_font() is None:
         try:
             fetch_newstroke()
-        except urllib.error.URLError as exc:
+        # `OSError` and not only its `URLError`: a server that connects and
+        # then goes silent raises a bare `TimeoutError` (OH-393).
+        except OSError as exc:
             print(f"newstroke not fetched from {NEWSTROKE[0]}: {exc}")
 
     total = 0
```

**Note 2026-12-24:** Waiting on OH-199, per MOI's blocked sweep: MOI's decider chose to wait (The ticket itself says to land the finished patch once OH-199 lets go of tools/compose_board_3d.py, so waiting avoids borrowing a claimed file or changing the guard). The sweep reopens it once OH-199 is done, and rechecks it on 2026-12-31.

**Note 2026-12-31:** Waiting on OH-199, per MOI's blocked sweep: MOI's decider chose to wait (re-dated by the sweep: OH-199 still open on 2026-12-31). The sweep reopens it once OH-199 is done, and rechecks it on 2027-01-07.
