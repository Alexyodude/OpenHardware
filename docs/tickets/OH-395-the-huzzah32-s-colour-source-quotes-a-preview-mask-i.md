---
id: OH-395
title: The HUZZAH32's colour source quotes a preview mask its board file does not
  have
status: blocked
priority: P2
owner: oh-395-worker
created: '2026-12-24'
---

`manifest_composition` in `tools/compose_board_3d.py` gives a board whose row
states no colour the `BOARD_MASK` colour, and a `colour_source` saying "the
board file's manufacturing-preview solder mask is 0xC8008000". The HUZZAH32's
`.brd` is EAGLE 6.6.0's and has no `mfgpreviewcolor` at all, so that sentence
is false of it. The colour drawn does not change; the reason given for it does.
Found under OH-392.

Done when the sentence is chosen by what the board file states, and
`test_a_manifest_boards_colour_is_read_where_its_file_states_one` in
`tests/rules/test_compose_board_3d.py`, which now checks only the colour where
a file states none, fails for a `colour_source` that quotes a value the file
does not have.

Waits for OH-199, which claims `tools/compose_board_3d.py`; claim it when that
ticket is done. The fix is written and waits below as a patch.

## Milestones

- [x] A test fails on the code as it is, because the HUZZAH32's `colour_source` quotes a value its board file does not have.
- [x] With the fix, the HUZZAH32's `colour_source` says its file states no preview mask, its colour is still `BOARD_MASK`, and a board whose file carries `0xC8008000` still quotes it.
- [x] The whole of `tests/rules/test_compose_board_3d.py` fails nothing new, with the published boards' sources fetched and with `third_party/` empty.
- [ ] The change is on master, under a claim on `tools/compose_board_3d.py` that no other open ticket holds.

**Note 2026-12-24:** Skipped by the batch-oh-393 small-ticket run and raised to P2: the sentence is written by manifest_composition() in tools/compose_board_3d.py, which OH-199 (in progress) claims, so it cannot be landed now. Nothing was edited. tests/rules/test_compose_board_3d.py was unclaimed when read (OH-392 is done).

**Note 2026-12-24:** Taken. OH-199 (in progress) still claims
`tools/compose_board_3d.py`, so the fix was built and tested on scratch clones of
master, with the sources OH-392 fetched copied in. `tools/tickets.py` has no
milestone command, so the milestones are the list above.

**Note 2026-12-24:** Milestone 1: on master's composer the named test fails with
"quotes ['0xC8008000'], and its file states no preview mask", and a new test that
writes its own board files, so runs with nothing fetched, fails too. Milestone 2:
both pass with the fix; the HUZZAH32 stays `#1b1b1b` and the QT Py, KB2040 and
Feather C6 still quote `0xC8008000`. Milestone 3: with the sources fetched the
same 6 tests fail with and without it (four of the kind OH-392 puts down to
Blender's mesh, two of OH-322's); with `third_party/` empty none do, and
`tools/checkall.py` passes, 3 rows SKIPPED for want of PICSimLab's source. A review
found that a damaged `.brd` would have ended the composer's import; the patch
catches `EagleError`, the test covers it, and the re-review approved.

**Note 2026-12-24:** Landing came back: the fix is in `tools/compose_board_3d.py`,
which OH-199 claims, and borrowing it is the owner's to allow, so the patch below
waits.

## To land it

1. When OH-199 no longer claims `tools/compose_board_3d.py`, `start` this ticket
   and claim that file and `tests/rules/test_compose_board_3d.py` in one
   `set --touch`.
2. Apply the patch below from the repository root with `git apply -3`. It applied
   cleanly after OH-390's and OH-393's waiting patches.
3. Run `pytest tests/rules/test_compose_board_3d.py`, then `python tools/checkall.py`.
4. Push, tick milestone 4, and set the ticket done. A HUZZAH32 mesh composed
   before then carries the old sentence until it is composed again.

## The patch

```diff
diff --git a/tests/rules/test_compose_board_3d.py b/tests/rules/test_compose_board_3d.py
index 59169704..fe24cd99 100644
--- a/tests/rules/test_compose_board_3d.py
+++ b/tests/rules/test_compose_board_3d.py
@@ -5374,6 +5374,44 @@ def test_the_module_lands_on_the_body_its_vendor_drew():
     )
 
 
+def test_a_board_left_in_the_judged_colour_says_what_its_own_file_states(
+        tmp_path, monkeypatch):
+    """The HUZZAH32's file is EAGLE 6.6's and has no preview colours, and its
+    composition quoted one all the same (OH-395). Asked of files written here,
+    so it runs where no source is fetched."""
+    from tools import board_manifest
+
+    row = next(row for row in board_manifest.ROWS
+               if row.board == "Adafruit HUZZAH32 ESP32 Feather")
+    layout = tmp_path / "board.brd"
+    monkeypatch.setattr(board_manifest, "cad_path", lambda entry: layout)
+
+    def said(mask: str | None) -> str:
+        colour = "" if mask is None else (
+            f'<mfgpreviewcolors><mfgpreviewcolor name="soldermaskcolor" '
+            f'color="{mask}"/></mfgpreviewcolors>')
+        layout.write_text(f"<eagle><drawing><board>{colour}</board></drawing></eagle>",
+                          encoding="utf-8")
+        spec = compose.manifest_composition(row)
+        assert spec.colour == compose.BOARD_MASK, spec.colour
+        assert "A JUDGEMENT" in spec.colour_source, spec.colour_source
+        return spec.colour_source
+
+    unfetched = compose.manifest_composition(row).colour_source
+    assert "not fetched" in unfetched and "0x" not in unfetched, unfetched
+    # Read at import, so a damaged file must not take the module with it.
+    layout.write_text("not XML", encoding="utf-8")
+    damaged = compose.manifest_composition(row).colour_source
+    assert "not one this can read" in damaged and "0x" not in damaged, damaged
+    none = said(None)
+    assert "states no" in none and "0x" not in none, none
+    unset = said("0xC8008000")
+    assert "0xC8008000" in unset and "Arduino Uno" in unset, unset
+    # A mask somebody chose is not called the one nobody did.
+    chosen = said("0xC8FF0000")
+    assert "0xC8FF0000" in chosen and "Arduino Uno" not in chosen, chosen
+
+
 def test_a_manifest_boards_colour_is_read_where_its_file_states_one():
     """**The colour is the vendor's where their file states one, and a
     judgement where it does not -- and which is which is read, not
@@ -5421,6 +5459,11 @@ def test_a_manifest_boards_colour_is_read_where_its_file_states_one():
         stated = _preview(spec.layout, "soldermaskcolor")
         if stated is None:
             assert spec.colour == compose.BOARD_MASK, row.board
+            quoted = re.findall(r"0x[0-9A-Fa-f]+", spec.colour_source)
+            assert not quoted, (
+                f"{row.board}: the colour source quotes {quoted}, and its "
+                f"file states no preview mask"
+            )
             continue
         if spec.colour == compose.BOARD_MASK:
             assert stated == unset, (
diff --git a/tools/compose_board_3d.py b/tools/compose_board_3d.py
index 7c6dc030..f6138f76 100644
--- a/tools/compose_board_3d.py
+++ b/tools/compose_board_3d.py
@@ -2905,6 +2905,10 @@ MANIFEST_THICKNESS_MM = 1.6
 #: is not fetched, when `compose` refuses the board before any colour is used.
 FROM_PREVIEW = "the board file's own manufacturing preview, not yet read"
 
+#: The preview solder mask taken for the one EAGLE writes when nobody sets
+#: one, a judgement: the Arduino Uno's file carries it under a navy board.
+EAGLE_UNSET_MASK = "0xC8008000"
+
 #: What a manifest board's own files DO state that its row does not carry.
 #: A board with no entry takes `MANIFEST_THICKNESS_MM` and `BOARD_MASK`, and
 #: says on the page that the colour is a judgement. Every number in these
@@ -2986,6 +2990,36 @@ MANIFEST_STATED: dict[str, dict[str, object]] = {
 }
 
 
+def _preview_colours(layout: pathlib.Path) -> dict[str, str]:
+    """An EAGLE file's manufacturing-preview colours by name, each as EAGLE
+    writes it; empty where the file has none, as EAGLE 6's do not."""
+    return {node.get("name"): node.get("color")
+            for node in eagle._open(layout, "board").iter("mfgpreviewcolor")}
+
+
+def _unchosen_mask(layout: pathlib.Path) -> str:
+    """Why a board whose row states no colour is `BOARD_MASK`: what its file
+    says of its mask, read from the file and never assumed (OH-395)."""
+    said = "BOARD_MASK, A JUDGEMENT rather than a reading: the board file "
+    if not layout.is_file():
+        return said + "is not fetched, so what it states is not read"
+    try:
+        mask = _preview_colours(layout).get("soldermaskcolor")
+    except eagle.EagleError:
+        # Asked at import: `compose` is what refuses the board, by name.
+        return said + "is not one this can read, so what it states is not known"
+    if mask is None:
+        return said + "states no manufacturing-preview solder mask"
+    if mask != EAGLE_UNSET_MASK:
+        return said + (f"states a manufacturing-preview solder mask of {mask}, "
+                       f"which this composition does not draw")
+    return said + (
+        f"states a manufacturing-preview solder mask of {mask}, which the "
+        f"Arduino Uno's own file also carries under a board this table "
+        f"draws navy -- taken, a judgement too, for the value EAGLE "
+        f"leaves when nobody sets one rather than a statement")
+
+
 def preview_mask(layout: pathlib.Path) -> str:
     """The solder mask an EAGLE file's manufacturing preview draws over bare
     laminate, as `#rrggbb`.
@@ -2995,8 +3029,7 @@ def preview_mask(layout: pathlib.Path) -> str:
     the file's own numbers -- the reading is the file's, the idea that the
     preview is what the board looks like is a judgement (`MANIFEST_STATED`).
     """
-    colours = {node.get("name"): node.get("color")
-               for node in eagle._open(layout, "board").iter("mfgpreviewcolor")}
+    colours = _preview_colours(layout)
     mask, laminate = colours["soldermaskcolor"], colours["substratecolor"]
     alpha = int(mask[2:4], 16) / 255
     return "#" + "".join(
@@ -3228,13 +3261,7 @@ def manifest_composition(entry: board_manifest.Row) -> Composition:
         headers=entry.select,
         thickness_mm=stated.get("thickness_mm", MANIFEST_THICKNESS_MM),
         colour=colour,
-        colour_source=stated.get("colour_source", (
-            "BOARD_MASK, A JUDGEMENT rather than a reading: the board file's "
-            "manufacturing-preview solder mask is 0xC8008000, which the "
-            "Arduino Uno's own file also carries under a board this table "
-            "draws navy -- taken, a judgement too, for the value EAGLE "
-            "leaves when nobody sets one rather than a statement"
-        )),
+        colour_source=stated.get("colour_source") or _unchosen_mask(layout),
         schematic=source.dest(REPO) / entry.schematic,
     )
 
```

**Note 2026-12-31:** Still waiting, per MOI's blocked sweep: it waits on OH-536 to stop claiming tools/compose_board_3d.py, and nothing new on that has been written on the ticket since 2026-12-24. The sweep rechecks it on 2027-01-07; if that is not what blocks it, add a note saying what does.
