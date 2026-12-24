---
id: OH-375
title: rules skips patch 0002's compile test, because rules.yml never sets $PICSIM_INCLUDE,
  so an upstream PICSimLab change breaks the x86 build unseen
status: done
priority: P2
owner: owner
created: '2026-12-20'
touches:
- .github/workflows/rules.yml
- tests/rules/test_patch_0002.py
---

Filed from MOI-2405 (OH-374 is the instance). lcgamboa/picsimlab 9343909 (2026-12-13) changed board.h's pin methods to unsigned int, which broke patch 0002's bsim_i8086. tests/rules/test_patch_0002.py::test_patched_sources_compile_and_board_is_concrete exists to catch exactly that: it applies 0001 and 0002 to upstream HEAD and compiles bsim_i8086 and board_x86 against upstream's headers. But it skips unless $PICSIM_INCLUDE names picsim's headers, and rules.yml sets PICSIMLAB_ROOT but never $PICSIM_INCLUDE. So no rules run since 9343909 landed compiled the patch (run 50584662539 on 1c362d8: 3160 passed, 715 skipped), and only 'patches still apply' ran, which a signature change does not trip. The break surfaced only when x86-board-probe ran, which happens only on a push under patches/, core/i8086/ or its own tools; it fired on 1c362d8, a ticket edit whose push carried OH-346's patches/upstream/ file, so the failure showed against that commit though 1c362d8 changed only tickets. rules/upstream-sync.md section 4 keeps upstream unpinned on purpose, so the patches must rot loudly; today they rot silently.

The change, in .github/workflows/rules.yml: after 'Clone the PICSimLab reference', shallow-clone lcgamboa/picsim at HEAD (no pin, same rule) and export PICSIM_INCLUDE as its include/ directory. Do not add x86-board-probe's 'ln -s ../include/ include/picsim' there: that link points at its own directory, and the test's shutil.copytree loops on it (seen from MOI-2405). Also add a daily schedule: trigger to rules, so an upstream change fails the day it lands rather than on whichever push comes next. And in tests/rules/test_patch_0002.py, a test that reads rules.yml and fails unless the check job sets PICSIM_INCLUDE, so the compile tests cannot quietly go back to skipping in CI (the test_checkers_are_wired_into_ci.py pattern).

Land it after OH-374, which fixes the patch; before that, the compile test fails every rules run. The commit edits .github/workflows/, so its push needs a credential with GitHub's workflow scope. MOI's Linux workers' gh token has none (OH-346's landing was refused for it), so a worker without it hands the push to the owner.

Proof it is done: a rules run on the landing commit shows test_patched_sources_compile_and_board_is_concrete passed, not skipped (pytest -rs prints no PICSIM_INCLUDE skip), and the new test fails on a rules.yml without PICSIM_INCLUDE.

## Milestones

- [x] 1. Locally, with lcgamboa/picsim HEAD shallow-cloned and `$PICSIM_INCLUDE` set to its `include/`, `pytest -rs tests/rules/test_patch_0002.py` passes against PICSimLab HEAD with no PICSIM_INCLUDE skip.
- [x] 2. A new test in tests/rules/test_patch_0002.py fails on the current rules.yml (no PICSIM_INCLUDE in the check job) and passes on the edited one.
- [x] 3. rules.yml shallow-clones lcgamboa/picsim at HEAD after the PICSimLab clone, sets PICSIM_INCLUDE to its include/ in the workflow env with no self-symlink, and has a daily `schedule:` trigger; the step's script run locally leaves a PICSIM_INCLUDE holding picsim.h.
- [x] 4. `python tools/checkall.py` passes in the worktree with the change.
- [x] 5. The change is on origin/master (a push with `workflow` scope) and a rules run on it shows test_patched_sources_compile_and_board_is_concrete passed, not skipped.

**Note 2026-12-20:** M1-M4 checked in the worktree against PICSimLab 9343909 and picsim 3ee7918. With PICSIM_INCLUDE set, the compile test passes on the OH-374 patch, and on the pre-OH-374 patch it fails with the 9343909 errors. The two new tests fail on master's rules.yml, on a monthly cron, and on a clone into another directory. The workflow's own clone step, run locally, leaves picsim.h at PICSIM_INCLUDE with no symlinks. checkall: all 12 checks pass. M3 originally said the variable would be exported through $GITHUB_ENV. It is now in the workflow env next to PICSIMLAB_ROOT, which is simpler and readable by the test. The pytest step gains -rs, so the rules log names any skip, which M5's proof reads.

**Note 2026-12-20:** Landing came back: GitHub refused the push, 'refusing to allow an OAuth App to create or update workflow .github/workflows/rules.yml without workflow scope'. The workers' token has scopes gist, read:org and repo. A push to any ref that carries the rules.yml edit is refused the same way. So the change is the owner's to push, as this ticket's body foresaw. Nothing in it is on master yet: M2-M4 were checked in the worker's tree and not on origin. The commit is c45d871 on the local branch oh-375-owner, in the shared object store of the OpenHardware clone. It can also be applied from the patch below with git apply. Landing it: apply or cherry-pick it, then git push origin HEAD:master with a workflow-scoped credential, then tick M5 after a rules run on that commit. Its pytest -rs line must print no 'PICSIM_INCLUDE is unset' skip. Then set this ticket done.

## Patch for the owner

Generated with `git diff origin/master c45d871 -- .github tests`. Apply it from the repository root with `git apply`.

```diff
diff --git a/.github/workflows/rules.yml b/.github/workflows/rules.yml
index b181c8e..35213a2 100644
--- a/.github/workflows/rules.yml
+++ b/.github/workflows/rules.yml
@@ -4,6 +4,11 @@ on:
   push:
     branches: ["**"]
   pull_request:
+  # Daily, because upstream is unpinned (rules/upstream-sync.md section 4) and
+  # a PICSimLab commit that breaks the patches pushes nothing here. 9343909
+  # broke 0002 and showed only on the next push under patches/ (OH-375).
+  schedule:
+    - cron: "17 5 * * *"
 
 env:
   # Every checker that reads upstream C++ resolves through webui/picsimlab.py,
@@ -11,6 +16,10 @@ env:
   # fails -- deliberately: a rules run that silently checked nothing is the
   # vacuous green this repository exists to prevent.
   PICSIMLAB_ROOT: ${{ github.workspace }}/../picsimlab-reference
+  # picsim's headers, which PICSimLab's tree does not carry. Without them
+  # tests/rules/test_patch_0002.py's compile tests skip, and a skip is green:
+  # that is how no rules run compiled 0002 against 9343909 (OH-375).
+  PICSIM_INCLUDE: ${{ github.workspace }}/../picsim/include
 
 jobs:
   check:
@@ -36,6 +45,16 @@ jobs:
           git clone --depth 1 https://github.com/lcgamboa/picsimlab \
             "${{ github.workspace }}/../picsimlab-reference"
 
+      # Shallow and at HEAD, as the clone above is: upstream is unpinned. No
+      # `ln -s ../include include/picsim` as x86-board-probe.yml makes: the
+      # test copies this directory, and a link to itself makes the copy recurse.
+      - name: Clone picsim for its headers
+        run: |
+          git clone --depth 1 https://github.com/lcgamboa/picsim \
+            "${{ github.workspace }}/../picsim"
+          echo "picsim at $(git -C "${{ github.workspace }}/../picsim" rev-parse HEAD)"
+          test -f "$PICSIM_INCLUDE/picsim.h"
+
       - name: Verify the reference resolves
         run: |
           python -c "
@@ -214,5 +233,8 @@ jobs:
       # -- avr8js, rp2040js, rvcpp and the PlatformIO toolchains are none of
       # them installed here. A skip that names what it wanted is the honest
       # answer; a suite silently not collected is not.
+      #
+      # `-rs` names every skip with its reason, so a log can show the compile
+      # tests in test_patch_0002.py ran rather than skipped (OH-375).
       - name: The whole test suite
-        run: pytest -q
+        run: pytest -q -rs
diff --git a/tests/rules/test_patch_0002.py b/tests/rules/test_patch_0002.py
index 547d0c0..7f361df 100644
--- a/tests/rules/test_patch_0002.py
+++ b/tests/rules/test_patch_0002.py
@@ -19,6 +19,7 @@ g++, the compile test skips and says which is missing.
 import io
 import os
 import pathlib
+import re
 import shutil
 import socket
 import subprocess
@@ -147,6 +148,56 @@ def test_probe_fails_when_an_override_is_missing(upstream, tmp_path):
     assert "abstract" in result.stderr or "pure virtual" in result.stderr
 
 
+# -- the rules job must give the compile tests what they need (OH-375) -------
+
+RULES_WORKFLOW = REPO / ".github" / "workflows" / "rules.yml"
+
+
+def _rules_workflow():
+    import yaml
+
+    workflow = yaml.safe_load(RULES_WORKFLOW.read_text(encoding="utf-8"))
+    # YAML 1.1 reads a bare `on:` key as the boolean true.
+    return workflow, workflow.get("on", workflow.get(True)) or {}
+
+
+def test_rules_job_sets_picsim_include_for_the_compile_tests():
+    # Without $PICSIM_INCLUDE the two compile tests above skip, and a skip is
+    # green: no rules run compiled 0002 against PICSimLab 9343909, whose
+    # unsigned-int pin methods broke it (OH-374), and only x86-board-probe saw.
+    workflow, _ = _rules_workflow()
+    job = workflow["jobs"]["check"]
+    steps = job["steps"]
+    runs = [str(step.get("run", "")) for step in steps]
+    at = next((i for i, run in enumerate(runs) if run.split()[:1] == ["pytest"]),
+              None)
+    assert at is not None, f"no step in {RULES_WORKFLOW.name}'s check job runs pytest"
+    env = {**workflow.get("env", {}), **job.get("env", {}),
+           **steps[at].get("env", {})}
+    include = env.get("PICSIM_INCLUDE")
+    assert include, (
+        f"{RULES_WORKFLOW.name} sets no PICSIM_INCLUDE for its pytest step, so "
+        "test_patched_sources_compile_and_board_is_concrete skips in CI")
+    # It has to name a clone of picsim's own tree, made before pytest runs:
+    # `.../picsim/include` is the include/ of a clone into `.../picsim`.
+    assert include.endswith("/include"), f"PICSIM_INCLUDE={include}"
+    clone = include.removesuffix("/include")
+    # The URL then the target, allowing a backslash line continuation between.
+    clones = re.compile(r"github\.com/lcgamboa/picsim(\.git)?[\s\\]+"
+                        + re.escape(f'"{clone}"'))
+    assert any(clones.search(run) for run in runs[:at]), (
+        f"no step before pytest clones lcgamboa/picsim into {clone}")
+
+
+def test_rules_runs_daily_so_upstream_breaks_the_day_they_land():
+    # Upstream is unpinned on purpose (rules/upstream-sync.md section 4), so a
+    # PICSimLab change can break the patches with no push here to notice it.
+    _, triggers = _rules_workflow()
+    crons = [entry.get("cron", "") for entry in triggers.get("schedule") or []]
+    assert any(cron.split()[2:] == ["*", "*", "*"] for cron in crons), (
+        f"{RULES_WORKFLOW.name} has no daily schedule: trigger ({crons})")
+
+
 # -- the CI probe's parsers, against replies in rcontrol.cc's own formats ----
 
 def test_probe_parses_rcontrol_replies():
```

**Note 2026-12-24:** Applied on the local branch workflow-tickets, from origin/master a6575c1; the patch went on unchanged. With $PICSIMLAB_ROOT and $PICSIM_INCLUDE set to fresh clones of upstream HEAD, PICSimLab 7a863de and picsim 3ee7918, tests/rules/test_patch_0002.py gives 12 passed and no skip. With the old rules.yml its two workflow tests fail. M5 waits for the push and a rules run on it.

**Note 2026-12-24:** On master as 88e3846. Rules run 51525561314 on that commit passed, 3226 passed and 718 skipped, and its -rs list names no test in tests/rules/test_patch_0002.py and no PICSIM_INCLUDE skip, so the compile test ran and passed. Milestone 5 ticked, done.
