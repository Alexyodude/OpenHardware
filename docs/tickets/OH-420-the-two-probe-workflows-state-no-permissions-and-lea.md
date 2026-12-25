---
id: OH-420
title: The two probe workflows state no permissions and leave their token where every
  later step can read it
status: blocked
priority: P2
created: '2026-12-24'
---

Found while doing OH-416, which does the same for rules.yml. .github/workflows/nogui-probe.yml and .github/workflows/x86-board-probe.yml state no `permissions`, so their token gets the repository's default, and their checkout step leaves that token in openhardware/.git/config, where every later step can read it. Both then clone PICSimLab and run its build scripts. Neither clone needs the token: the repositories are public.

The change: `permissions: contents: read` at the top of both files, and `persist-credentials: false` on their checkout. The test OH-416 adds for rules.yml, test_no_step_can_find_a_token_that_writes in tests/rules/test_checkers_are_wired_into_ci.py, can then cover all the workflows that only read.

OH-347 holds nogui-probe.yml and OH-372 holds x86-board-probe.yml, so this ticket claims neither until they are done. The push needs a credential with GitHub's `workflow` scope, which the workers' does not have.

Done when: that test covers both files and fails without the change, and a run of each by hand gets as far as it did before.

**Note 2026-12-24:** Not taken in the OH-417 batch: OH-347 (in progress) still claims .github/workflows/nogui-probe.yml and OH-372 (open, owner) claims x86-board-probe.yml, and the workers' push credential lacks the workflow scope, so a worker cannot land it. It needs those two done and a push by someone with that scope.

## Milestones

- [x] 1. `test_no_step_can_find_a_token_that_writes` covers nogui-probe.yml and x86-board-probe.yml as well as every other workflow that only reads, and fails for each of the two on master's version of the file.
- [x] 2. Both files state `permissions: contents: read` at the top and `persist-credentials: false` on their checkout; the test passes and `actionlint` finds nothing new.
- [x] 3. No step in either file uses the token: every clone in them, and in the PICSimLab scripts they run, is of a public repository.
- [x] 4. The patch in this ticket applies to origin/master and an Opus critic has approved it.
- [ ] 5. The patch is on master, and a run of each workflow by hand gets as far as it did before.

## The patch

It is on no branch of origin; this is the whole of it. It applies to master as it stood on 2026-12-24, and also after OH-347's (979fbc1 on this machine's local branch `oh-347`). It waits on two things:

- **The files.** OH-347 claims nogui-probe.yml and OH-372 claims x86-board-probe.yml, so `tools/check_ticket_claims.py` refuses it under OH-420 until both are closed or lend their file. OH-372 itself waits on upstream, which can take long.
- **The push.** It needs a credential with GitHub's `workflow` scope. The owner's PC pushed OH-416's patch, so it has one.

To finish:

1. Save the patch to a file, `git apply` it from the repository root, and run `python -m pytest -q tests/rules/test_checkers_are_wired_into_ci.py`.
2. Push. That starts x86-board-probe by itself, because the workflow lists its own file among its paths. Master's last run of it, 50586277906, passed.
3. `gh workflow run nogui-probe.yml -R Alexyodude/OpenHardware --ref master`, and compare its summary table with the one of run 51547653490, which is master's version before this patch. Compare the table and not the run's colour: most of its steps may fail without failing the run.

```diff
diff --git a/.github/workflows/nogui-probe.yml b/.github/workflows/nogui-probe.yml
index fbdf2176..845c5e3e 100644
--- a/.github/workflows/nogui-probe.yml
+++ b/.github/workflows/nogui-probe.yml
@@ -29,6 +29,9 @@ name: NOGUI probe (spec 8.3 / 8.4)
 on:
   workflow_dispatch:
 
+permissions:
+  contents: read
+
 env:
   PICSIMLAB: ${{ github.workspace }}/picsimlab-reference
 
@@ -38,9 +41,12 @@ jobs:
     timeout-minutes: 180
 
     steps:
+      # Every later clone is of a public repository, so the token is not left in
+      # openhardware/.git/config for upstream's build scripts to find (OH-420).
       - uses: actions/checkout@v4
         with:
           path: openhardware
+          persist-credentials: false
 
       # Full history: build_package_NOGUI.sh runs `git archive master`, so the
       # ref has to exist and be real. This is the one place a shallow clone of
diff --git a/.github/workflows/x86-board-probe.yml b/.github/workflows/x86-board-probe.yml
index 58ba7c7d..169a412e 100644
--- a/.github/workflows/x86-board-probe.yml
+++ b/.github/workflows/x86-board-probe.yml
@@ -30,6 +30,9 @@ on:
       - ".github/workflows/x86-board-probe.yml"
   workflow_dispatch:
 
+permissions:
+  contents: read
+
 env:
   OH: ${{ github.workspace }}/openhardware
   PSL: ${{ github.workspace }}/picsimlab
@@ -47,9 +50,12 @@ jobs:
 
     steps:
       # -- step 1 ------------------------------------------------------------
+      # Every later clone is of a public repository, so the token is not left in
+      # openhardware/.git/config for upstream's build scripts to find (OH-420).
       - uses: actions/checkout@v4
         with:
           path: openhardware
+          persist-credentials: false
 
       - uses: actions/setup-python@v5
         with:
diff --git a/tests/rules/test_checkers_are_wired_into_ci.py b/tests/rules/test_checkers_are_wired_into_ci.py
index 0a77678f..c1467a39 100644
--- a/tests/rules/test_checkers_are_wired_into_ci.py
+++ b/tests/rules/test_checkers_are_wired_into_ci.py
@@ -96,13 +96,20 @@ def test_ci_runs_every_suite_in_testpaths():
 
 
 def test_no_step_can_find_a_token_that_writes():
-    """The steps run other people's code, and none of them needs the token."""
-    text = WORKFLOW.read_text(encoding="utf-8")
-    workflow = yaml.safe_load(text)
-    assert workflow["permissions"] == {"contents": "read"}
-    [job] = workflow["jobs"].values()
-    assert "permissions" not in job
-    [checkout] = [step for step in job["steps"]
-                  if step.get("uses", "").startswith("actions/checkout@")]
-    assert checkout["with"]["persist-credentials"] is False
-    assert "github.token" not in text and "secrets." not in text
+    """The steps run other people's code, and few of them need the token.
+
+    No checkout leaves it behind. Only pages.yml, which writes a release, may
+    have one that writes, or name one.
+    """
+    for path in sorted(WORKFLOW.parent.glob("*.y*ml")):
+        text = path.read_text(encoding="utf-8")
+        workflow = yaml.safe_load(text)
+        for job in workflow["jobs"].values():
+            for step in job["steps"]:
+                if step.get("uses", "").startswith("actions/checkout@"):
+                    assert step.get("with", {}).get("persist-credentials") is False, path.name
+        if path.name == "pages.yml":
+            continue
+        assert workflow.get("permissions") == {"contents": "read"}, path.name
+        assert not any("permissions" in job for job in workflow["jobs"].values()), path.name
+        assert "github.token" not in text and "secrets." not in text, path.name
```

**Note 2026-12-24:** Built and tested in a clone, not landed. OH-420 claims no file: both workflows are still claimed by OH-347 and OH-372. The test now reads every workflow: no checkout may keep the token, pages.yml's two included, and every workflow but pages.yml states read-only permissions. Taking either half out of either probe workflow fails it, and so does a new .yaml workflow that may write. actionlint 1.7.7 finds nothing. Every repository the two workflows and PICSimLab's three build scripts clone answers without a credential.

**Note 2026-12-24:** An Opus critic approved the patch, and it is on this machine's local branch oh-420-owner (61c86300). nogui-probe.yml had never been run, so there was nothing for milestone 5 to compare with: run 51547653490, started today by hand on master, is that baseline.

**Note 2026-12-25:** Waiting on the owner, per MOI's blocked sweep: Push the patch on local branch oh-420-owner (61c86300) to origin master with a credential that has GitHub's workflow scope, once OH-347 and OH-372 have released nogui-probe.yml and x86-board-probe.yml. It is on the To do list as blocked-openhardware-64049d-OH-420; ticking it done there reopens this ticket.
