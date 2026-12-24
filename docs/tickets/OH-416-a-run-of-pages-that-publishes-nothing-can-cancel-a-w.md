---
id: OH-416
title: A run of Pages that publishes nothing can cancel a waiting release, and build_site.fetch_pinned
  asks only once
status: done
priority: P2
owner: owner
created: '2026-12-24'
touches:
- .github/workflows/pages.yml
- .github/workflows/rules.yml
- .github/workflows/pinned-downloads.yml
- tests/webui/test_pages_workflow.py
- tests/rules/test_checkers_are_wired_into_ci.py
---

Follow-ups of the review of OH-375, OH-379, OH-383, OH-386 and OH-388, which landed together on 2026-12-24. Four small changes:

1. In `.github/workflows/pages.yml`, a run that publishes nothing shares the `pages` concurrency group with a release. GitHub keeps one waiting run per group and cancels an older waiting one, so a run by hand or the weekly one can cancel a waiting release. A tag's run keeps `pages`; every other run gets a group of its own.
2. The Blender download lost its retry when it moved from curl to `build_site.fetch_pinned`, which asks once. `fetch_pinned` gets a small bounded retry for a dropped connection, a timeout and a 5xx, never for wrong bytes, nor for a 404 or any other refusal. The last failure names the URL. This does not help with the 403 that Blender's server gives a hosted runner, which is OH-408's.
3. `.github/workflows/rules.yml` states no `permissions` and leaves its token in `.git/config`. It gets `contents: read` and `persist-credentials: false`, as the other two workflows have.
4. `tools/check_pinned_downloads.py` and `.github/workflows/pinned-downloads.yml` say the daily check downloads about 1 GB. With Blender it is 43 pins and 1.4 GB.

The push needs a credential with GitHub's `workflow` scope.

## Milestones

- [x] 1. Only a tag's run is in the `pages` group, and a test fails on the one group master has.
- [x] 2. Against a local server that fails once, `build_site.fetch_pinned` gets the file after a 503, a cut-off reply and a timeout, and the test fails without the retry. Wrong bytes and a 404 are asked for once, and a failure that lasts names the URL.
- [x] 3. No step of `rules.yml` needs the token, its permissions are `contents: read`, and its checkout keeps no credentials.
- [x] 4. Both comments say 1.4 GB.
- [x] 5. The change is on origin/master and the rules run on it passes.

## The patch

The three workflow files and their two tests: changes 1 and 3, and the workflow half of 4. It is the last commit of the local branch `oh-416-owner` in the OpenHardware checkout on MOI's Linux machine. To land it, save the block below to a file, `git apply` it from the repository root, run `python -m pytest -q tests/webui/test_pages_workflow.py tests/rules/test_checkers_are_wired_into_ci.py tests/rules/test_pinned_downloads.py`, and push with a credential that has GitHub's `workflow` scope. It is made on master with this ticket's retry in it, and needs no other patch.

```diff
diff --git a/.github/workflows/pages.yml b/.github/workflows/pages.yml
index 767554f2..d880f5ac 100644
--- a/.github/workflows/pages.yml
+++ b/.github/workflows/pages.yml
@@ -27,9 +27,7 @@
 # The weekly run is there because the site's browser tests run in no other
 # workflow: without it a test first meets a hosted runner while a release is
 # being made (OH-383). Saturday has the fewest commits of any day, and next
-# to none from 08:00 to 11:00 UTC. The hour matters because a run that starts
-# to wait replaces one already waiting in the `pages` group below, which
-# could be a release.
+# to none from 08:00 to 11:00 UTC.
 #
 # ## Before the first run
 #
@@ -49,10 +47,11 @@ on:
 permissions:
   contents: read
 
-# One build at a time, as tools/build_site.py's own lock says for a machine;
-# and never cancel a deploy half way.
+# One release at a time, and never cancel a deploy half way. A run that
+# publishes nothing has a group of its own: GitHub keeps one waiting run per
+# group and cancels an older one, which could be a release (OH-416).
 concurrency:
-  group: pages
+  group: ${{ github.ref_type == 'tag' && 'pages' || github.run_id }}
   cancel-in-progress: false
 
 jobs:
diff --git a/.github/workflows/pinned-downloads.yml b/.github/workflows/pinned-downloads.yml
index 1b458d49..eedb5052 100644
--- a/.github/workflows/pinned-downloads.yml
+++ b/.github/workflows/pinned-downloads.yml
@@ -3,10 +3,10 @@
 # SPDX-License-Identifier: MIT
 # Copyright (c) 2026 the OpenHardware authors. See LICENSE.
 #
-# The site build fetches about 1 GB from other people's servers, and asks for
-# a file only when its cache lacks it. The one build that starts with an empty
-# cache is Pages, which is a release, so without this a withdrawn download is
-# found while releasing.
+# With Blender, the site build fetches 1.4 GB from other people's servers, and
+# asks for a file only when its cache lacks it. The one build that starts with
+# an empty cache is Pages, which is a release, so without this a withdrawn
+# download is found while releasing.
 
 name: Pinned downloads
 
diff --git a/.github/workflows/rules.yml b/.github/workflows/rules.yml
index 35213a2e..c8e9bfed 100644
--- a/.github/workflows/rules.yml
+++ b/.github/workflows/rules.yml
@@ -10,6 +10,9 @@ on:
   schedule:
     - cron: "17 5 * * *"
 
+permissions:
+  contents: read
+
 env:
   # Every checker that reads upstream C++ resolves through webui/picsimlab.py,
   # which honours this. Without it those checkers exit 3 (SKIPPED) and the job
@@ -36,7 +39,12 @@ jobs:
       # Both the tag and the bug are gone: upstream is no longer in this tree,
       # and an upstream change is now a file in patches/, which no merge can
       # fabricate. See rules/upstream-sync.md section 1.
+      #
+      # Every later clone is of a public repository, so the token is not left
+      # in .git/config for the steps after this one to find.
       - uses: actions/checkout@v4
+        with:
+          persist-credentials: false
 
       # Shallow: the checkers read files, never history. This is ~90 MB and the
       # single slowest step in the job, so it is worth not deepening it.
diff --git a/tests/rules/test_checkers_are_wired_into_ci.py b/tests/rules/test_checkers_are_wired_into_ci.py
index 484572ca..0a77678f 100644
--- a/tests/rules/test_checkers_are_wired_into_ci.py
+++ b/tests/rules/test_checkers_are_wired_into_ci.py
@@ -22,6 +22,8 @@ from __future__ import annotations
 
 import pathlib
 
+import yaml
+
 from tools.rules_meta import load_rules
 
 REPO = pathlib.Path(__file__).resolve().parents[2]
@@ -91,3 +93,16 @@ def test_ci_runs_every_suite_in_testpaths():
         f"CI names its suites and misses {missing}. Either add them or run "
         f"bare `pytest`, which reads testpaths and cannot miss one."
     )
+
+
+def test_no_step_can_find_a_token_that_writes():
+    """The steps run other people's code, and none of them needs the token."""
+    text = WORKFLOW.read_text(encoding="utf-8")
+    workflow = yaml.safe_load(text)
+    assert workflow["permissions"] == {"contents": "read"}
+    [job] = workflow["jobs"].values()
+    assert "permissions" not in job
+    [checkout] = [step for step in job["steps"]
+                  if step.get("uses", "").startswith("actions/checkout@")]
+    assert checkout["with"]["persist-credentials"] is False
+    assert "github.token" not in text and "secrets." not in text
diff --git a/tests/webui/test_pages_workflow.py b/tests/webui/test_pages_workflow.py
index e9dde062..088041e7 100644
--- a/tests/webui/test_pages_workflow.py
+++ b/tests/webui/test_pages_workflow.py
@@ -24,6 +24,7 @@ import subprocess
 import sys
 import threading
 import tomllib
+import types
 
 import pytest
 import yaml
@@ -168,6 +169,22 @@ def test_the_site_is_built_and_tested_every_week():
     assert (day, month) == ("*", "*") and weekday.isalnum(), "one day of every week"
 
 
+def test_only_a_tags_run_waits_with_the_releases():
+    """GitHub keeps one waiting run per group and cancels an older waiting one."""
+    concurrency = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["concurrency"]
+    assert concurrency["cancel-in-progress"] is False
+    # Python's `and` and `or` give what `&&` and `||` give in an expression.
+    expression = concurrency["group"].removeprefix("${{").removesuffix("}}").strip()
+    python = expression.replace("&&", "and").replace("||", "or")
+
+    def group(ref_type: str, run_id: int) -> object:
+        github = types.SimpleNamespace(ref_type=ref_type, run_id=run_id)
+        return eval(python, {"github": github, "pages": "pages"})
+
+    assert group("tag", 1) == group("tag", 2) == "pages"
+    assert len({"pages", group("branch", 1), group("branch", 2)}) == 3
+
+
 def test_the_file_only_platformio_can_fetch_is_there_before_the_site_is_built():
     names = [step.get("name") for step in _jobs()["build"]["steps"]]
     fetch = "The pinned file PlatformIO's registry gives only its own client"
```

**Note 2026-12-24:** Taken. This machine's GitHub token still has no workflow scope (gist, read:org, repo), so the work is in two parts: the retry and the comment in tools/check_pinned_downloads.py land from here; the three workflow files and their tests become a patch for the owner to push.

**Note 2026-12-24:** Milestone 2 is done, and `tools/check_pinned_downloads.py` says 1.4 GB. `fetch_pinned` waits 2 s and then 10 s, so a download is asked for three times at most; each try may be silent for 120 s, as before. Its error is now always a `SiteError` that names the URL. Without the retry the new tests fail. Milestones 1, 3 and 4 hold with the patch applied: its two new tests pass, both fail on master's workflow files, `actionlint` 1.7.7 finds nothing in the three files, and the test suites under tests/rules and tests/webui pass. They stay unticked until the patch is on master. Every clone in rules.yml is of another, public repository, and no step is given the token. An Opus critic approved both halves.

**Note 2026-12-24:** `tools/get_blender.py` now names the URL twice when its download fails for good. That is left to a ticket of its own, because the fix would stop OH-408's patch from applying.

**Note 2026-12-24:** Landing came back: the workflow half was not pushed, because this machine's GitHub token has the scopes gist, read:org and repo but not workflow, without which GitHub refuses a push that edits .github/workflows/ (OH-375). So the patch above is the owner's to push. The retry, its tests and the 1.4 GB in tools/check_pinned_downloads.py are on master, and this ticket gives up its claims with this note. After the push: tick milestones 1, 3 and 4, and 5 once the rules run on it has passed.

**Note 2026-12-24:** The patch is applied and pushed from the owner's PC, whose credential has the workflow scope. Milestones 1, 3 and 4 are done; 5 waits for the rules run on it.

**Note 2026-12-24:** The workflow half is on master as d087ff6, and the rules run on it passed.
