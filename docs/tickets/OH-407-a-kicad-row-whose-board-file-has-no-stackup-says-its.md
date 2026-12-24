---
id: OH-407
title: A KiCad row whose board file has no stackup says its stackup names no colour
status: blocked
priority: P2
owner: oh-407-worktree
created: '2026-12-24'
---

`_kicad_manifest_composition` in `tools/compose_board_3d.py` tells a KiCad 5 file,
whose format has no stackup, from any other, and gives every other file that
states no mask a `colour_source` saying "the board file's stackup names no colour
for its top solder mask". The Olimex ESP32-C3-DevKit-Lipo's file, `version
20221018`, has no `(stackup ...)` at all, so that sentence is false of it. The
colour drawn, `BOARD_MASK`, does not change. Of the seven KiCad rows' files,
fetched on 2026-12-24, it is the only one that is not KiCad 5's and has none.
Found under OH-399, whose waiting patch covers only a file that is not fetched.

Done when a file with no `(stackup ...)` is said to have none, one whose stackup
names no mask colour still says that, and a test in
`tests/rules/test_compose_board_3d.py` that needs no source fetched fails without
the first. `test_a_kicad_rows_colour_and_thickness_are_what_its_stackup_states`
already composes a file with no stackup, as `bare`, and checks only its colour.

Waits for OH-199, which claims `tools/compose_board_3d.py`, and for OH-418, which
claims `tests/rules/test_compose_board_3d.py`; claim both when those tickets are
done, after OH-399's patch lands. The fix is written and waits below as a patch.

## Milestones

- [x] A test that needs no source fetched fails on the code as it is, because a KiCad file with no `(stackup ...)` is said to have a stackup that names no colour.
- [x] With the fix that file is said to have none, and one whose stackup names no mask colour still says its stackup names none.
- [x] With the seven KiCad rows' sources fetched, only the ESP32-C3-DevKit-Lipo's `colour_source` changes, and no row's colour does.
- [x] `tests/rules/test_compose_board_3d.py` fails nothing new, with those sources fetched and with `third_party/` empty.
- [ ] The change is on master, under a claim on both files that no other open ticket holds.

**Note 2026-12-24:** Skipped by the small-ticket batch of 2026-12-24 and set to P2: the fix is in tools/compose_board_3d.py, which OH-199 (in-progress) claims, and this ticket already says it follows OH-399's patch, which waits there too. Nothing outside this file was changed.

**Note 2026-12-24:** Taken. OH-199 (in progress) still claims `tools/compose_board_3d.py`
and OH-418 (open) claims `tests/rules/test_compose_board_3d.py`, so the fix is built
and tested in a scratch clone, on top of OH-399's waiting patch.

**Note 2026-12-24:** Milestone 1: without the fix the test fails on `bare`, "'no
(stackup ...)' in ... the board file's stackup names no colour". Milestone 2: it
passes with it, and fails on a composer that asks only whether the file has a
`(setup ...)`, or only whether the stackup states a thickness; the Olimex's file
has a `(setup ...)` with no stackup in it, so the test's own now has one too.
Milestone 3: of the seven rows only the Lipo's sentence changes, to "the board file
has no (stackup ...)", and every colour and thickness is as it was. Milestone 4:
with the seven sources fetched the same 4 tests fail with and without the fix, the
4 failures being there on master; with `third_party/` empty none do. A critic agent
approved it.

**Note 2026-12-24:** `tools/checkall.py` in the clone, nothing fetched: the
whole of `pytest` passes and so do the checks, but for three that skip without
PICSimLab's source and the claim check, which refuses the fix its two files, as
below.

**Note 2026-12-24:** Landing came back: the fix is in files OH-199 and OH-418
claim, and borrowing them is the owner's to allow, so the patch below waits.

## To land it

1. When OH-199 no longer claims `tools/compose_board_3d.py`, nor OH-418
   `tests/rules/test_compose_board_3d.py`, and OH-399's patch is on master, `start`
   this ticket and claim both files in one `set --touch`. Without OH-399's, an
   unfetched file would be said to have no stackup.
2. Apply the patch below from the repository root with `git apply -3`. It applies
   after OH-399's, and after OH-390's, OH-393's, OH-395's, OH-396's and OH-399's
   together.
3. Run `pytest tests/rules/test_compose_board_3d.py`, then `python tools/checkall.py`.
4. Push, tick milestone 5, and set the ticket done.

## The patch

```diff
diff --git a/tests/rules/test_compose_board_3d.py b/tests/rules/test_compose_board_3d.py
index cf851b0a..16249a4b 100644
--- a/tests/rules/test_compose_board_3d.py
+++ b/tests/rules/test_compose_board_3d.py
@@ -9443,8 +9443,8 @@ def _kicad_stackup_file(stackup: str | None, general: str | None) -> pathlib.Pat
     text = "(kicad_pcb\n\t(version 20241229)\n"
     if general is not None:
         text += f"\t(general\n\t\t(thickness {general})\n\t)\n"
-    if stackup is not None:
-        text += f"\t(setup\n\t\t(stackup\n{stackup}\t\t)\n\t)\n"
+    stack = f"\t\t(stackup\n{stackup}\t\t)\n" if stackup is not None else ""
+    text += f"\t(setup\n{stack}\t)\n"
     path = pathlib.Path(tempfile.mkdtemp()) / "STACK.kicad_pcb"
     path.write_text(text + ")\n", encoding="utf-8")
     return path
@@ -9554,9 +9554,15 @@ def test_a_kicad_rows_colour_and_thickness_are_what_its_stackup_states():
     bare = composed(None, "1.6")
     assert bare.colour == compose.BOARD_MASK and "A JUDGEMENT" in bare.colour_source
     assert bare.thickness_mm == compose.MANIFEST_THICKNESS_MM
+    # And it is said to have none, not a stackup that names no colour
+    # (OH-407), which `unnamed` below is.
+    assert "no (stackup ...)" in bare.colour_source, bare.colour_source
+    assert "names no colour" not in bare.colour_source, bare.colour_source
     unnamed = composed(_two_layer_stack(None, "1.51"), "1.6")
     assert unnamed.colour == compose.BOARD_MASK
     assert "names no colour" in unnamed.colour_source, unnamed.colour_source
+    # A stackup stating no thickness is still a stackup.
+    assert composed('(layer "F.Mask")\n', "1.6").colour_source == unnamed.colour_source
     # **A name KiCad's view does not draw is said to be one**, not passed
     # off as no name at all.
     matte = composed(_two_layer_stack("Matte Black", "1.51"), "1.6")
diff --git a/tools/compose_board_3d.py b/tools/compose_board_3d.py
index c43cad81..6aae71ec 100644
--- a/tools/compose_board_3d.py
+++ b/tools/compose_board_3d.py
@@ -3095,8 +3095,9 @@ def _kicad_manifest_composition(entry: board_manifest.Row, source,
                                   else (None, None, None, ()))
     # KiCad 5 by the version the file states, read as `kicad.board_tree`
     # reads it, and not by how its first line happens to be spelled.
-    kicad5 = layout.is_file() and kicad.board_version(kicad.parse_sexp(
-        layout.read_text(encoding="utf-8"))) == kicad.KICAD5_VERSION
+    tree = (kicad.parse_sexp(layout.read_text(encoding="utf-8"))
+            if layout.is_file() else [])
+    kicad5 = kicad.board_version(tree) == kicad.KICAD5_VERSION
     if stack is not None and general is not None and abs(stack - general) < 5e-4:
         # Two statements that agree decide, and the one written as a number
         # is taken, since the stackup's is a sum of floats.
@@ -3160,6 +3161,11 @@ def _kicad_manifest_composition(entry: board_manifest.Row, source,
             f"KiCad 5's, version {kicad.KICAD5_VERSION}, whose format has no "
             f"stackup and states no colour for any layer -- only "
             f"(general (thickness ...))")
+    elif not kicad.first(kicad.first(tree, "setup") or [], "stackup"):
+        colour = BOARD_MASK
+        colour_source = (
+            "BOARD_MASK, A JUDGEMENT rather than a reading: the board file has "
+            "no (stackup ...), which is where KiCad states a mask's colour")
     elif mask is None:
         colour = BOARD_MASK
         colour_source = (
```

**Note 2026-12-24:** Waiting on the owner, per MOI's blocked sweep: Decide: Must the owner do this, or can MOI do it: Allow OH-407 to borrow the claims that OH-199 and OH-418 hold on tools/compose_board_3d.py and tests/rules/test_compose_board_3d.py, so the waiting patch can land? MOI's decider chose to wait on OH-199, OH-399, but OH-399 is blocked itself, so the wait may never end; it is left to the owner. It is on the To do list as blocked-openhardware-64049d-OH-407; ticking it done there reopens this ticket.
