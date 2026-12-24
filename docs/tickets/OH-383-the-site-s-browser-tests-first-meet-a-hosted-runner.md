---
id: OH-383
title: 'The site''s browser tests first meet a hosted runner while releasing: run
  the Pages build and tests every week'
status: in-review
priority: P2
owner: owner
created: '2026-12-24'
---

Filed from MOI-2551. The site's browser tests run in CI only in `.github/workflows/pages.yml`, which starts on a v* tag or by hand. `rules.yml` runs on every push but installs no Playwright and builds no site, so they skip there. So a site test that passes on the desktop it was written on first meets a hosted runner while a release is being made. Its first two finished runs, 51273453969 and 51378007260, both by hand on 2026-12-23, each found something that was already there: OH-378's refused download, then the two races in `tests/webui/test_compiler_page.py` (OH-380 and OH-382).

The change: give `pages.yml` a weekly `schedule:` beside its tag and hand triggers. The artifact upload and the release and deploy jobs already need `github.ref_type == 'tag'`, so a scheduled run builds and tests and publishes nothing. In the same change:

- `tests/webui/test_pages_workflow.py` asserts the schedule is there. Its existing tests already hold the upload, release and deploy to a tag.
- The header comment "When it runs" says so, and the comment on `timeout-minutes` gets the measured time: run 51378007260 took 61 minutes.
- Pick an hour nobody releases in: the `pages` concurrency group lets a newer waiting run replace an older one.

A weekly run samples a race and does not prove there is none. It usually moves the finding from release day to an ordinary week; a test added in the last week before a tag can still meet a hosted runner first in the release. OH-379 is not this: it asks daily whether the pinned downloads answer, and compiles and tests nothing. OH-381 reported a test file missing from the same step; 7457c57 added it, and it gains from this too.

OH-380 and OH-382, the two known races, have landed (0767147, 6ec8adb). It waits on OH-376, which claims `.github/workflows/pages.yml` and `tests/webui/test_pages_workflow.py`, so both are named here and not in `touches`. The push needs a credential with GitHub's workflow scope, which MOI's Linux workers do not have.

Done when: the test fails without the schedule and passes with it, and a scheduled run on master has built the site, run its tests and published nothing.

## Milestones

- [x] 1. A new test in tests/webui/test_pages_workflow.py fails on master's pages.yml, which has no schedule, and on a daily or monthly cron, and passes on the edited file.
- [x] 2. pages.yml has a weekly `schedule:` beside its tag and hand triggers, actionlint accepts it, and no job's or step's `if` has changed.
- [x] 3. The header's "When it runs" names the weekly run and why its hour was picked, and the comment on `timeout-minutes` gives the time finished runs took.
- [x] 4. `python tools/checkall.py` passes in the worktree with the change.
- [x] 5. The change is on origin/master (a push with `workflow` scope).
- [ ] 6. A scheduled run on master has built the site and run its tests, with the release and deploy jobs skipped and no artifact.

**Note 2026-12-24:** Taken. OH-376 is done, but .github/workflows/pages.yml is now claimed by OH-245, in progress, so this ticket claims only tests/webui/test_pages_workflow.py until OH-245 gives it back. tools/tickets.py has no milestone command, so the milestones are the list above.

**Note 2026-12-24:** M1-M3 checked on a scratch clone of master 44b2bc16, because OH-245 still claims pages.yml. The new test fails on master's workflow and on the crons '17 10 * * *', '17 10 1 * *', '17 * * * 6' and '17 10 * * 1-5', and passes on the edited file. actionlint has no finding but shellcheck's SC2016 (info) on an unchanged script, which master has too. The cron is '17 8 * * 6': over all of master's history Saturday has the fewest commits, and one in total from 08:00 to 11:00 UTC. The build job took 53, 54 and 61 minutes in the three runs that finished it, all from before OH-245 added the 3D models. An Opus review approved it; its two corrections to the comments are in, and the hour was moved after it.

**Note 2026-12-24:** M4 is not met yet: in checkall the test suites and every other check pass (three skip for want of PICSimLab's source), but check_ticket_claims refuses .github/workflows/pages.yml, which OH-245 claims. It clears when OH-245 is done or gives the file back.

**Note 2026-12-24:** Landing came back: not attempted, for two reasons. OH-245 holds pages.yml, and this machine's GitHub token has the scopes gist, read:org and repo but not workflow, without which GitHub refuses a push that edits .github/workflows/ (OH-346, OH-375). So the change is the owner's to push. It is commit 8e2789cc on the local branch oh-383-owner in the Linux worker's OpenHardware clone, and the patch below. To land it once OH-245 is done: git apply the patch, commit it with (OH-383), run check_ticket_claims, and git push origin HEAD:master with a credential that has the workflow scope. The test must land with the workflow, since it fails without it. Then tick M4 and M5. M6 needs the first Saturday run after that: gh run list -w Pages --event schedule.

## Patch for the owner

Made with `git diff 8e2789cc~1 8e2789cc -- .github tests`. Apply it from the repository root with `git apply`.

```diff
diff --git a/.github/workflows/pages.yml b/.github/workflows/pages.yml
index 1ba47135..f7ee3d84 100644
--- a/.github/workflows/pages.yml
+++ b/.github/workflows/pages.yml
@@ -19,9 +19,17 @@
 #
 # ## When it runs
 #
-# On a v* tag, and by hand. Not on every push: what is on the page is a
-# release, and the tag must name the version pyproject.toml states. Run by
-# hand from a branch it builds and tests, and publishes nothing.
+# On a v* tag, every Saturday, and by hand. Not on every push: what is on the
+# page is a release, and the tag must name the version pyproject.toml states.
+# Run weekly, or by hand from a branch, it builds and tests, and publishes
+# nothing.
+#
+# The weekly run is there because the site's browser tests run in no other
+# workflow: without it a test first meets a hosted runner while a release is
+# being made (OH-383). Saturday has the fewest commits of any day, and next
+# to none from 08:00 to 11:00 UTC. The hour matters because a run that starts
+# to wait replaces one already waiting in the `pages` group below, which
+# could be a release.
 #
 # ## Before the first run
 #
@@ -34,6 +42,8 @@ name: Pages
 on:
   push:
     tags: ["v*"]
+  schedule:
+    - cron: "17 8 * * 6"
   workflow_dispatch:
 
 permissions:
@@ -53,9 +63,10 @@ jobs:
     # from new Docker volumes, 616 s for the AVR toolchain with its bundle,
     # 11 min for the Arm one and 12.5 min for the RISC-V one, 30 min for the
     # whole site build (docs/research/web-compile/README.md), and it fetches
-    # about 1 GB of pinned sources and releases. A hosted runner has four
-    # cores, so twice that is the guess; no run of this workflow has measured
-    # it yet, and nothing is cached between runs.
+    # about 1 GB of pinned sources and releases. On a hosted runner, which has
+    # four cores, the whole job took 53, 54 and 61 minutes (runs 51397618709,
+    # 51412199538 and 51378007260) before it built the 3D models too. Nothing
+    # is cached between runs.
     timeout-minutes: 150
     steps:
       # Nothing later pushes, so the token is not left in .git/config
diff --git a/tests/webui/test_pages_workflow.py b/tests/webui/test_pages_workflow.py
index 1095fdcd..be324de6 100644
--- a/tests/webui/test_pages_workflow.py
+++ b/tests/webui/test_pages_workflow.py
@@ -47,6 +47,17 @@ def test_the_site_leaves_the_build_only_with_its_source_and_only_from_a_tag():
     assert upload["with"]["path"].split() == ["build/site", "build/release"]
 
 
+def test_the_site_is_built_and_tested_every_week():
+    """The site's browser tests run in no other workflow, so without this a test
+    first meets a hosted runner while a release is being made. A scheduled run
+    is on a branch, so the two tests above hold it to publishing nothing."""
+    # YAML 1.1 reads the key `on` as true.
+    [weekly] = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))[True]["schedule"]
+    minute, hour, day, month, weekday = weekly["cron"].split()
+    assert minute.isdigit() and hour.isdigit(), "once in its day"
+    assert (day, month) == ("*", "*") and weekday.isalnum(), "one day of every week"
+
+
 def test_the_file_only_platformio_can_fetch_is_there_before_the_site_is_built():
     names = [step.get("name") for step in _jobs()["build"]["steps"]]
     fetch = "The pinned file PlatformIO's registry gives only its own client"
```

**Note 2026-12-24:** Applied on the local branch workflow-tickets, from origin/master a6575c1, OH-245 being done; the patch went on unchanged. This commit edits .github/workflows/pages.yml, which no open ticket claimed. The claim on tests/webui/test_pages_workflow.py ends in it: both files go to OH-386, next on the branch. M5 waits for the push and M6 for the first Saturday run after it.

**Note 2026-12-24:** M5 is met: the change is on origin/master as 15211fc. M6 needs the first Saturday run, at 08:17 UTC: find it with gh run list -w Pages --event schedule, then check that its release and deploy jobs were skipped and that it has no artifact. Until OH-408 lands, a run on a runner that Blender's server refuses stops there and proves nothing about M6.

**Note 2026-12-24:** M4 is met: python tools/checkall.py passes all 12 checks on Linux at origin/master a4e0466f, which has the change, with Python 3.14, Node 22 and both PICSimLab source clones, so none of the source checkers skipped. The tests that need a built site, Playwright or a toolchain that machine lacks skipped, as they do in the rules run. Under Ubuntu's own Node 18 the same run fails about 174 browser-script tests, because Node 18 reads the .js modules as CommonJS.
