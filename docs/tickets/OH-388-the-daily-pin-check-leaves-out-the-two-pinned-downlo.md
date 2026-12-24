---
id: OH-388
title: 'The daily pin check leaves out the two pinned downloads outside its three
  modules: the Uno''s archive and Blender'
status: in-review
priority: P2
owner: owner
created: '2026-12-24'
---

tools/check_pinned_downloads.py (OH-379) asks every day for each pin of build_compiler.py, build_site.py and site_licences.py. Two pinned downloads a release needs are written elsewhere, so nothing asks for them between releases: the Uno's CAD archive, ARCHIVES in tools/site_models.py with its URL in tools/board_sources.py, and the Blender archive, whose URL and sha256 are in a run step of .github/workflows/pages.yml. If either stops answering or changes its bytes, that is found while releasing, which is what OH-379 is for.

The change: write Blender's pin in Python, where the workflow step and the checker both read it, and have the checker collect it and ARCHIVES by reading them, as it does the other pins. test_every_pin_written_in_the_builds_modules_is_asked_for then has to fail when either is left out. Blender's archive is large, so weigh asking for it daily against asking for its size and checksum only.

Do it after OH-379 and OH-385 are done: OH-379 claims the checker and its test, and OH-385 claims tools/board_sources.py and pins the vendors' git repositories, which are fetched by commit and may belong in the daily check as well. The edit to pages.yml needs a credential with GitHub's workflow scope, so a worker without it hands that push to the owner. Found by the review of OH-379.

## Milestones

- [x] 1. Blender's URL, sha256 and size are written in `tools/get_blender.py` as the `build_site.Pinned` the daily check collects, and a test fails when `pages.yml` downloads any other Blender
- [x] 2. With no network, the module fetches a pinned archive, unpacks it and prints the directory for `GITHUB_PATH`; wrong bytes stop it with nothing unpacked
- [x] 3. A real run gets Blender 4.5.18 into an empty cache, and what it unpacked runs
- [x] 4. `tools/check_pinned_downloads.py` asks for Blender's pin and each of `site_models.ARCHIVES`, and its test fails when either is left out (its files are OH-379's)
- [x] 5. `pages.yml` runs `tools/get_blender.py` in place of its own URL and sha256 (OH-245's file, and a push with GitHub's `workflow` scope)
- [ ] 6. On a hosted runner, `tools/get_blender.py` gets Blender: a run of Pages and one of Pinned downloads show it

**Note 2026-12-24:** Skipped, nothing changed in the code. Set back to open at P2. The ticket says to do it after OH-379 and OH-385, and both are still in progress. tools/check_pinned_downloads.py and tests/rules/test_pinned_downloads.py, which this has to edit, are claimed by OH-379 and are not on origin/master yet. .github/workflows/pages.yml, where Blender's pin is now, is claimed by OH-245 (in progress), and pushing an edit to it needs the GitHub workflow scope, which workers do not have. tools/site_models.py (OH-245) and tools/board_sources.py (OH-385) are only read for the Uno's archive. No touches are set here, because two open claims on one file fail the claim check, so nothing holds this ticket back by itself: hand it out once OH-379, OH-385 and OH-245 are done.

**Note 2026-12-24:** Taken again for the part no other ticket holds: Blender's pin in Python, in a new tools/get_blender.py with a test of its own. Milestones 4 and 5 edit files OH-379 and OH-245 still claim, so they wait for those two.

**Note 2026-12-24:** Milestones 1 to 3 done: tools/get_blender.py holds the pin and the fetch. The real run took 4 minutes from an empty cache at about 3 MB/s, and the Blender it unpacked says 4.5.18.

Decided: the daily check downloads Blender whole. Size and published checksum alone (a HEAD, and Blender's own blender-4.5.18.sha256, which lists the pinned hash) would need a second route in the checker, and would not notice changed bytes of the same size behind an unchanged checksum file. The whole file is 378 MB on top of about 1 GB, in a job allowed 60 minutes.

### What is left

Milestone 4, once OH-379 has landed. Tried on a scratch copy of its commit 419316d8: its 7 tests pass, taking out either pin fails test_every_pin_written_in_the_builds_modules_is_asked_for, the imports need no package, and the checker's own fetch got the Uno's archive. Save as a file and `git apply`:

```diff
--- a/tools/check_pinned_downloads.py
+++ b/tools/check_pinned_downloads.py
@@ -28,9 +28,11 @@
 if str(REPO) not in sys.path:
     sys.path.insert(0, str(REPO))
 
-from tools import build_compiler, build_site, compiler_pins, site_licences  # noqa: E402
+from tools import (  # noqa: E402
+    board_sources, build_compiler, build_site, compiler_pins, get_blender, site_licences,
+    site_models)
 
-MODULES = (build_compiler, build_site, site_licences)
+MODULES = (build_compiler, build_site, get_blender, site_licences)
 Pin = build_compiler.Pinned | build_site.Pinned | site_licences.Pinned
 
 #: How long a server may say nothing, where the fetch sets no limit of its own:
@@ -51,7 +53,10 @@
 
 def pins() -> list[Pin]:
     """Every pin the build's modules hold, once each."""
-    return list(dict.fromkeys(pin for module in MODULES for pin in pins_in(vars(module))))
+    archives = [build_site.Pinned(board_sources.source(name).fetch.url, pin.sha256, pin.size)
+                for name, pin in site_models.ARCHIVES.items()]
+    return list(dict.fromkeys(
+        [*(pin for module in MODULES for pin in pins_in(vars(module))), *archives]))
 
 
 def fetch(pin: Pin) -> pathlib.Path:
--- a/tests/rules/test_pinned_downloads.py
+++ b/tests/rules/test_pinned_downloads.py
@@ -17,7 +17,8 @@
 import yaml
 
 from tools import (
-    build_compiler, build_site, check_pinned_downloads, compiler_pins, site_licences)
+    board_sources, build_compiler, build_site, check_pinned_downloads, compiler_pins,
+    get_blender, site_licences, site_models)
 
 BODY = b"the pinned bytes"
 SHA256 = hashlib.sha256(BODY).hexdigest()
@@ -42,10 +43,12 @@
 
 def test_every_pin_written_in_the_builds_modules_is_asked_for():
     asked = {pin.url for pin in check_pinned_downloads.pins()}
-    for module in (build_compiler, build_site, site_licences):
+    for module in (build_compiler, build_site, get_blender, site_licences):
         written = _urls_written_in(module)
         assert written, module.__name__
         assert written <= asked, f"{module.__name__}: {sorted(written - asked)}"
+    archives = {board_sources.source(name).fetch.url for name in site_models.ARCHIVES}
+    assert archives and archives <= asked, sorted(archives - asked)
 
 
 def test_no_two_pins_share_a_cache_file():
```

The vendors' git repositories OH-385 pins are not in that patch: they are commits and not files with a sha256, so the checker's fetch does not fit them. Weigh them when OH-385 has landed.

Milestone 5, once OH-245 is done, by someone whose push credential has GitHub's `workflow` scope: in pages.yml the step "Blender, for the part nobody publishes" becomes the one line below. test_get_blender.py already accepts exactly that line. The step loses curl's `--retry 5`; build_site.fetch_pinned tries once, as it does for every other pin.

```yaml
        run: python tools/get_blender.py "$RUNNER_TEMP" >> "$GITHUB_PATH"
```

**Note 2026-12-24:** Milestone 4's patch and milestone 5's line are applied on the local branch workflow-tickets, after OH-379, OH-383 and OH-386 gave up their claims; the patch went on unchanged. The checker now asks for 43 pins, about 1.4 GB with Blender, and its imports need no package. test_every_pin_written_in_the_builds_modules_is_asked_for fails with either addition taken out. On Ubuntu 24.04 the tests of this ticket and of pages.yml give 26 passed and no skip. The pins were not downloaded and the site was not built. Milestone 5 waits for the push. The vendors' git repositories OH-385 pins are still not in the daily check: they are commits, which its fetch does not fit.

**Note 2026-12-24:** Milestone 5 is on master as 3e7396f, and its tests passed there in rules run 51525612038. But the Python fetch does not get Blender on a hosted runner: in Pinned downloads run 51525619100 download.blender.org answered HTTP 403 twice, 12 seconds apart. The same URL answered curl on hosted runners in Pages runs 51490078279, 51511979136 and 51519883144 (v0.1.1, 05:42 UTC), the last 38 minutes before. From a desktop it answers 206 to curl, to Python's urllib and to any User-Agent tried. So the likely cause is that the server refuses urllib's User-Agent from a hosted runner's address; one runner's address being refused is not ruled out, and only a run there can tell. Until this is settled, expect the Pages build, a release's included, to stop at 'Blender, for the part nobody publishes'. Two ways out: put curl back in that step, which is known to work and leaves the daily check red; or have build_site.fetch_pinned send a User-Agent that names this project, which is not proven. Milestone 6 added for it. The claims on pages.yml, tools/check_pinned_downloads.py and tests/rules/test_pinned_downloads.py end here, their edits being on master.

**Note 2026-12-24:** The likely cause in the note above is wrong. OH-408 asked from 113 hosted runners: all 13 in AWS us-east-1 were refused, whatever the client called itself, and the 100 elsewhere were answered. So a User-Agent would not have helped, and that change was dropped before it was pushed. OH-408 moves the pin to a mirror; this ticket's claims on tools/get_blender.py and its test end here for it. Milestone 6 is met by the first runs after that.
