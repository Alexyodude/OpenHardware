---
id: OH-561
title: Two composer tests fail rather than skip when a board's model is here and its
  vendor file is not
status: blocked
priority: P2
owner: worker/oh-561
created: '2026-12-25'
---

In tests/rules/test_compose_board_3d.py, `test_no_soldered_contact_hangs_off_the_board` and `test_no_copper_is_drawn_outside_the_board` take every board whose `webui/static/models/<slug>.glb` exists and look for its slab by the colour `_mask_of(slug)` gives. For a board whose colour is read from its vendor file, that colour is the text `FROM_PREVIEW` in tools/compose_board_3d.py ("the board file's own manufacturing preview, not yet read") until the file is fetched, so no slab is found.

Seen on 2026-12-25 (OH-246) with the released models in `webui/static/models` and no third_party/ fetched: SparkFun-Thing-Plus-ESP32-C6 fails the first test with "has no PCB group to measure against" and the second with "TypeError: 'NoneType' object is not iterable". Without the models both skip, which is why CI does not see it. The boards after it in the list were not reached.

Wanted: a board whose colour has not been read is left out and named in the skip, as OH-250 did for a checkout with nothing fetched, and the others are still measured. Verify: with a model present and its vendor file absent, both tests skip by name or measure the rest; with the file fetched they measure it as now.

The fix is in tests/rules/test_compose_board_3d.py, which OH-536 (in-progress) claims, so this ticket claims nothing until that is done.

**Note 2026-12-25:** Skipped by batch-oh-560: the fix is in tests/rules/test_compose_board_3d.py, which OH-536 (in-progress, @chat/oh-536) still claims. Nothing was changed. Take it once OH-536 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [x] 1. The reported failure is reproduced on master: with the released models present and no vendor file fetched, both tests fail at SparkFun-Thing-Plus-ESP32-C6
- [x] 2. With the change, in that same checkout, both tests measure every board whose colour is known and skip naming each board left out and the command that fetches its file
- [x] 3. A left-out board hides nothing: with a measured board's model broken, or its vendor file fetched, both tests still fail on a bad model
- [x] 4. A test that needs no download holds the rule and fails without the change
- [x] 5. The change is stored here as a patch that applies to origin/master, and a reviewer who did not write it approves it
- [ ] 6. The change is on origin/master, in tests/rules/test_compose_board_3d.py

## What was found

Seen on 2026-12-25 in a clone of master with the 14 released models and no `third_party/`: both tests fail at SparkFun-Thing-Plus-ESP32-C6 as reported. The boards after it were not reached, and four more fail the same way:

| Board | Its colour without its file |
|---|---|
| SparkFun-Thing-Plus-ESP32-C6, SparkFun-Pro-Micro-ESP32-C3, SparkFun-Qwiic-Pocket-ESP32-C6 (EAGLE) | `FROM_PREVIEW` |
| SparkFun-Thing-Plus-ESP32-C5, PCBCUPID-Glyph-Mini-RP2040 (KiCad) | `BOARD_MASK`, whatever the file states |

So handling `FROM_PREVIEW` alone would leave both tests failing. The other nine boards' colours are known without their files.

## The change

`_boards_to_measure` picks the boards for both tests. It leaves out a board whose board file is not here and whose colour is `FROM_PREVIEW` or is a KiCad manifest row's. It goes by the file and not by whether the slab is found: a KiCad row's stand-in colour can be a part's, and a missing slab on any other board is a real failure. Both tests measure the rest, fail on a bad one first, and only then skip, naming what they measured and each board left out with its fetch command. The copper test now also says when a board has no slab, where it raised the TypeError.

| Check | Result |
|---|---|
| Released models, nothing fetched | both skip: nine measured, five named |
| The five boards' files fetched too | both pass, all 14 measured |
| The new test, which needs no download | passes; fails on master's two tests, and with each of seven breaks of the rule |
| The whole file, nothing fetched | 157 passed, 145 skipped; master: 2 failed, 156 passed, 143 skipped |
| ruff | nothing that master does not have |

## To land it

1. Once OH-536 is done, check with `python tools/tickets.py owner tests/rules/test_compose_board_3d.py` that no ticket claims the file, then `python tools/tickets.py set OH-561 --touch tests/rules/test_compose_board_3d.py`.
2. Cherry-pick `oh-561-owner` (d1c29287), or `git apply --3way` the patch below.
3. Run the file's tests with the released models in `webui/static/models`; without them both tests skip.

The patches waiting in OH-390, OH-393, OH-395, OH-399 and OH-407 change the same file and apply over this one. OH-396's does not, and does not apply to master either.

**Note 2026-12-25:** Waits only for OH-536 to give back tests/rules/test_compose_board_3d.py. The reviewed change is the patch below and the local branch `oh-561-owner` at d1c29287; nothing else is needed. There is no simplify step, screenshot tool or ticket sync here, so none was run.

## The patch

```diff
diff --git a/tests/rules/test_compose_board_3d.py b/tests/rules/test_compose_board_3d.py
index c91324ac..db8420b4 100644
--- a/tests/rules/test_compose_board_3d.py
+++ b/tests/rules/test_compose_board_3d.py
@@ -1040,6 +1040,34 @@ def _mask_of(slug: str) -> str:
                 if compose._slug(spec.board) == slug)
 
 
+def _boards_to_measure(models: pathlib.Path) -> tuple[list[str], list[str]]:
+    """The boards with a model in `models`, by file stem, and apart from them
+    each one whose slab colour is not known, with the command that fetches its
+    board file (OH-561). Skips where there is no model at all.
+
+    A model can be here without its board file, as a release's are. An EAGLE
+    manifest row whose colour is read from that file is then `FROM_PREVIEW`,
+    and a KiCad one is `BOARD_MASK` whatever the file states, which may be a
+    part's colour in the model: so this asks for the file, not the colour.
+    Every other board's colour is known without its file.
+    """
+    manifest = {row.board for row, _spec in _manifest_specs()}
+    boards, unread = [], []
+    for spec in compose.COMPOSITIONS:
+        slug = compose._slug(spec.board)
+        if not (models / f"{slug}.glb").is_file():
+            continue
+        if not spec.layout.is_file() and (
+                spec.colour == compose.FROM_PREVIEW
+                or (spec.board in manifest and spec.layout.suffix == ".kicad_pcb")):
+            unread.append(f"{slug} ({spec.fetch_with})")
+        else:
+            boards.append(slug)
+    if not boards and not unread:
+        pytest.skip("no board composed; run tools/compose_board_3d.py")
+    return boards, unread
+
+
 def _glb_groups(path: pathlib.Path) -> dict[str, list[tuple[float, float, float]]]:
     """Vertices per colour out of a shipped `.glb`, in the scene's own frame.
 
@@ -1125,11 +1153,7 @@ def test_no_soldered_contact_hangs_off_the_board():
     not the thing to tighten -- this is.
     """
     models = REPO / "webui" / "static" / "models"
-    boards = [slug for slug in
-              (compose._slug(spec.board) for spec in compose.COMPOSITIONS)
-              if (models / f"{slug}.glb").is_file()]
-    if not boards:
-        pytest.skip("no board composed; run tools/compose_board_3d.py")
+    boards, unread = _boards_to_measure(models)
     worst: list[str] = []
     for slug in boards:
         groups = _glb_groups(models / f"{slug}.glb")
@@ -1148,6 +1172,9 @@ def test_no_soldered_contact_hangs_off_the_board():
                                  f"{out:.3f} mm outside the PCB")
                     break
     assert not worst, "\n".join(worst)
+    if unread:
+        pytest.skip(f"SKIPPED in part: measured {boards}; the colour of these "
+                    f"is in a file not fetched: {unread}")
 
 
 def test_a_legged_model_is_anchored_on_the_holes_its_legs_go_into():
@@ -3197,15 +3224,12 @@ def test_no_copper_is_drawn_outside_the_board():
     broken is the file the page loads.
     """
     models = REPO / "webui" / "static" / "models"
-    boards = [slug for slug in
-              (compose._slug(spec.board) for spec in compose.COMPOSITIONS)
-              if (models / f"{slug}.glb").is_file()]
-    if not boards:
-        pytest.skip("no board composed; run tools/compose_board_3d.py")
+    boards, unread = _boards_to_measure(models)
     worst: list[str] = []
     for slug in boards:
         groups = _glb_groups(models / f"{slug}.glb")
         pcb = groups.get(_mask_of(slug))
+        assert pcb, f"{slug} has no PCB group to measure against"
         copper = groups.get(compose.COPPER)
         assert copper, f"{slug} draws no copper at all, so it is a bare slab"
         left, right = min(p[0] for p in pcb), max(p[0] for p in pcb)
@@ -3215,6 +3239,86 @@ def test_no_copper_is_drawn_outside_the_board():
         if out > 0.001:
             worst.append(f"{slug}: copper reaches {out:.3f} mm past the outline")
     assert not worst, "\n".join(worst)
+    if unread:
+        pytest.skip(f"SKIPPED in part: measured {boards}; the colour of these "
+                    f"is in a file not fetched: {unread}")
+
+
+def test_a_board_whose_colour_is_not_read_is_named_and_the_rest_measured(
+        monkeypatch, tmp_path):
+    """A released model beside no vendor file, for the two tests above
+    (OH-561): both failed on the first such board. Each here is a slab, and a
+    square of copper and of contact gold, on it or off its edge."""
+    from tools.import_3d_model import Mesh, write_glb
+
+    models = tmp_path / "webui" / "static" / "models"
+    models.mkdir(parents=True)
+    gold = min(CONTACT_COLOURS)
+    drawn = "#aa0000"
+
+    def ship(spec, slab: str, off: float = 0.0) -> None:
+        mesh = Mesh({})
+        for colour, at, size in ((slab, 0.0, 10.0), (compose.COPPER, off, 1.0),
+                                 (gold, off, 1.0)):
+            ring = [(at, 0.0), (at + size, 0.0), (at + size, size), (at, size)]
+            mesh.groups.update(
+                compose.flat([ring], 1.0, colour, (0.0, 0.0), True).groups)
+        write_glb(mesh, models / f"{compose._slug(spec.board)}.glb",
+                  "", "", (10.0, 1.0, 10.0))
+
+    def outcome(check, *specs) -> str:
+        monkeypatch.setattr(compose, "COMPOSITIONS", specs)
+        try:
+            check()
+        except (AssertionError, pytest.skip.Exception) as exc:
+            return f"{type(exc).__name__}: {exc}"
+        return "passed"
+
+    rows = [spec for _row, spec in _manifest_specs() if spec is not None]
+    # Each as a checkout without its file has it, whatever this one has.
+    eagle_row = dataclasses.replace(
+        next(spec for spec in rows if compose.MANIFEST_STATED.get(
+            spec.board, {}).get("colour") == compose.FROM_PREVIEW),
+        layout=tmp_path / "no.brd", colour=compose.FROM_PREVIEW)
+    kicad_row = dataclasses.replace(
+        next(spec for spec in rows if spec.layout.suffix == ".kicad_pcb"),
+        layout=tmp_path / "no.kicad_pcb", colour=compose.BOARD_MASK)
+    # And one of each kind whose colour is known without it.
+    known = [dataclasses.replace(spec, layout=tmp_path / f"no{spec.layout.suffix}")
+             for spec in (
+                 _uno(),
+                 next(spec for spec in rows if spec.layout.suffix == ".brd"
+                      and spec.colour == compose.BOARD_MASK),
+                 next(spec for spec in compose.COMPOSITIONS
+                      if spec not in rows and spec.layout.suffix == ".kicad_pcb"))]
+    monkeypatch.setitem(globals(), "REPO", tmp_path)
+    for check in (test_no_soldered_contact_hangs_off_the_board,
+                  test_no_copper_is_drawn_outside_the_board):
+        for spec in known:
+            ship(spec, spec.colour)
+        ship(eagle_row, drawn)
+        ship(kicad_row, drawn)
+        said = outcome(check, eagle_row, *known, kicad_row)
+        assert said.startswith("Skipped: SKIPPED in part"), said
+        for spec in (eagle_row, kicad_row):
+            assert f"{compose._slug(spec.board)} ({spec.fetch_with})" in said, said
+        assert f"measured {[compose._slug(spec.board) for spec in known]}" in said, said
+        assert outcome(check, *known) == "passed"
+
+        # The rest really is measured, and a fetched file's board with it.
+        for spec in known:
+            ship(spec, spec.colour, off=14.0)
+            said = outcome(check, eagle_row, spec, kicad_row)
+            assert said.startswith(
+                f"AssertionError: {compose._slug(spec.board)}: "), said
+            assert "mm outside the PCB" in said or "mm past the outline" in said, said
+        for spec in (eagle_row, kicad_row):
+            layout = tmp_path / f"fetched{spec.layout.suffix}"
+            layout.touch()
+            read = dataclasses.replace(spec, layout=layout, colour=drawn)
+            assert outcome(check, read) == "passed"
+            said = outcome(check, dataclasses.replace(read, colour="#00aa00"))
+            assert "no PCB group to measure against" in said, said
 
 
 def test_the_copper_colour_is_not_one_a_contact_check_looks_for():
```

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-536 to stop claiming tests/rules/test_compose_board_3d.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
