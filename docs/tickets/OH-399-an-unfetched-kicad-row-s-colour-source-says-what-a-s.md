---
id: OH-399
title: An unfetched KiCad row's colour source says what a stackup nobody read names
status: blocked
priority: P2
created: '2026-12-24'
---

`_kicad_manifest_composition` in `tools/compose_board_3d.py` leaves the mask unread
while the board file is not fetched, and then gives a `colour_source` saying "the
board file's stackup names no colour for its top solder mask". In a clone with
`third_party/` empty all seven KiCad rows say it on 2026-12-24, of files nobody
has read. No board is drawn with it, since `compose` refuses an unfetched board
first. Found under OH-395, whose waiting patch makes an EAGLE row say "is not
fetched" instead.

Done when an unfetched KiCad row's `colour_source` says its file is not fetched,
and a test in `tests/rules/test_compose_board_3d.py` that needs no source fetched
fails without that.

Waits for OH-199, which claims `tools/compose_board_3d.py`, and for OH-405, which
claims `tests/rules/test_compose_board_3d.py`; claim both when those tickets are
done. The fix is written and waits below as a patch.

## Milestones

- [x] A test that needs no source fetched fails on the code as it is, because an unfetched KiCad row's `colour_source` names what the stackup says.
- [x] With the fix, every unfetched KiCad row says its file is not fetched, its colour is still `BOARD_MASK`, and a fetched file with no mask colour still says its stackup names none.
- [x] The whole of `tests/rules/test_compose_board_3d.py` fails nothing new, with the KiCad rows' sources fetched and with `third_party/` empty.
- [ ] The change is on master, under a claim on `tools/compose_board_3d.py` that no other open ticket holds.

**Note 2026-12-24:** Skipped by the batch of 2026-12-24 (OH-399, OH-402, OH-403): the fix is in tools/compose_board_3d.py, which OH-199 (in-progress, oh-199-worktree) claims, so this ticket cannot claim it. It waits for OH-199 to be done and for OH-395's patch to land, as above. Nothing was built.

**Note 2026-12-24:** Taken. OH-199 (in progress) still claims
`tools/compose_board_3d.py`, so the fix was built and tested on scratch clones of
master. `tools/tickets.py` has no milestone command, so the milestones are the
list above.

**Note 2026-12-24:** Milestone 1: on master's composer the new test fails at the
first KiCad row, the Glyph Mini, with "'is not fetched' in ... the board file's
stackup names no colour for its top solder mask". Milestone 2: with the fix all
seven KiCad rows say their file is not fetched and stay `BOARD_MASK`; with the
seven fetched, every row's colour and `colour_source` are what master gives.
Milestone 3: with the seven KiCad sources fetched the same 4 tests fail with and
without it, all of the ESP32-POE and OH-322's; with `third_party/` empty none do.

**Note 2026-12-24:** Landing came back: the fix is in `tools/compose_board_3d.py`,
which OH-199 claims, and borrowing it is the owner's to allow, so the patch below
waits.

## To land it

1. When OH-199 no longer claims `tools/compose_board_3d.py`, nor OH-405
   `tests/rules/test_compose_board_3d.py`, `start` this ticket and claim both
   files in one `set --touch`.
2. Apply the patch below from the repository root with `git apply -3`. It applies
   to master as it is, and after OH-390's, OH-393's and OH-395's waiting patches,
   so it need not wait for OH-395's.
3. Run `pytest tests/rules/test_compose_board_3d.py`, then `python tools/checkall.py`.
4. Push, tick milestone 4, and set the ticket done.

## The patch

```diff
diff --git a/tests/rules/test_compose_board_3d.py b/tests/rules/test_compose_board_3d.py
index e61f5ba2..e9a52618 100644
--- a/tests/rules/test_compose_board_3d.py
+++ b/tests/rules/test_compose_board_3d.py
@@ -9683,6 +9683,26 @@ def test_a_kicad_5_rows_colour_says_its_format_states_none(tmp_path):
         row, board_sources.source(row.source), spaced).colour_source == spec.colour_source
 
 
+def test_an_unfetched_kicad_rows_colour_says_its_file_is_not_fetched(
+        tmp_path, monkeypatch):
+    """Every KiCad row said its stackup names no colour, of a file nobody had
+    read (OH-399). Each is pointed at a file that is not there, so this runs
+    alike whatever is fetched."""
+    from tools import board_manifest
+
+    monkeypatch.setattr(board_manifest, "cad_path",
+                        lambda entry: tmp_path / "absent.kicad_pcb")
+    rows = [row for row in board_manifest.ROWS
+            if row.cad.endswith(".kicad_pcb")]
+    assert rows
+    for row in rows:
+        spec = compose.manifest_composition(row)
+        assert spec.colour == compose.BOARD_MASK, row.board
+        for said in ("A JUDGEMENT", "is not fetched"):
+            assert said in spec.colour_source, (row.board, spec.colour_source)
+        assert "stackup" not in spec.colour_source, (row.board, spec.colour_source)
+
+
 def test_the_glyph_mini_is_drawn_in_what_its_own_stackup_states():
     """PCBCUPID's file states a green top mask over 'FR4 natural' and a
     stackup adding up to its general 1.6 mm, so both numbers are the
diff --git a/tools/compose_board_3d.py b/tools/compose_board_3d.py
index 7c6dc030..c43cad81 100644
--- a/tools/compose_board_3d.py
+++ b/tools/compose_board_3d.py
@@ -3144,6 +3144,11 @@ def _kicad_manifest_composition(entry: board_manifest.Row, source,
             f"solder mask {said}. Drawn, A JUDGEMENT, as KiCad's own 3D view "
             f"lays a mask over the board: at that alpha over {beneath}. "
             f"That is {colour}")
+    elif not layout.is_file():
+        colour = BOARD_MASK
+        colour_source = (
+            "BOARD_MASK, A JUDGEMENT rather than a reading: the board file is "
+            "not fetched, so what it states is not read")
     elif mask is None and kicad5:
         # **A KiCad 5 file has no stackup to name one in** (OH-198): KiCad
         # 5.1's writer puts `(thickness ...)` in `(general ...)` and writes
```

**Note 2026-12-24:** Waiting on the owner, per MOI's blocked sweep: Decide whether OH-399 may borrow tools/compose_board_3d.py while OH-199 still claims it, since the patch waits on that permission. It is on the To do list as blocked-openhardware-64049d-OH-399; ticking it done there reopens this ticket.
