---
id: OH-390
title: The board composer downloads without a timeout, and keeps a KiCad model when
  its pinned commit moves
status: blocked
priority: P2
owner: oh-390-worktree
created: '2026-12-24'
---

OH-385 pinned the published boards' sources and KiCad's component library to
commits. Two things in `tools/compose_board_3d.py` were left, because OH-199
holds that file.

1. Three downloads there pass no timeout: the `urllib.request.urlopen` calls in
   lines 2591, 4912 and 5548 as OH-385 landed. A server that stops answering holds the
   composer until `pages.yml`'s 15 minute step limit. `FETCH_TIMEOUT_S` is
   already what the call at 6459 passes.
2. `cached()` keys a manufacturer's file by its URL, and a KiCad model by its
   name alone. So when KiCad's pinned commit moves, a tree that holds the old
   STEP goes on composing from it and says nothing. A fresh checkout, which is
   what a release builds in, is not affected.

Done when a test fails for any `urlopen` in the file without a timeout, and
another shows that a changed `KICAD_3D` commit fetches a KiCad model afresh.

Waits for OH-199, which claims `tools/compose_board_3d.py`, and OH-392, which
claims `tests/rules/test_compose_board_3d.py`, where the tests belong; claim both
when those tickets are done.

## Milestones

- [x] 1. A test fails for any `urlopen` in `tools/compose_board_3d.py` without a timeout: it names the three calls on today's master and passes with the fix.
- [x] 2. A test shows that a changed `KICAD_3D` commit fetches a KiCad model afresh through `component_mesh`, and that an unchanged one does not: it fails on today's master and passes with the fix.
- [x] 3. The rest of `tests/rules` and every row of `tools/checkall.py` are as on master with the fix, but for the claim check on files other open tickets hold.
- [ ] 4. The change is on origin/master, once OH-199 lets go of `tools/compose_board_3d.py` and OH-392 of `tests/rules/test_compose_board_3d.py`, and both tests pass there.

**Note 2026-12-24:** Taken. OH-199 (in progress) still claims tools/compose_board_3d.py, and OH-392 (taken today) claims tests/rules/test_compose_board_3d.py, so neither is claimed or edited here. The fix is built and tested on a scratch clone. tools/tickets.py has no milestone command, so the milestones are the list above.

**Note 2026-12-24:** The palette test and the colour-converted-once test in
`tests/rules/test_import_3d_model.py` spelled the cached model's name, so the new
name would have made both skip for good, saying only that nothing is fetched.
They now ask the composer's `cached()`. That part needs no other ticket's file and
is on master ahead of the rest.

**Note 2026-12-24:** Milestones 1 and 2 were run on a clone of master at 975cde58.
Against master's composer the timeout test names lines 2591, 4912 and 5548, and
the refetch test fails because only the first commit's URL is asked for. With the
patch both pass, and every row of `tools/checkall.py` passes, pytest included, as it
does on that master.

**Note 2026-12-24:** Landing came back: the fix and its tests are in
`tools/compose_board_3d.py`, which OH-199 claims, and
`tests/rules/test_compose_board_3d.py`, which OH-392 claims. Both are in progress,
and borrowing them is the owner's to allow, so the patch below waits. OH-393 is a
separate fault in the same two files, found while testing this.

## To land it

1. When OH-199 and OH-392 no longer claim the two files, `start` this ticket and
   claim both with `set --touch`.
2. Apply the patch below from the repository root with `git apply -3`.
3. Run `pytest tests/rules/test_compose_board_3d.py tests/rules/test_import_3d_model.py`,
   then `python tools/checkall.py`.
4. Push, tick milestone 4, and set the ticket done.

Each tree fetches its KiCad models once more afterwards, because the cached name
now carries a key of the URL. The files under the old names stay in the gitignored
cache, and the composer does not read them. The two importer tests that sweep
every `component-*.step` in the cache still do.

## The patch

Made with `git diff 3ba3284b~1 3ba3284b -- tools/compose_board_3d.py
tests/rules/test_compose_board_3d.py`.

```diff
diff --git a/tests/rules/test_compose_board_3d.py b/tests/rules/test_compose_board_3d.py
index 74533703..b7f71fde 100644
--- a/tests/rules/test_compose_board_3d.py
+++ b/tests/rules/test_compose_board_3d.py
@@ -8460,8 +8460,7 @@ def test_a_modules_pads_land_on_the_pads_at_every_turn():
 def test_a_manufacturers_file_is_cached_by_the_commit_it_came_from():
     """Re-pinning `ESPRESSIF_KICAD` must fetch the new commit's files. Keyed
     by name alone, the old commit's STEP would be read under the new pin and
-    nothing would say so; a KiCad model keeps its old name, so nothing
-    already fetched is fetched again."""
+    nothing would say so."""
     module = next(c for c in compose.CORRESPONDENCE if c.step is not None)
     repinned = dataclasses.replace(
         module, step=module.step.replace(compose.ESPRESSIF_KICAD.rsplit("/", 1)[1],
@@ -8469,10 +8468,54 @@ def test_a_manufacturers_file_is_cached_by_the_commit_it_came_from():
     assert repinned.step != module.step
     assert (compose.cached(module, module.url, ".step")
             != compose.cached(repinned, repinned.url, ".step"))
-    kicad_part = next(c for c in compose.CORRESPONDENCE
-                      if c.step is None and not c.modelled)
-    assert compose.cached(kicad_part, kicad_part.url, ".step") == (
-        compose.CACHE / f"component-{kicad_part.slug}.step")
+
+
+def test_a_kicad_model_is_fetched_again_when_its_pinned_commit_moves(
+        tmp_path, monkeypatch):
+    """Keyed by name alone, a tree holding the old commit's STEP went on
+    composing from it and said nothing (OH-390). While the commit stays, the
+    model is fetched once."""
+    import io
+
+    part = next(c for c in compose.CORRESPONDENCE
+                if c.step is None and not c.modelled)
+    asked, drawn = [], []
+
+    def answer(url, timeout=None):
+        asked.append(url)
+        return io.BytesIO(url.encode("utf-8"))
+
+    def read(step):
+        drawn.append(step.read_text(encoding="utf-8"))
+        raise compose.Unavailable("the fetch is what is tested, not the mesh")
+
+    monkeypatch.setattr(compose, "CACHE", tmp_path)
+    monkeypatch.setattr(compose.urllib.request, "urlopen", answer)
+    monkeypatch.setattr(compose, "read", read)
+    urls = []
+    for commit in ("0" * 40, "1" * 40):
+        monkeypatch.setattr(
+            compose, "KICAD_3D", f"{compose.KICAD_3D.rsplit('/', 1)[0]}/{commit}")
+        urls.append(part.url)
+        for _fetched_then_cached in range(2):
+            with pytest.raises(compose.Unavailable):
+                compose.component_mesh(part, compose.DEFLECTION)
+    assert asked == urls, asked
+    assert drawn == [urls[0], urls[0], urls[1], urls[1]], drawn
+
+
+def test_every_download_the_composer_makes_has_a_timeout():
+    """A server that stops answering would otherwise hold a release until the
+    workflow's own limit (OH-390), as `tools/import_3d_model.py`'s would."""
+    import ast
+
+    tree = ast.parse(pathlib.Path(compose.__file__).read_text(encoding="utf-8"))
+    calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
+             and ast.unparse(node.func).split(".")[-1] == "urlopen"]
+    assert calls, "no download found: this test is looking for the wrong call"
+    without = [call.lineno for call in calls
+               if "timeout" not in {word.arg for word in call.keywords}]
+    assert not without, f"urlopen without a timeout on lines {without}"
 
 
 # --- Adafruit's USB-C socket, out of Adafruit's own assembly (OH-228) -----------
@@ -8732,7 +8775,7 @@ def test_a_pinned_model_that_is_not_the_file_measured_is_refused(tmp_path,
 
         step.unlink()
         monkeypatch.setattr(compose.urllib.request, "urlopen",
-                            lambda url: io.BytesIO(b"not the model"))
+                            lambda url, timeout: io.BytesIO(b"not the model"))
         with pytest.raises(SystemExit) as said:
             compose.component_mesh(row, compose.DEFLECTION)
         assert f"{step} is 13 bytes" in str(said.value), said.value
diff --git a/tools/compose_board_3d.py b/tools/compose_board_3d.py
index 7c6dc030..8360ed70 100644
--- a/tools/compose_board_3d.py
+++ b/tools/compose_board_3d.py
@@ -103,6 +103,7 @@ from tools.import_3d_model import (  # noqa: E402
     BOARD_MASK,
     CACHE,
     DEFLECTION,
+    FETCH_TIMEOUT_S,
     KICAD_3D,
     OUT,
     UNSTYLED,
@@ -2588,7 +2589,7 @@ def fetch_pcb(chip: str) -> pathlib.Path:
     archive = PCB_CACHE / f"{chip}.zip"
     if not archive.is_file():
         print(f"  fetch  {url}")
-        with urllib.request.urlopen(url) as response:  # noqa: S310 - https, fixed
+        with urllib.request.urlopen(url, timeout=FETCH_TIMEOUT_S) as response:  # noqa: S310 - https, fixed
             archive.write_bytes(response.read())
     actual = archive.stat().st_size
     if actual != size:
@@ -4909,7 +4910,8 @@ def component_mesh(component: Component, deflection: float) -> tuple[Mesh, objec
     fetched = not step.is_file()
     if fetched:
         print(f"  fetch  {component.url}")
-        with urllib.request.urlopen(component.url) as response:  # noqa: S310
+        with urllib.request.urlopen(
+                component.url, timeout=FETCH_TIMEOUT_S) as response:  # noqa: S310
             step.write_bytes(response.read())
     # **Checked before OpenCASCADE reads a byte, and on every read**, as the
     # font is: a file of other bytes is another model. A download that is
@@ -5507,15 +5509,12 @@ def contradiction(element: eagle.Element, component: Component) -> str | None:
 def cached(component: Component, url: str, suffix: str) -> pathlib.Path:
     """Where a fetched model file is kept.
 
-    A KiCad model keeps the name it always had. A manufacturer's file is keyed
-    by its URL too, which carries the pinned commit, so re-pinning
+    Keyed by its URL, which carries the pinned commit, so moving `KICAD_3D` or
     `ESPRESSIF_KICAD` fetches afresh instead of reading the old commit's file
     under the new commit's name.
     """
-    name = f"component-{component.slug}"
-    if component.step is not None:
-        name += "-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:12]
-    return CACHE / f"{name}{suffix}"
+    key = hashlib.sha256(url.encode("utf-8")).hexdigest()[:12]
+    return CACHE / f"component-{component.slug}-{key}{suffix}"
 
 
 def pads_origin(component: Component) -> tuple[float, float] | None:
@@ -5545,7 +5544,8 @@ def pads_origin(component: Component) -> tuple[float, float] | None:
     local = cached(component, component.footprint, ".kicad_mod")
     if not local.is_file():
         print(f"  fetch  {component.footprint}")
-        with urllib.request.urlopen(component.footprint) as response:  # noqa: S310
+        with urllib.request.urlopen(
+                component.footprint, timeout=FETCH_TIMEOUT_S) as response:  # noqa: S310
             local.write_bytes(response.read())
     tree = kicad.parse_sexp(local.read_text(encoding="utf-8"))
     stated = [m for m in kicad._models_of(tree)
@@ -6422,8 +6422,6 @@ NEWSTROKE_CHANGED = frozenset("~")
 #: step 1's review). A KiCad board whose font is still not here is SKIPPED
 #: naming this.
 FETCH_FONT = "python tools/compose_board_3d.py --fetch-font"
-#: Seconds to wait on the author's wiki before saying it did not answer.
-FETCH_TIMEOUT_S = 60
 
 
 def _font_archive_differs(archive: pathlib.Path) -> str | None:
```

**Note 2026-12-31:** Still waiting, per MOI's blocked sweep: it waits on OH-536 to stop claiming tools/compose_board_3d.py, OH-536 to stop claiming tests/rules/test_compose_board_3d.py, and nothing new on that has been written on the ticket since 2026-12-24. The sweep rechecks it on 2027-01-07; if that is not what blocks it, add a note saying what does.
