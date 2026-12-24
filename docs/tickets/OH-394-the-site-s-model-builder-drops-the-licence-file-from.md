---
id: OH-394
title: The site's model builder drops the licence file from the Uno's archive
status: done
priority: P2
owner: oh-394-worker
created: '2026-12-24'
touches:
- tools/site_models.py
- tests/rules/test_site_models.py
---

`unpack()` in `tools/site_models.py` keeps the `.brd` and `.sch` of the Uno's
pinned archive and drops the rest, `License.txt` with them. The `arduino-uno`
row of `tools/board_sources.py` reads its licence from that file, so in a tree
that script has run in,
`test_a_licence_read_from_a_fetched_file_is_in_that_file` in
`tests/rules/test_board_sources.py` fails: the source is fetched and does not
hold the file its licence is read from. CI does not see it, because there the
test skips. This was item 4 of OH-392.

Done when `unpack()` also writes the file the row's licence names, a test in
`tests/rules/test_site_models.py` fails without that, and the test above passes
in a tree `tools/site_models.py` has filled.

Waits for OH-245, which claims `tools/site_models.py` and
`tests/rules/test_site_models.py`; claim them when that ticket is done.

**Note 2026-12-24:** Skipped by the batch-oh-393 small-ticket run and raised to P2: the fix is in unpack() of tools/site_models.py and its test in tests/rules/test_site_models.py, both claimed by OH-245 (in progress), so neither can be edited now. Nothing was edited.

## Milestones

- [x] 1. A test in `tests/rules/test_site_models.py` fails on today's `unpack()` because the file the row's licence names is not written, and passes with the fix.
- [x] 2. In a tree whose `arduino-uno` source `unpack()` filled from the real pinned archive, `test_a_licence_read_from_a_fetched_file_is_in_that_file` fails on today's master and does not fail with the fix.
- [x] 3. The rest of `tests/rules` and every row of `tools/checkall.py` are as on master with the fix, but for the claim check on files OH-245 holds.
- [x] 4. The change is on origin/master, once OH-245 lets go of `tools/site_models.py` and `tests/rules/test_site_models.py`.

**Note 2026-12-24:** Taken. OH-245 (in progress) still claims both files, so neither is claimed or edited here; the fix is built and tested on a scratch clone. tools/tickets.py has no milestone command, so the milestones are the list above.

**Note 2026-12-24:** Milestones 1 to 3 were run on clones of master at c3c5627f.
With `unpack()` taking the licence but not writing it, the changed test fails at
`landed ==`; with the fix the file's 4 tests pass. On the real pinned archive,
master lands the `.brd` and `.sch`, and
`test_a_licence_read_from_a_fetched_file_is_in_that_file` fails. The patch lands
`License.txt` too, and that test checks `arduino-uno` and then skips, because the
other sources are not fetched. The real `main()`, with its real download and only
the compose steps stubbed, lands all three files. With nothing fetched,
`tests/rules` gives 1018 passed and none failed, and the other six suites pass.
Every other `tools/checkall.py` row passes, but for the three that skip without a
PICSimLab source checkout, and the claim check, which names OH-245's two files.
An Opus critic approved the patch.

**Note 2026-12-24:** A tree that holds the Uno's files and no other board's, and no
built `USB_B_PN61729`, fails seven more tests of `tests/rules`, on master and with
the patch alike: six in `test_compose_board_3d.py` and one in `test_eagle.py`. They
want the built part or a second board. `tools/site_models.py` leaves both.

**Note 2026-12-24:** Landing came back: both files are claimed by OH-245, which is
in progress, and borrowing them is the owner's to allow. So the patch below waits.

## To land it

1. When OH-245 no longer claims the two files, `start` this ticket and claim both
   with `set --touch tools/site_models.py tests/rules/test_site_models.py`.
2. Apply the patch below from the repository root with `git apply -3`.
3. Run `pytest tests/rules/test_site_models.py tests/rules/test_board_sources.py`,
   then `python tools/checkall.py`.
4. Push, tick milestone 4, and set the ticket done.

## The patch

```diff
diff --git a/tests/rules/test_site_models.py b/tests/rules/test_site_models.py
index 3f973125..b77e5106 100644
--- a/tests/rules/test_site_models.py
+++ b/tests/rules/test_site_models.py
@@ -36,19 +36,26 @@ def _zip(members: dict[str, bytes]) -> bytes:
     return out.getvalue()
 
 
-def test_an_archive_lands_its_board_files_and_nothing_else(tmp_path):
-    data = _zip({"cad/board.brd": b"b", "../../up.sch": b"s", "cad/run.py": b"x"})
+def test_an_archive_lands_its_board_files_its_licence_and_nothing_else(tmp_path):
+    """The licence is the file the source's row was read from: without it
+    `test_a_licence_read_from_a_fetched_file_is_in_that_file` fails in a tree
+    this filled (OH-394)."""
+    licence = board_sources.source("arduino-uno").licence.file
+    data = _zip({"cad/board.brd": b"b", "../../up.sch": b"s", "cad/run.py": b"x",
+                 f"cad/{licence}": b"l", f"__MACOSX/cad/._{licence}": b"m"})
     dest = tmp_path / "deep" / "er" / "uno"
-    site_models.unpack(data, Pin(len(data), hashlib.sha256(data).hexdigest()), dest)
+    site_models.unpack(data, Pin(len(data), hashlib.sha256(data).hexdigest()), dest,
+                       licence)
     landed = sorted(path.relative_to(tmp_path).as_posix()
                     for path in tmp_path.rglob("*") if path.is_file())
-    assert landed == ["deep/er/uno/board.brd", "deep/er/uno/up.sch"]
+    assert landed == [f"deep/er/uno/{licence}", "deep/er/uno/board.brd",
+                      "deep/er/uno/up.sch"]
 
 
 def test_an_archive_that_is_not_the_pinned_one_lands_nothing(tmp_path):
     data = _zip({"board.brd": b"b"})
     with pytest.raises(SystemExit, match="is pinned"):
-        site_models.unpack(data, Pin(len(data), "0" * 64), tmp_path / "uno")
+        site_models.unpack(data, Pin(len(data), "0" * 64), tmp_path / "uno", "")
     assert not (tmp_path / "uno").exists()
 
 
diff --git a/tools/site_models.py b/tools/site_models.py
index 9ea02b8d..c1b4ae5f 100644
--- a/tools/site_models.py
+++ b/tools/site_models.py
@@ -57,8 +57,8 @@ def boards() -> dict[str, str]:
             if isinstance(row, site_licences.Ships)}
 
 
-def unpack(data: bytes, pin: Pin, dest: pathlib.Path) -> None:
-    """The board files in a pinned archive, flat into `dest`."""
+def unpack(data: bytes, pin: Pin, dest: pathlib.Path, licence: str) -> None:
+    """The board files in a pinned archive and its `licence` file, flat into `dest`."""
     got = Pin(len(data), hashlib.sha256(data).hexdigest())
     if got != pin:
         raise SystemExit(f"{dest.name}: the archive is {got}, and {pin} is pinned")
@@ -66,7 +66,7 @@ def unpack(data: bytes, pin: Pin, dest: pathlib.Path) -> None:
     with zipfile.ZipFile(io.BytesIO(data)) as archive:
         for member in archive.namelist():
             name = pathlib.PurePosixPath(member).name
-            if name.endswith((".brd", ".sch")):
+            if name.endswith((".brd", ".sch")) or name == licence:
                 (dest / name).write_bytes(archive.read(member))
 
 
@@ -97,7 +97,7 @@ def main() -> int:
             with urllib.request.urlopen(source.fetch.url,
                                         timeout=FETCH_TIMEOUT_S) as response:
                 data = response.read(ARCHIVES[name].size + 1)
-            unpack(data, ARCHIVES[name], source.dest(REPO))
+            unpack(data, ARCHIVES[name], source.dest(REPO), source.licence.file)
         else:
             _run("get_board_sources.py", name)
         for part in MODELLED.get(name, ()):
```

**Note 2026-12-24:** Landed by OH-245's session once it let go of the two files: the patch above, unchanged.
