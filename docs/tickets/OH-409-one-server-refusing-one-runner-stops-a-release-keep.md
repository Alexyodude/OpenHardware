---
id: OH-409
title: 'One server refusing one runner stops a release: keep the pinned downloads
  the daily check verified, and build Pages from them'
status: blocked
priority: P2
owner: oh-409-worktree
created: '2026-12-24'
---

From MOI-2581, the class behind OH-408. The Pages build downloads every pinned file from its publisher's server while it runs, and keeps none for the next build. So one server refusing the one runner a release lands on stops the release, although the same bytes were checked that morning by the daily pin check (OH-379). OH-408's case: Blender's server refuses GitHub's runners in us-east-1, about one run in nine. A second case turned up while testing OH-408's change: one runner of four could not reach ftp.gnu.org (`Network is unreachable`, 8 pins, asked for twice, run 51532344716), while the other three got the same 8 files in the same minute. OH-408 does not help there, which is why this is P2. Today's way out is to run the job again, which usually lands in another region.

WHY IT GOT THROUGH. OH-388 moved Blender's download into tools/get_blender.py and ran it for real once, on a desktop. No step asks a new pin's server from the runners a release uses before the change lands, and one hosted run would have passed about eight times in nine, so a check at landing would not have stopped it reliably. The daily check did what it is for: it found this on its first run, before a release.

THE CHANGE. The daily check saves the files it has just verified in GitHub's Actions cache, and pages.yml restores them before it builds. The daily check itself still starts from nothing, so a server that refuses or withdraws a file still fails it: an early warning instead of a failed release. It would not have made the failed daily run pass; OH-408 does that for Blender.

What it has to get right, from an Opus critic's review of the idea:

1. The checker fetches into a temporary directory and deletes it. After every pin has passed, it has to leave the files in `third_party/site-cache` and `third_party/compiler-cache`, and the save and the restore have to list the same paths.
2. The key is a hash of what `check_pinned_downloads.pins()` returns, matched exactly, with no `restore-keys`: compiler files are cached by name alone, so an older entry with a changed pin would stop the build.
3. When nothing is restored, the build downloads as it does today. A tag pushed soon after a pin changed will miss; running the daily check on master first avoids that.
4. `site_models.main` asks for the Uno's archive with `urlopen`, past the cache. It should go through `build_site.fetch_pinned`.
5. The PlatformIO step of pages.yml runs whatever the cache holds. `compiler_pins.fetch` already does that work, so see whether the step can go.
6. GitHub drops an entry nobody has read for 7 days, and the weekly Pages run (OH-383) sits right at that limit. Have the daily job read the entry too.
7. Both fetches check the size and sha256 of a file they find in the cache, so a bad entry cannot ship, but it stops every build until somebody deletes it. Say how in pages.yml (`gh cache delete`).
8. `test_the_workflow_asks_every_day` allows one `run` step with an exact command, and comments in both workflows say the cache is empty or that nothing is cached.

The files come to about 1.4 GB, and GitHub allows a repository 10 GB. A tag's run can read the entries master made. GitHub's side of this is from its documentation; none of it has been run here.

It covers the pinned downloads only. The build also uses the network for KiCad's and the vendors' board files, emsdk, pip, npm, Chromium and Docker, and those stay as they are.

Turned down: `actions/cache` in pages.yml alone. It is simpler, but it saves once a week, sits at the same 7-day limit, and misses after every pin changed in between.

IT WAITS on OH-388 and OH-379, both in review, which claim files it changes (pages.yml, tools/check_pinned_downloads.py and its test); land OH-408 first. The two workflow files need a push with GitHub's `workflow` scope, so a worker without it leaves that part as a patch.

Done when a Pages run on a runner whose build asks none of the pinned servers builds the site from the restored files, a run with no saved entry still downloads them, and the daily check still fails when a pin's server refuses it.

## Milestones

- [x] 1. tools/site_models.py gets the Uno's archive through `build_site.fetch_pinned`, and a test fails when it asks the network for a file the cache holds
- [x] 2. After every pin has passed, the checker leaves each file where the build's own fetch looks for it, and still asks for each file the cache already held (tests with no network)
- [x] 3. The checker prints one cache key from `pins()`, and a test fails when a changed pin leaves the key as it was
- [ ] 4. The daily workflow and pages.yml name the same key and the same paths, neither has `restore-keys`, and pages.yml has no PlatformIO step (tests read both files)
- [x] 5. After a real run of the checker, every pinned file a Pages build asks for is found with the network taken away
- [ ] 6. On GitHub: a Pages run builds from the restored files, and one with no saved entry downloads them (needs the patch below pushed)

## The patch

The half that needs GitHub's `workflow` scope: both workflows, their tests, and a step in docs/releases/publishing.md. It applies to master as it stood on 2026-12-24, with OH-416's patch on it. The owner lands it in this order:

1. OH-408's patch. It touches none of the same files, but the daily check saves its files only when all 43 pins pass in one run, and until OH-408 lands Blender's server refuses about one run in nine.
2. The one below. Save it to a file, `git apply` it from the repository root, and run `python -m pytest -q tests/rules/test_pinned_downloads.py tests/webui/test_pages_workflow.py`.
3. Push, with a credential that has the scope (`gh auth refresh -s workflow`). The owner's PC pushed OH-416's patch, so it has one.

Then prove milestone 6, which nothing here could:

1. `gh workflow run Pages -R Alexyodude/OpenHardware --ref master` before any daily run has saved an entry: its log says the cache was not found, and it downloads.
2. `gh workflow run "Pinned downloads" -R Alexyodude/OpenHardware --ref master`, and wait for it to pass. `gh cache list -R Alexyodude/OpenHardware --key pinned-downloads-` then shows one entry.
3. The Pages run again: its log says the cache was restored, and no line starts with `fetching`. That line covers the 35 compiler pins only. The site's 8, Blender's among them, print nothing when they are downloaded; for those, see that the entry `gh cache list` shows is about 1.4 GB, since the compiler's files alone are 1.0 GB.

Both of those runs are on master. That a tag's run can read master's entry is from GitHub's documentation, and the first release after the push is what shows it.

```diff
diff --git a/.github/workflows/pages.yml b/.github/workflows/pages.yml
index d880f5ac..aebc1a22 100644
--- a/.github/workflows/pages.yml
+++ b/.github/workflows/pages.yml
@@ -61,11 +61,11 @@ jobs:
     # on every run (tools/build_compiler.py): on an eight-thread desktop,
     # from new Docker volumes, 616 s for the AVR toolchain with its bundle,
     # 11 min for the Arm one and 12.5 min for the RISC-V one, 30 min for the
-    # whole site build (docs/research/web-compile/README.md), and it fetches
-    # about 1 GB of pinned sources and releases. On a hosted runner, which has
-    # four cores, the whole job took 53, 54 and 61 minutes (runs 51397618709,
-    # 51412199538 and 51378007260) before it built the 3D models too. Nothing
-    # is cached between runs.
+    # whole site build (docs/research/web-compile/README.md). On a hosted
+    # runner, which has four cores, the whole job took 53, 54 and 61 minutes
+    # (runs 51397618709, 51412199538 and 51378007260) before it built the 3D
+    # models too. Of what it makes, nothing is cached between runs; the 1.4 GB
+    # of pinned files it starts from are, below.
     timeout-minutes: 150
     steps:
       # Nothing later pushes, so the token is not left in .git/config
@@ -112,29 +112,25 @@ jobs:
       - name: Build the cores
         run: python tools/build_core.py
 
-      # PlatformIO's registry answers a plain download with 403 and says to
-      # use PlatformIO Core, so that client fetches the one pinned file kept
-      # only there. tools/build_compiler.py then finds it in its cache and
-      # checks it like every other. In an environment of its own, so the
-      # tests below run without PlatformIO.
-      - name: The pinned file PlatformIO's registry gives only its own client
-        env:
-          PLATFORMIO_CORE_DIR: ${{ runner.temp }}/platformio
-          PLATFORMIO_SETTING_ENABLE_TELEMETRY: "no"
-        run: |
-          python -m venv "$RUNNER_TEMP/pio"
-          "$RUNNER_TEMP/pio/bin/pip" install platformio==6.2.0
-          "$RUNNER_TEMP/pio/bin/pio" pkg install --global --tool platformio/framework-cmsis-atmel@1.2.2
-          python - <<'EOF'
-          import os, pathlib, shutil
-          from tools import build_compiler
-          pin = build_compiler.CMSIS_ATMEL
-          downloads = pathlib.Path(os.environ["PLATFORMIO_CORE_DIR"], ".cache", "downloads")
-          [found] = [path for path in downloads.iterdir()
-                     if build_compiler.sha256_of(path) == pin.sha256]
-          build_compiler.CACHE.mkdir(parents=True, exist_ok=True)
-          shutil.copyfile(found, build_compiler.CACHE / pin.name)
-          EOF
+      # The pinned files, as the daily check left them
+      # (.github/workflows/pinned-downloads.yml), so no server they come from
+      # can stop a release (OH-409). With no entry for exactly these pins,
+      # each step below downloads its own.
+      #
+      # Every file is still held to its size and sha256 where it is used, so a
+      # bad entry cannot ship, but it stops every build until it is deleted:
+      #   gh cache list --key pinned-downloads-
+      #   gh cache delete <key>
+      - name: The key of the pinned downloads
+        id: pins
+        run: python tools/check_pinned_downloads.py --key >> "$GITHUB_OUTPUT"
+
+      - uses: actions/cache/restore@v6
+        with:
+          key: ${{ steps.pins.outputs.key }}
+          path: |
+            third_party/compiler-cache
+            third_party/site-cache
 
       # The meshes are gitignored, so without this step every board on the site
       # is a bare footprint and its bench has no parts (OH-245). Blender makes
diff --git a/.github/workflows/pinned-downloads.yml b/.github/workflows/pinned-downloads.yml
index eedb5052..452b9a74 100644
--- a/.github/workflows/pinned-downloads.yml
+++ b/.github/workflows/pinned-downloads.yml
@@ -4,9 +4,14 @@
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
 #
 # With Blender, the site build fetches 1.4 GB from other people's servers, and
-# asks for a file only when its cache lacks it. The one build that starts with
-# an empty cache is Pages, which is a release, so without this a withdrawn
+# asks for a file only when its cache lacks it. The one build that starts on a
+# new machine is Pages, which is a release, so without this a withdrawn
 # download is found while releasing.
+#
+# A run that passes leaves the files in GitHub's cache, and pages.yml builds
+# from them (OH-409). The check itself never reads them: it asks every server,
+# every day. After a pin changes, run this by hand on master before a release:
+# until a run has passed with the new pin, Pages downloads everything itself.
 
 name: Pinned downloads
 
@@ -31,4 +36,19 @@ jobs:
         with:
           python-version: "3.14"
 
-      - run: python tools/check_pinned_downloads.py
+      - name: The cache's key
+        id: pins
+        run: python tools/check_pinned_downloads.py --key >> "$GITHUB_OUTPUT"
+
+      # Saved when the job has passed, if no entry has this key yet. It is
+      # restored for one reason: GitHub drops an entry nobody has read for
+      # seven days, and Pages runs once a week.
+      - uses: actions/cache@v6
+        with:
+          key: ${{ steps.pins.outputs.key }}
+          path: |
+            third_party/compiler-cache
+            third_party/site-cache
+
+      - name: Ask for every pinned download
+        run: python tools/check_pinned_downloads.py
diff --git a/docs/releases/publishing.md b/docs/releases/publishing.md
index b1835423..49c0afae 100644
--- a/docs/releases/publishing.md
+++ b/docs/releases/publishing.md
@@ -60,6 +60,11 @@ Shown for 0.1.1.
 #    needs a credential with the `workflow` scope: gh auth refresh -s workflow
 git push origin master
 
+#    If a pinned download changed since the last "Pinned downloads" run, run it
+#    now and wait for it to pass: the release then builds from the files it saves
+#    and asks none of their servers.
+gh workflow run "Pinned downloads" -R Alexyodude/OpenHardware --ref master
+
 # 2. The tag, which starts the workflow. The workflow refuses a tag that is
 #    not "v" and pyproject.toml's version.
 git tag -a v0.1.1 -m "OpenHardware 0.1.1"
diff --git a/tests/rules/test_pinned_downloads.py b/tests/rules/test_pinned_downloads.py
index 4414dc2a..76df40aa 100644
--- a/tests/rules/test_pinned_downloads.py
+++ b/tests/rules/test_pinned_downloads.py
@@ -218,5 +218,6 @@ def test_the_workflow_asks_every_day():
     assert workflow["permissions"] == {"contents": "read"}
     [job] = workflow["jobs"].values()
     assert not {"if", "continue-on-error", "permissions"} & set(job)
-    [check] = [step for step in job["steps"] if "run" in step]
-    assert check == {"run": "python tools/check_pinned_downloads.py"}
+    [_, check] = [step for step in job["steps"] if "run" in step]
+    assert check["run"] == "python tools/check_pinned_downloads.py"
+    assert not {"if", "continue-on-error"} & set(check)
diff --git a/tests/webui/test_pages_workflow.py b/tests/webui/test_pages_workflow.py
index 088041e7..89284c5d 100644
--- a/tests/webui/test_pages_workflow.py
+++ b/tests/webui/test_pages_workflow.py
@@ -18,7 +18,6 @@ import hashlib
 import http.server
 import os
 import pathlib
-import re
 import shutil
 import subprocess
 import sys
@@ -185,12 +184,31 @@ def test_only_a_tags_run_waits_with_the_releases():
     assert len({"pages", group("branch", 1), group("branch", 2)}) == 3
 
 
-def test_the_file_only_platformio_can_fetch_is_there_before_the_site_is_built():
-    names = [step.get("name") for step in _jobs()["build"]["steps"]]
-    fetch = "The pinned file PlatformIO's registry gives only its own client"
-    assert names.index(fetch) < names.index("Build the site")
-    package = re.search(r"--tool platformio/(\S+)", _step("build", fetch)["run"])[1]
-    assert build_compiler.CMSIS_ATMEL.name == package.replace("@", "-") + ".tar.gz"
+def test_the_build_starts_from_the_files_the_daily_check_saved():
+    """Under the same key and paths, or GitHub finds nothing, says so in the log
+    and lets the build download everything (OH-409)."""
+    daily = yaml.safe_load(WORKFLOW.with_name("pinned-downloads.yml").read_text("utf-8"))
+    pages = _jobs()["build"]["steps"]
+    [save] = [step for step in daily["jobs"]["check"]["steps"]
+              if step.get("uses", "").startswith("actions/cache@")]
+    [restore] = [step for step in pages
+                 if step.get("uses", "").startswith("actions/cache/restore@")]
+    assert restore["with"] == save["with"]
+    assert save.keys() == restore.keys() == {"uses", "with"}, "neither is ever left out"
+    assert save["with"].keys() == {"key", "path"}, "no restore-keys: other pins' files"
+    assert save["with"]["path"].split() == [
+        cache.relative_to(build_site.REPO).as_posix()
+        for cache in (build_compiler.CACHE, build_site.CACHE)]
+    for steps, uses in ((daily["jobs"]["check"]["steps"], save), (pages, restore)):
+        [key] = [step for step in steps if step.get("id") == "pins"]
+        assert key["run"] == 'python tools/check_pinned_downloads.py --key >> "$GITHUB_OUTPUT"'
+        assert uses["with"]["key"] == "${{ steps.pins.outputs.key }}"
+        assert steps.index(key) < steps.index(uses)
+    assert not [step for step in pages if "platformio" in step.get("run", "").lower()]
+    uses_a_pin = [step for step in pages if "tools/get_blender.py" in step.get("run", "")
+                  or "tools/site_models.py" in step.get("run", "")
+                  or "tools/build_site.py" in step.get("run", "")]
+    assert len(uses_a_pin) == 3 and pages.index(restore) < min(map(pages.index, uses_a_pin))
 
 
 def _publish_source(tmp_path: pathlib.Path, *, on_release: bytes | None,
```

**Note 2026-12-24:** In two halves, because this machine's GitHub token has no `workflow` scope. On master from here: the checker leaves each file that passed where the build looks for it, `--key` names exactly these pins, and tools/site_models.py gets the Uno's archive through the shared cache. Until the patch above is pushed nothing saves or restores those files, so a release still downloads everything. That is why this ticket is blocked and not done.

**Note 2026-12-24:** What was checked. A real run of the checker got all 43 pins and exited 0 (1,017 MB for the compilers, 385 MB for the site). With those files and no network at all, in a container, every pin was found, tools/compiler_pins.py and tools/get_blender.py exited 0, and the Uno's archive was found; with an empty cache all 43 were missing. The real run was made before OH-416's retry and OH-389's change to tools/build_compiler.py reached master, the run without a network after both. Fourteen deliberate faults, one at a time, in the checker and in both workflows each turn a test red. `actionlint` 1.7.7 finds nothing in the two files that it does not find on master. Milestone 4's tests pass with the patch applied; it stays unticked until the patch is on master.

**Note 2026-12-24:** What an Opus critic's review left open. The key does not cover how the two `fetch_pinned` functions name their files: a change to that makes every restored file useless, and the build downloads as it does today, until the entry is deleted or a pin changes. A restore that breaks off while unpacking can leave a cut file, which stops that one build at its size check; run it again. The PlatformIO step of pages.yml goes with the patch, since OH-389's build gets that file itself. IT WAITS above is out of date: OH-388's and OH-379's changes are on master. This ticket gives up its claims with this note, as what is left is the owner's push.

**Note 2026-12-24:** Waiting on the owner, per MOI's blocked sweep: Run `gh auth refresh -s workflow` to add the workflow scope to this machine's GitHub token, then run `git push origin master` to push the patch that makes the daily check save files and pages.yml restore them. It is on the To do list as blocked-openhardware-64049d-OH-409; ticking it done there reopens this ticket.
