---
id: OH-669
title: 'a test that skips in CI for want of something CI has counts as a pass: rules
  runs the timing tests without the files they read'
status: in-progress
priority: P2
owner: worker/oh-669
created: '2026-12-26'
touches:
- tests/ci_skips.py
- tests/conftest.py
- tests/rules/test_ci_skips.py
- tests/i8086/test_conformance.py
---

From MOI-2730, and the class of failure behind OH-668: rules asked for 43 corpus files, got fewer, and passed. OH-668 makes the fetch fail when a file does not arrive. This ticket is the other half: a test that skips because it lacks something CI is meant to have counts as a pass today.

## Milestones

Two halves. The first needs no workflow edit and lands now; the second edits `.github/workflows/rules.yml`, which OH-668 claims and which this worker's push cannot carry, so it is a patch here for the owner's push.

- [ ] With `OH_CI_HAS` set, a test, a fixture or a subtest that skips for held material fails the run and the report names the reason (`tests/rules/test_ci_skips.py`, red without the hook).
- [ ] A skip for anything else stays a skip, an xfail stays an xfail, and with `OH_CI_HAS` unset nothing changes (same file).
- [ ] An empty 8088 corpus directory skips with a message that names the 8088 corpus (same file, red on the old message).
- [ ] With the 24 files added to OH-668's slice, `test_timing.py` and `test_conformance.py` pass with no skip under `OH_CI_HAS`; with `29.json.gz` taken out they fail and name it.
- [ ] The second half is a patch here that applies over OH-668's: `OH_CI_HAS` and the 24 files in `rules.yml`, and a test, red when the variable is gone or misses one of the real skip messages.
- [ ] The pattern, run over every skip of a current rules log, matches the corpus skips and nothing else.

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
