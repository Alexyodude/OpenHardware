---
id: OH-669
title: 'a test that skips in CI for want of something CI has counts as a pass: rules
  runs the timing tests without the files they read'
status: blocked
priority: P2
owner: worker/oh-669
created: '2026-12-26'
touches:
- .github/workflows/rules.yml
- tests/rules/test_ci_skips.py
---

From MOI-2730, and the class of failure behind OH-668: rules asked for 43 corpus files, got fewer, and passed. OH-668 makes the fetch fail when a file does not arrive. This ticket is the other half: a test that skips because it lacks something CI is meant to have counts as a pass today.

## Milestones

Two halves. The first needs no workflow edit and lands now; the second edits `.github/workflows/rules.yml`, which this worker's push cannot carry, so it is a patch here for the owner's push.

- [x] With `OH_CI_HAS` set, a test, a fixture or a subtest that skips for held material fails the run and the report names the reason (`tests/rules/test_ci_skips.py`, red without the hook).
- [x] A skip for anything else stays a skip, an xfail stays an xfail, and with `OH_CI_HAS` unset nothing changes (same file).
- [x] An empty 8088 corpus directory fails the conformance test and does not skip (same file, red with a skip put before the check that raises).
- [x] With the 24 files added to the slice, `test_timing.py` and `test_conformance.py` pass with no skip under `OH_CI_HAS`; with `29.json.gz` taken out `test_timing.py` fails and names it.
- [x] The second half is a patch here that applies over master: `OH_CI_HAS` and the 24 files in `rules.yml`, and a test, red when the variable is gone or misses one of the real skip messages.
- [x] The pattern, run over every skip of a current rules log, matches the corpus skips and nothing else.

WHY IT GOT THROUGH. The step that should have stopped it is the rules job's test run. It did say so, as skips among some 750 others, and a skip is green. It is live now, not only on a bad day: `test_every_row_of_intels_table_matches_the_part_exactly`, the strongest timing test, and `test_lahf_is_left_out_because_the_part_disagrees_with_intel` skipped in both CI logs read, and still skip with OH-668 in. The slice has never held all the files they read. OH-375 was the same class, a compile test skipping unseen, and was fixed for its one variable.

THE CHANGE. The workflow says what it has, in `OH_CI_HAS`, a pattern; a test that skips for want of one of those fails. Local runs do not set it, so nothing changes there.

```python
# tests/ci_skips.py
def names_held_material(reason: str, held: str) -> bool:
    """`held` is $OH_CI_HAS. Empty, as in every local run, matches nothing."""
    return bool(held) and re.search(held, reason) is not None


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_makereport(item, call):
    report = yield
    if report.skipped and not hasattr(report, "wasxfail"):
        reason = report.longrepr[2]
        if names_held_material(reason, os.environ.get("OH_CI_HAS", "")):
            report.outcome = "failed"
            report.longrepr = f"CI says it has this, and the test skipped: {reason}"
    return report

# tests/conftest.py, after the sys.path insert
from tests.ci_skips import pytest_runtest_makereport  # noqa: E402,F401
```

- `rules.yml`: `OH_CI_HAS: "8088|PICSim|PICSIM_INCLUDE|third_party/bsp|no node|node is not"` in the job's env, with a comment that a step which starts fetching something new adds its word here. Nothing else forces that. Toolchains CI does not install stay out.
- `rules.yml`: the corpus slice gains the 24 files those two tests read: 0C 25 2F 4B 80.7 81.2 85 86 8A 8C 93 98 9E 9F A9 B2 BD D1.5 DB FA F6.0 F7.0 F7.3 FE.1. That is about 50 MB and 231,000 cases more.
- `tests/i8086/test_conformance.py`: the skip "corpus directory is empty" names the 8088 corpus, or the pattern misses it.
- `tests/rules/test_ci_skips.py`, new: pytest run in a subprocess over a small temp suite. A skip for held material fails; a toolchain skip stays a skip; an xfail stays an xfail; without the variable nothing changes. It also reads rules.yml and fails when `OH_CI_HAS` is gone or no longer matches the real skip messages.
- Do not load the hook with `pytest -p`: `test_ci_runs_every_suite_in_testpaths` would read the argument as a path.

CHECKED, with the code above and OH-668's 43-file slice, on Windows, `OH_CI_HAS=8088`:
- `tests/i8086/test_timing.py`: 2 failed, 19 passed. The two are the ones named above, for 0C and 9F. Without the variable the same two skip.
- With the 24 files added, test_timing.py and test_conformance.py: 44 passed, no skip. So the core passes on all 24.
- With 29.json.gz then taken out, the row test fails and names it. Opcode 29 is one of the ten that green run 51747774837 had lost, so this would have stopped that run.
- The whole pattern against every skip in the logs of runs 51620488075 (744 skips) and 51747774837 (755): it matches the two corpus skips in each and nothing else.

NOT CHECKED: a run on GitHub, and what the 24 files add to the job's time (the whole test run takes about 6 minutes there now). `test_ci_skips.py` is not written. The hook does not see a whole module skipped while pytest collects it.

WHAT IT DOES NOT CATCH: the loss of a file no test skips for, such as B8. OH-668's exit code catches that.

TURNED DOWN, by an Opus critic: a committed list of expected skips (the two tests skip in every run, so they would be on it); counting the corpus files against the list (OH-668's exit code already does that); and a rule on how curl is written in scripts and workflows (it checks spelling, not whether a failure stops the job).

IT WAITS on OH-668, which claims rules.yml and changes the same slice in it. When OH-668 is done, add `.github/workflows/rules.yml` to this ticket's touches before editing. It changes a workflow file, so the push needs a login with the `workflow` scope, as OH-668 says.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-26, the first half:** the hook, its line in `tests/conftest.py` and `tests/rules/test_ci_skips.py` are on master with this note. `OH_CI_HAS` is set nowhere yet, so CI behaves as before until the patch below is in.

- Milestone 3 was written on a false premise, and is reworded. The skip "corpus directory is empty" could not be reached: `sst8088.opcode_files` raises `CorpusError` on an empty directory first, so an empty directory already failed. The dead branch is gone and a test holds the failure.
- Turned red on purpose, in `tests/rules/test_ci_skips.py`: without the import in conftest 2 tests fail; without the `wasxfail` guard 3; without `bool(held)` 1; with a pattern that takes every reason 2; with an empty-directory skip ahead of `opcode_files` 1. The old branch put back where it was turns nothing red, because it was never reached.
- Without `tryfirst` they still pass: a conftest's wrapper is outside pytest's own anyway.
- A subtest that skips for held material fails, and so does the test that holds it.

**Note 2026-12-26, the second half:** written and tested, below. It is not pushed, because this worker's login has no `workflow` scope.

- `third_party/bsp` is `third_party.bsp` in the pattern, so a Windows path matches too.
- The test calls the skips themselves, with what each looks for moved away: 16 of them, over the corpus, PICSimLab, `picsim.h`, the vendors' packages, node and the cores. It is red with the variable gone, and with any one of the pattern's eight words dropped. The last two words, `core unavailable` and `not built[;,] run`, came from the review: the job builds the cores. A second test is red with a pattern that takes a toolchain's skip.
- With 74 files (the slice with the whole of group 83, as OH-668's fetch reads `83`, and the 24) and the pattern set, on Linux: `test_timing.py` and `test_conformance.py`, 44 passed, no skip, 113 s on this machine under load. With `29.json.gz` out of the first 67, `test_timing.py`: 1 failed, naming it, and 20 passed; without the variable that one skips.
- Over the 758 skips of rules run 51814749055 the pattern matches two, for 0C and 9F, and nothing else.
- Not checked: a run on GitHub, and what the 24 files add to the job's time there.

WAITS FOR the owner: a push with a login that has the `workflow` scope, and nothing else.

TO LAND IT: OH-668's half is on master (4a84261d): the fetch takes `83` as the whole group and fails on any file it does not get, and OH-668 no longer claims `rules.yml`. All 24 names below are files the corpus has. Save the patch below to a file, `git apply` it from the repository root, run `python -m pytest -q tests/rules/test_ci_skips.py tests/rules/test_checkers_are_wired_into_ci.py`, and push with a login that has the `workflow` scope. The same is on the local branch `oh-669-owner` of the clone at `~/src/OpenHardware`. Read the first rules run after it for skips the pattern now fails.

````diff
diff --git a/.github/workflows/rules.yml b/.github/workflows/rules.yml
index c8e9bfed..4c60e641 100644
--- a/.github/workflows/rules.yml
+++ b/.github/workflows/rules.yml
@@ -23,6 +23,14 @@ env:
   # tests/rules/test_patch_0002.py's compile tests skip, and a skip is green:
   # that is how no rules run compiled 0002 against 9343909 (OH-375).
   PICSIM_INCLUDE: ${{ github.workspace }}/../picsim/include
+  # What this job fetches, builds or is given, as a pattern: a test that skips
+  # for want of one of these fails (tests/ci_skips.py, OH-669). A skip is
+  # green, and the tests of the 8088's clocks skipped in every run for files
+  # the slice below did not ask for. **A step that starts fetching something
+  # new adds its word here**; nothing else asks for it. Toolchains this job
+  # does not install stay out, and their tests skip.
+  OH_CI_HAS: "8088|PICSim|PICSIM_INCLUDE|third_party.bsp|no node|node is not\
+    |core unavailable|not built[;,] run"
 
 jobs:
   check:
@@ -126,6 +134,10 @@ jobs:
       #   8D 8E C4 06         LEA, segment moves, LES, PUSH ES
       #   60 D6 D8 C0         the undocumented four: a Jcc alias, SALC, a
       #                       coprocessor escape, and a second RET encoding
+      #   0C to FE.1, last two lines
+      #                       what test_timing.py reads by name and the rest
+      #                       lacks: the forms it holds to Intel's clock table,
+      #                       and LAHF, 9F, which it holds against it
       #
       # HLT has no corpus file at all -- it cannot be single-stepped, because
       # the rig's next step never arrives -- so tests/i8086/test_abi.py checks
@@ -137,6 +149,8 @@ jobs:
           D0.4 D2.2 27 D4 A4 A6 E4 FC F6.4 F6.5 F6.7
           54 FF.6 83 B8 C7 81.0 40 48 FE.0 FF.2
           E2 CD CF 9A 8D 8E C4 06 60 D6 D8 C0
+          0C 25 2F 4B 80.7 81.2 85 86 8A 8C 93 98
+          9E 9F A9 B2 BD D1.5 DB FA F6.0 F7.0 F7.3 FE.1
 
 
       # Informational, not a gate. Prints the pass rate against the committed
diff --git a/tests/rules/test_ci_skips.py b/tests/rules/test_ci_skips.py
index a9ba4683..cd42c0e6 100644
--- a/tests/rules/test_ci_skips.py
+++ b/tests/rules/test_ci_skips.py
@@ -14,6 +14,7 @@ import subprocess
 import sys
 
 import pytest
+import yaml
 
 from tools import sst8088
 
@@ -105,3 +106,116 @@ def test_an_empty_corpus_directory_fails_and_does_not_skip(tmp_path, monkeypatch
     with pytest.raises((sst8088.CorpusError, pytest.skip.Exception)) as raised:
         test_conformance._corpus_files()
     assert raised.type is sst8088.CorpusError
+
+
+# --- the pattern the rules job sets ----------------------------------------
+
+WORKFLOW = REPO / ".github" / "workflows" / "rules.yml"
+
+#: The skips themselves, reached by moving what each one looks for.
+REAL_SKIPS = '''
+import shutil
+
+import pytest
+
+from tests.i8086 import test_conformance, test_timing
+from tests.rules import test_import_pindefs, test_patch_0002
+from tests.webui import test_board_run, test_emulator, test_orbit_pointers, test_pad_labels
+from webui import picsimlab
+
+def no_library():
+    raise test_emulator.abi.AbiError("no library")
+
+@pytest.fixture(autouse=True, scope="module")
+def nothing_is_here(tmp_path_factory):
+    # Of the module, so that it is in place before `seen` looks for node.
+    gone = tmp_path_factory.mktemp("gone") / "third_party" / "bsp"
+    with pytest.MonkeyPatch.context() as monkeypatch:
+        monkeypatch.setattr(test_emulator.abi, "load", no_library)
+        monkeypatch.setattr(test_board_run.targets, "find", lambda name: None)
+        monkeypatch.setattr(picsimlab, "find_source", lambda: None)
+        monkeypatch.setattr(picsimlab, "find_install", lambda: None)
+        monkeypatch.setattr(shutil, "which", lambda name: None if name == "node" else name)
+        monkeypatch.setattr(test_import_pindefs, "BSP_DIR", gone)
+        monkeypatch.setattr(test_import_pindefs, "ESP32_BSP", gone / "arduino-esp32")
+        for module in (test_conformance, test_timing):
+            monkeypatch.setattr(module, "CORPUS", gone)
+        monkeypatch.delenv("PICSIM_INCLUDE", raising=False)
+        yield
+
+def test_corpus_absent():
+    test_conformance._corpus_files()
+
+def test_corpus_absent_for_the_harness():
+    test_conformance.test_the_fetched_corpus_runs_if_it_is_present()
+
+def test_corpus_absent_for_the_clocks():
+    test_timing.corpus_files()
+
+def test_corpus_lacks_a_file():
+    test_timing.corpus_file("29")
+
+def test_picsimlab_source(upstream):
+    pass
+
+def test_picsimlab_install(board_art):
+    pass
+
+def test_picsim_unset():
+    test_patch_0002._compile_env()
+
+def test_picsim_without_its_header(monkeypatch, tmp_path):
+    monkeypatch.setenv("PICSIM_INCLUDE", str(tmp_path))
+    test_patch_0002._compile_env()
+
+def test_packages_absent():
+    test_import_pindefs._needs_the_fetched_packages()
+
+def test_packages_lack_one(monkeypatch, tmp_path):
+    bsp = tmp_path / "third_party" / "bsp"
+    bsp.mkdir(parents=True)
+    monkeypatch.setattr(test_import_pindefs, "BSP_DIR", bsp)
+    test_import_pindefs._needs_the_fetched_packages("zephyr")
+
+def test_packages_lack_the_esp32s():
+    test_import_pindefs.test_the_s3s_usb_pads_rest_on_the_same_five_variants_as_its_jtag()
+
+def test_node_for_the_labels(tmp_path):
+    test_pad_labels.run([], tmp_path)
+
+def test_node_for_the_orbit(seen):
+    pass
+
+def test_node_for_the_scripts():
+    test_emulator.test_the_browser_scripts_parse()
+
+def test_a_core_that_does_not_load(core):
+    pass
+
+def test_a_core_that_is_not_built():
+    test_board_run.needs_core()
+
+core = test_emulator.core
+seen = test_orbit_pointers.seen
+'''
+
+
+def _rules_job_env() -> dict:
+    workflow = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
+    job = workflow["jobs"]["check"]
+    [suite] = [s for s in job["steps"] if str(s.get("run", "")).split()[:1] == ["pytest"]]
+    return {**workflow.get("env", {}), **job.get("env", {}), **suite.get("env", {})}
+
+
+def test_the_rules_job_fails_every_skip_for_what_it_has(tmp_path):
+    held = _rules_job_env().get("OH_CI_HAS")
+    assert held, f"{WORKFLOW.name} no longer says what it has, so every skip in it is green"
+    _, counts, out = _run(tmp_path, REAL_SKIPS, held)
+    assert set(counts) == {"failed", "error"}, out
+    assert out.count("CI says it has this") == REAL_SKIPS.count("\ndef test_"), out
+
+
+def test_the_rules_job_still_skips_for_what_it_does_not_install(tmp_path):
+    skip = 'import pytest\n\ndef test_a():\n    pytest.skip("no avr-g++ on PATH")\n'
+    _, counts, out = _run(tmp_path, skip, _rules_job_env()["OH_CI_HAS"])
+    assert counts == {"skipped": 1}, out
````

**Note 2026-12-26:** Waiting on the owner, per MOI's blocked sweep: In an up-to-date worktree of master, apply the ticket's patch with `git apply --3way`, run `pytest tests/rules/test_ci_skips.py`, then commit and `git push origin HEAD:master` from a MOI machine whose existing GitHub login already carries workflow scope, changing no credential or guard, and note the exact error on the ticket if the push is refused. It needs a login, which only the owner does. It is on the To do list as blocked-openhardware-64049d-OH-669; ticking it done there reopens this ticket.

**Note 2026-12-26:** CURRENT STATE, for whoever opens this next: only the second-half patch in the note above is left to land. The sections before the notes are the plan this was filed with and are out of date: `test_ci_skips.py` is written and on master, OH-668 is done, and the pattern and the list of files to use are the patch's, not theirs. `~/src/OpenHardware`, where the branch `oh-669-owner` is, is on the Linux worker's machine; the patch in this ticket is the same and is enough. Until it lands `OH_CI_HAS` is set nowhere, so a rules run whose tests skip for want of a file still passes. From MOI-2730.

**Note 2027-01-01:** From MOI-3621: the laptop ALEXYOUDUDE's existing GitHub login lists the workflow scope (gh auth status, 2027-01-02) and git there uses that login, so it looks like a machine this push can be made from. Not tried. OH-704, which keeps one red rules step from hiding the rest, waits on this ticket.
