---
id: OH-408
title: 'Blender''s own server refuses GitHub''s runners in us-east-1, so the Pages
  build and the daily pin check fail there: pin a mirror'
status: done
priority: P2
owner: session/b506e193
created: '2026-12-24'
touches:
- tools/get_blender.py
- tests/rules/test_get_blender.py
---

From MOI-2581. The daily check of the pinned downloads failed in its first run on master (51525619100, 3e7396f): download.blender.org answered 403 twice for the Blender archive, and the other 42 pins were fine. The Pages build makes the same fetch, so a release stops at the same place when it lands on such a runner.

THE CAUSE. Cloudflare, in front of download.blender.org, gives GitHub's runners in AWS us-east-1 its browser challenge (403, `cf-mitigated: challenge`). Asked from 113 hosted runners on 2026-12-24, on a throwaway branch: all 13 in us-east-1 were refused, and the 100 in other regions were answered. That is about one run in nine. Python's urllib, a named client and curl were refused alike, for the 30 seconds they were tried, so neither another User-Agent nor asking again on the same runner helps. The link is not dead and the bytes have not changed.

THE CHANGE is one URL: Blender's pin moves to the mirror at Berkeley, https://mirrors.ocf.berkeley.edu/blender/, with the same size and sha256. Its file was downloaded whole and matches both. A new test refuses download.blender.org as the pin's host, because the next version bump would copy Blender's own address, and the daily check would miss that on most days. The old second half of `test_pages_gets_the_pinned_blender_and_no_other` goes: it asked for a pages.yml step that names download.blender.org and the pin's URL together, which can no longer be, and pages.yml already runs tools/get_blender.py.

CHECKED, on a copy of master 733b140:
- `python -m pytest -q tests/rules/test_get_blender.py tests/rules/test_pinned_downloads.py`: 13 pass. Without the new URL the new test fails.
- On GitHub: 4 us-east-1 runners that download.blender.org had just refused ran the whole patched check, and all 4 got Blender from the mirror with the pinned bytes. On 3 of them all 43 pins passed (runs 51532336302, 51532336335 and 51532341209). The fourth run, 51532344716, failed for another reason: that runner could not reach ftp.gnu.org at all, for 8 pins asked for twice, while the other three got the same 8 files in the same minute. This change does nothing about that; OH-409 does.
- The mirror answered all 40 runners that asked it, at 6 to 26 MB/s. That was within minutes on one day, so it says nothing about its uptime over months; the daily check will.
- An Opus critic confirmed the change.

Not read by anyone here: Blender's own list of mirrors, because blender.org refuses automated reads. A web search says its credits page (blender.org/about/website) names this one.

Turned down: keeping Blender's address and trying a mirror after it. The daily check asks for each pin's URL, so it would have to learn about second addresses or go on failing.

IT WAITS on OH-388, which is in review and claims both files. OH-388's own changes are all on master, pages.yml included, so it seems to need only closing. After that: save the patch below to a file, `git apply` it from the repository root, run the two test files, and land it. No workflow file changes, so no `workflow` scope is needed.

```diff
diff --git a/tests/rules/test_get_blender.py b/tests/rules/test_get_blender.py
index 61450c72..a41c57eb 100644
--- a/tests/rules/test_get_blender.py
+++ b/tests/rules/test_get_blender.py
@@ -9,9 +9,9 @@ from __future__ import annotations
 import hashlib
 import http.client
 import io
-import re
 import sys
 import tarfile
+import urllib.parse
 
 import pytest
 import yaml
@@ -68,19 +68,14 @@ def test_a_download_cut_short_names_what_was_asked_for(monkeypatch, tmp_path):
         get_blender.main()
 
 
+def test_blender_is_not_asked_for_where_some_runners_are_refused():
+    """download.blender.org answers GitHub's runners in AWS us-east-1 with 403."""
+    assert urllib.parse.urlsplit(get_blender.BLENDER.url).hostname != "download.blender.org"
+
+
 def test_pages_gets_the_pinned_blender_and_no_other():
-    """By this module, or by the URL and sha256 written here, checked."""
     workflow = yaml.safe_load((build_site.REPO / ".github" / "workflows"
                                / "pages.yml").read_text(encoding="utf-8"))
     [run] = [step["run"] for job in workflow["jobs"].values()
              for step in job["steps"] if "blender" in step.get("run", "").lower()]
-    if "tools/get_blender.py" in run:
-        assert run.strip() == 'python tools/get_blender.py "$RUNNER_TEMP" >> "$GITHUB_PATH"'
-        return
-    pin = get_blender.BLENDER
-    name = pin.url.rsplit("/", 1)[1].removesuffix(".tar.xz")
-    assert re.findall(r"name=(\S+)", run) == [name]
-    assert run.count("download.blender.org") == 1
-    assert f'"{pin.url.replace(name, "$name")}"' in run
-    assert (f'echo "{pin.sha256}  $RUNNER_TEMP/$name.tar.xz" \\\n'
-            "  | sha256sum --check\n") in run
+    assert run.strip() == 'python tools/get_blender.py "$RUNNER_TEMP" >> "$GITHUB_PATH"'
diff --git a/tools/get_blender.py b/tools/get_blender.py
index 0f1ae349..ae332c36 100644
--- a/tools/get_blender.py
+++ b/tools/get_blender.py
@@ -27,9 +27,11 @@ if str(REPO) not in sys.path:
 from tools import build_site  # noqa: E402
 from tools.build_site import Pinned  # noqa: E402
 
-#: The sha256 is the one Blender publishes beside it, in blender-4.5.18.sha256.
+#: From Berkeley's mirror: download.blender.org answers some of GitHub's runners
+#: with a browser challenge, 403 (those in AWS us-east-1, seen 2026-12-24). The
+#: sha256 is the one Blender publishes, in blender-4.5.18.sha256.
 BLENDER = Pinned(
-    "https://download.blender.org/release/Blender4.5/blender-4.5.18-linux-x64.tar.xz",
+    "https://mirrors.ocf.berkeley.edu/blender/release/Blender4.5/blender-4.5.18-linux-x64.tar.xz",
     "1109ac2261edee8d1074283ddefc6f150a7590e1d6c73ac00144ce64cc81ffad", 377_791_068)
 
 
```

## Milestones

- [x] 1. The mirror's archive, downloaded whole today, has the pinned size and sha256, and the mirror's copy of Blender's checksum file lists that sha256
- [x] 2. The patch in this ticket applies to origin/master, and the tests of tests/rules/test_get_blender.py and tests/rules/test_pinned_downloads.py pass with it
- [x] 3. The new test fails when the pin's URL goes back to download.blender.org
- [x] 4. `tools/get_blender.py` with the patch gets Blender from the mirror into an empty cache, and what it unpacked runs and says 4.5.18
- [x] 5. The patch is on origin/master (needs OH-388 closed: it claims both files)

**Note 2026-12-24:** Milestones 1 to 4 checked on a Linux desktop. The mirror's archive is 377,791,068 bytes with the pinned sha256, and the mirror's blender-4.5.18.sha256 lists the same. With the patch the two test files give 13 passed; with the old URL the new test fails. tools/get_blender.py got Blender into an empty cache in 54 seconds and what it unpacked says 4.5.18. An Opus critic approved the diff. One change to the patch above: its comment no longer says Blender lists this mirror, because nobody here has read that list. The same commit is on the local branch oh-408-owner. A test gap that was there before: test_pages_gets_the_pinned_blender_and_no_other reads run steps only, so a uses: step that installs another Blender passes it.

**Note 2026-12-24:** Blocked, not landed: OH-388 is still in-review under owner and claims tools/get_blender.py and tests/rules/test_get_blender.py, so the claim check would refuse the change. All five of OH-388's changes are on master (3e7396f9), its milestone 5 included, though that box is not ticked. Closing it is its owner's call. Once it is done, apply the patch above, run the two test files, tick milestone 5 and land.

**Note 2026-12-25:** Open again: nothing holds the two files any more. OH-388 dropped its claims on them in f0915c5f, four minutes after this was blocked, and tickets.py owner says both are unclaimed. Do not wait for OH-388 to be done: its milestone 6 needs this change on master first. The commit on the local branch oh-408-owner (dc4bc5b4) applies to master e7f84ab6 without a conflict, and there tests/rules/test_get_blender.py and tests/rules/test_pinned_downloads.py give 16 passed; with the old URL the new test fails. The failure came back meanwhile: attempt 1 of Pages run 51598999857 on b0dfb4f stopped on it, on a runner in us-east-1. What is left is milestone 5. From MOI-2621.

**Note 2026-12-25:** The owner line now names the session that blocked this, c422a8ea, instead of oh-408-worktree. That run is over and left nothing unlanded. MOI counts an ended worker on another machine as still holding an open ticket unless the owner line names its session, so under the old name this ticket would not have been handed out. From MOI-2621.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Landed on master as 3a117202. OH-388 had already dropped its claims on both files. Before landing, tools/get_blender.py fetched the archive from the mirror into an empty cache in 48 seconds, the sha256 matched, and what it unpacked says 4.5.18; tools/checkall.py passed; with the old URL the new test fails.

**Note 2026-12-25:** MOI's spec review: passed; no item is unmet in what landed (1 commit; 5 met, 0 unmet, 4 unverified).

- MET: Blender's pin moves to Berkeley's mirror with the same size and sha256 (3a117202 changes only the URL in `tools/get_blender.py` to `mirrors.ocf.berkeley.edu`; sha256 and `377_791_068` are unchanged)
- MET: A new test refuses download.blender.org as the pin's host (`tests/rules/test_get_blender.py` adds `test_blender_is_not_asked_for_where_some_runners_are_refused`, which asserts on the pin's hostname)
- MET: The old second half of `test_pages_gets_the_pinned_blender_and_no_other` is removed (`tests/rules/test_get_blender.py` drops the URL and sha256 branch and keeps the assertion that the step runs `tools/get_blender.py`)
- UNVERIFIED: Milestone 1: the mirror's archive matches the pinned size and sha256, and its checksum file lists that sha256 (Downloading the archive and `blender-4.5.18.sha256` from the mirror, then comparing)
- UNVERIFIED: Milestone 2: the patch applies to origin/master and both test files pass with it (The patch's changes are in 3a117202, but a test run of `test_get_blender.py` and `test_pinned_downloads.py` on that commit would show they pass)
- MET: Milestone 3: the new test fails when the pin's URL goes back to download.blender.org (The added assertion requires a hostname other than `download.blender.org`, so the old URL fails it)
- UNVERIFIED: Milestone 4: `tools/get_blender.py` fetches from the mirror into an empty cache, and the unpacked Blender says 4.5.18 (Running the script with an empty cache, then the unpacked Blender's version command)
- MET: Milestone 5: the patch is on origin/master (Commit 3a117202 is what landed for this ticket and carries the patch to both files)
- UNVERIFIED: The Pages build and daily pin check get Blender on GitHub's us-east-1 runners (A Pages run and a daily check on a us-east-1 runner after 3a117202)

Walk test of the brief MOI handed out for it, against the repository after the work landed, warnings only (MOI-2502):

- checks: the brief asks for pnpm checks, but the repository has no package.json, so they check nothing: name its own test command
- paths: the brief names tools/tickets/tickets.mjs, which is not in the repository
- paths: the brief names .claude/CLAUDE.md, which is not in the repository
