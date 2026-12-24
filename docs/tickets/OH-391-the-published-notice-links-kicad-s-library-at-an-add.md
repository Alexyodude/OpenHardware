---
id: OH-391
title: The published NOTICE links KiCad's library at an address that answers 404
status: done
priority: P1
owner: oh-391-worker
created: '2026-12-24'
touches:
- tests/webui/test_site_build.py
- tools/site_licences.py
- tests/rules/test_site_licences.py
---

**Do this before the next `v*` tag.** OH-385 pinned `KICAD_3D` in
`tools/import_3d_model.py` to a commit. `tools/site_licences.py` line 74 takes
the repository's address from it with `removesuffix("-/raw/master")`, which no
longer matches, so `KICAD_PACKAGES3D` is now the whole raw address with the
commit in it. The published NOTICE says "`parts/` holds component meshes from"
that address, and it answers 404 without a file path after it. Each part's own
address in the NOTICE works.

Do:

1. Take the repository's address from `KICAD_3D` by cutting at `/-/raw/`, and
   have the NOTICE name the commit beside it.
2. Name the pinned commit (`Fetch.commit` in `tools/board_sources.py`) on each
   board's line in the NOTICE, so a reader can find the files the licence was
   read beside.
3. `tests/rules/test_site_licences.py` line 22 and
   `tests/webui/test_site_build.py` line 248 build a source address by adding
   `-/raw/master/...` to the constant, which now gives one that cannot exist.
   Build it from `KICAD_3D`.

Done when a test fails if the NOTICE's library address holds `/raw/`, and a
real NOTICE's address answers 200.

Waits for OH-245, which claims `tools/site_licences.py` and its test; claim them
when that ticket is done.

## Milestones

- [x] 1. A test fails when the NOTICE's library address is not the library's own page, or is missing the full commit beside it
- [x] 2. A test fails when a shipped board pinned to a commit is listed without it
- [x] 3. A part at another commit than the pinned one is refused, by a test
- [x] 4. The library's address in a NOTICE that `build_site.models()` wrote answers 200
- [x] 5. `tests/webui/test_site_build.py` builds its part's address from `KICAD_3D`, and passes with `tools/site_licences.py` both as it is and fixed
- [x] 6. The change to `tools/site_licences.py` and its test is on master (OH-245's files)

## The change, ready to apply

Every milestone but the fifth is in this diff, and gets its tick when it is on
master. The diff waits for OH-245, which claims both files. That ticket's last
note says its work has landed and nobody is on it, so what is missing is that
it be closed, or lend the two files. A worker may do neither for another
ticket. **Once it has, and before the next `v*` tag**, on a branch with nothing
uncommitted, run this as a script, which stops at the first line that fails:

```bash
set -e
git fetch origin
git rebase origin/master
python tools/tickets.py start OH-391
python tools/tickets.py set OH-391 --status in-progress --touch tools/site_licences.py tests/rules/test_site_licences.py
sed -n '/^```diff$/,/^```$/p' docs/tickets/OH-391-*.md | sed '1d;$d' | git apply --index
git add docs/tickets
python -m pytest -q tests/rules/test_site_licences.py tests/webui/test_site_build.py
OH_TICKET=OH-391 python tools/check_ticket_claims.py --staged
```

If the diff no longer applies, OH-245 or another ticket has changed those files
since 572d3f04: redo it by hand from the milestones.

Checked in a scratch clone on 2026-12-24: the two test files pass, three tests
fail on the file as it is on master, and `tools/checkall.py` passes, with the
three PICSimLab rows skipped. The part test also fails when the source check is
widened to the whole library or loses its closing slash. A NOTICE written by
`build_site.models()` from the seven parts `tools/import_3d_model.py --parts`
built names an address that answers 200; the one on master answers 404.

```diff
diff --git a/tests/rules/test_site_licences.py b/tests/rules/test_site_licences.py
index 0f5f8ee..264c779 100644
--- a/tests/rules/test_site_licences.py
+++ b/tests/rules/test_site_licences.py
@@ -13,13 +13,12 @@ from __future__ import annotations
 
 import pytest
 
-from tools import board_sources, build_site, site_licences
+from tools import board_sources, build_site, import_3d_model, site_licences
 
-KICAD = site_licences.KICAD_PACKAGES3D
 UNO = {"file": "/models/Arduino-Uno.glb", "source": "Arduino's own EAGLE board file"}
 RP2040 = {"file": "/models/RP2040.glb", "source": "https://files.seeedstudio.com/..."}
 LED = {"file": "/models/parts/LED_D3_0mm.glb",
-       "source": f"{KICAD}-/raw/master/LED_THT.3dshapes/LED_D3.0mm.step"}
+       "source": f"{import_3d_model.KICAD_3D}/LED_THT.3dshapes/LED_D3.0mm.step"}
 
 
 def index(boards: dict[str, dict], parts: list[dict] = ()) -> dict:
@@ -109,6 +108,15 @@ def test_a_part_from_outside_kicads_library_is_refused():
         site_licences.select(index({}, [elsewhere]), ["parts/LED_D3_0mm.glb"])
 
 
+def test_a_part_from_another_commit_of_kicads_library_is_refused():
+    """The licence was read at the pinned one (OH-385)."""
+    pinned = import_3d_model.KICAD_3D
+    for other in (pinned.rsplit("/", 1)[0] + "/" + "0" * 40, pinned + "0"):
+        elsewhere = {**LED, "source": LED["source"].replace(pinned, other)}
+        with pytest.raises(site_licences.UnlistedModel, match=f"not {pinned}/:"):
+            site_licences.select(index({}, [elsewhere]), ["parts/LED_D3_0mm.glb"])
+
+
 def test_an_index_naming_a_model_that_is_not_on_disk_is_refused():
     with pytest.raises(site_licences.UnlistedModel, match="Arduino-Uno.glb"):
         site_licences.select(index({"Arduino Uno": UNO}), [])
@@ -138,6 +146,35 @@ def test_a_parts_only_notice_says_what_was_done_to_each_part_and_claims_no_board
     assert site_licences.CC_BY_SA_4 in notice
 
 
+def test_the_notice_links_kicads_library_at_its_page_and_names_the_commit():
+    """A raw address with no file after it answers 404 (OH-391)."""
+    selection = site_licences.select(index({}, [LED]), ["parts/LED_D3_0mm.glb"])
+    notice = site_licences.model_notice(selection, {})
+    library, commit = import_3d_model.KICAD_3D.split("/-/raw/")
+    assert f"component meshes from {library} at commit {commit}, " in notice
+
+
+def test_the_notice_names_the_commit_of_every_board_file_pinned_to_one():
+    """So a reader finds the files the licence was read beside (OH-391)."""
+    shipped = {name: row for name, row in site_licences.BOARD_MODELS.items()
+               if isinstance(row, site_licences.Ships)}
+    selection = site_licences.select(
+        index({name: {"file": f"/models/{name}"} for name in shipped}), list(shipped))
+    notice = site_licences.model_notice(
+        selection, dict.fromkeys(site_licences.NOTICE_TEXTS, "text"))
+    sources = {source.name: source.fetch for source in board_sources.SOURCES}
+    unpinned = []
+    for name, row in shipped.items():
+        [line] = [line for line in notice.splitlines() if f"`{name}`" in line]
+        fetch = sources[row.source]
+        if fetch.commit:
+            assert f"{fetch.url} at commit {fetch.commit}, " in line
+        else:
+            assert "commit" not in line
+            unpinned.append(name)
+    assert unpinned == ["Arduino-Uno.glb"]
+
+
 def test_a_shipped_board_drawing_an_mit_part_without_its_notice_is_refused():
     """What a model draws is cited in its own entry; a SparkFun board that
     took an Adafruit part would otherwise ship without Adafruit's notice."""
diff --git a/tools/site_licences.py b/tools/site_licences.py
index 46fa0cb..a05b98f 100644
--- a/tools/site_licences.py
+++ b/tools/site_licences.py
@@ -69,9 +69,10 @@ MODELS = REPO / "webui" / "static" / "models"
 SHIPPED_AS = "CC BY-SA 4.0"
 CC_BY_SA_4 = "https://creativecommons.org/licenses/by-sa/4.0/"
 
-#: Where `models/parts/` comes from: a part from anywhere else is refused.
-#: Read from the importer, which CLAUDE.md names as that URL's one home.
-KICAD_PACKAGES3D = import_3d_model.KICAD_3D.removesuffix("-/raw/master")
+#: KiCad's library, as a page a reader can open, and the commit
+#: `models/parts/` is from. Read from the importer, which CLAUDE.md names as
+#: that URL's one home.
+KICAD_PACKAGES3D, _, KICAD_COMMIT = import_3d_model.KICAD_3D.partition("/-/raw/")
 
 
 #: The licences, as `tools/board_sources.py` names them, a board file may be
@@ -324,10 +325,11 @@ def select(index: dict[str, object], on_disk: list[str]) -> Selection:
         if not entries:
             continue
         for entry in entries:
-            if not str(entry["source"]).startswith(KICAD_PACKAGES3D):
+            # At the pinned commit, whose licence is the one that was read.
+            if not str(entry["source"]).startswith(f"{import_3d_model.KICAD_3D}/"):
                 raise UnlistedModel(
                     f"models/{_file(entry)} is from {entry['source']}, not "
-                    f"{KICAD_PACKAGES3D}: no licence for it is recorded here")
+                    f"{import_3d_model.KICAD_3D}/: no licence for it is recorded here")
         libraries[library] = entries
 
     selected = {**index, "boards": boards, "parts": {**parts, "libraries": libraries}}
@@ -359,18 +361,20 @@ def model_notice(selection: Selection, texts: dict[str, str]) -> str:
     sources = {source.name: source for source in board_sources.SOURCES}
     for name, row in sorted(selection.shipped.items()):
         source = sources[row.source]
+        at = f" at commit {source.fetch.commit}" if source.fetch.commit else ""
         lines.append(f"* `{name}`: from {source.vendor}'s board file, "
-                     f"{source.fetch.url}, {source.licence.name}.")
+                     f"{source.fetch.url}{at}, {source.licence.name}.")
         lines.extend(f"  It also draws parts out of {key}, under the MIT licence "
                      f"below." for key in row.notices)
     parts = [entry for entries in selection.index["parts"]["libraries"].values()
              for entry in entries]
     if parts:
-        lines += ["", f"`parts/` holds component meshes from {KICAD_PACKAGES3D}, "
-                      f"{COMPONENTS.split(': ')[1]}, published here under "
-                      f"[{SHIPPED_AS}]({CC_BY_SA_4}). Changes were made: each is "
-                      "KiCad's STEP file named below, tessellated into a glTF mesh "
-                      "by OpenHardware's tools/import_3d_model.py.", ""]
+        lines += ["", f"`parts/` holds component meshes from {KICAD_PACKAGES3D} "
+                      f"at commit {KICAD_COMMIT}, {COMPONENTS.split(': ')[1]}, "
+                      f"published here under [{SHIPPED_AS}]({CC_BY_SA_4}). "
+                      "Changes were made: each is KiCad's STEP file named below, "
+                      "tessellated into a glTF mesh by OpenHardware's "
+                      "tools/import_3d_model.py.", ""]
         lines += [f"* `{_file(entry)}`: {entry['source']}" for entry in parts]
     named = sorted({key for row in selection.shipped.values() for key in row.notices})
     for key in named:
```

**Note 2026-12-24:** Milestone 5 landed; the rest waits for the owner. OH-245 is still in-progress and holds tools/site_licences.py and tests/rules/test_site_licences.py. Asked of the owner or the stand-in: close OH-245, or have it lend those two files, then hand this out again. Until then the NOTICE on master still links the address that answers 404, so do not push a v* tag.

**Note 2026-12-24:** Duel criteria: 1. a test fails unless the parts paragraph names the library's page and the full commit: pass. 2. a test fails if a shipped board pinned to a commit is listed without it: pass. 3. a part at another commit, or at the pin with a character added, is refused: pass. 4. the address in a NOTICE build_site.models() wrote answers 200: pass. 5. test_site_build.py passes with site_licences.py unfixed and fixed: pass. 6. the patch cut from this file applies, and its tests and checkall pass in a scratch clone: pass. 7. the hand-off waits for OH-245, refreshes master and checks the claim: pass. 1 to 4 were checked with the patch applied, not on master.

**Note 2026-12-24:** Duel ruling: none

**Note 2026-12-24:** Duel verdict: PASS after 3 rounds. Rounds 1 and 2 failed on the hand-off commands only: the claim check read commits while the patch was still staged, and a failed fetch did not stop the script.

**Note 2026-12-24:** On master with OH-245's two files let go. 71 tests of the two files pass. The library address in a NOTICE written by build_site.models(), from this PC's built models with their index moved to the pinned commit, answers 200; the unchanged index, built before the pin, is refused by the new source check.
