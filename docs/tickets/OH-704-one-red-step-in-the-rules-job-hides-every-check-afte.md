---
id: OH-704
title: One red step in the rules job hides every check after it
status: blocked
priority: P2
created: '2027-01-01'
touches:
- tests/rules/test_rules_checks_all_run.py
---

From MOI-3621, the class behind OH-703: something outside this repository breaks one step of the rules job, GitHub skips every step after it, and this repository's own commits go unchecked until somebody has repaired it.

It has happened twice in a week. On 2026-12-26 the corpus server refused requests and c4379ee was left untested (OH-671). On 2027-01-01 upstream's rename stopped the job at check_part_schemas with nine steps still to run: 98 runs in a row ran neither the licence, symbol, claim and patch checks nor one test.

WHY IT GOT THROUGH. No check on a commit here could have stopped it: the change was upstream's. The daily run (OH-375) is the step meant to catch that, and it did, on its first run after the rename. What it cannot do is keep the other checks going. The job is one list of steps, and a step runs only if all before it passed.

THE CHANGE. In .github/workflows/rules.yml, move setup-python and "Install dependencies" up to just after the checkout. "Install dependencies" gets `id: ready`, and every step after it, the two clones and the reference check included, gets

```yaml
        if: ${{ !cancelled() && steps.ready.outcome == 'success' }}
```

A red step still turns the job red; the ones after it now run and show their own result. No check is loosened, and the second test below refuses `continue-on-error`. Only the checkout, Python or pip failing still hides the rest. Tried in a scratch clone in that order: the two tests pass, the first fails on today's file, and test_checkers_are_wired_into_ci.py and test_rules_downloads.py pass. Only a run on GitHub shows the steps running.

Say in the workflow's comment: read the first red step first. Without the corpus, the cores, the patches or the board packages, later steps fail or skip for that reason, and the baseline can be green on fewer files. A red run also takes as long as a green one.

```python
# tests/rules/test_rules_checks_all_run.py
RUNS_ANYWAY = "${{ !cancelled() && steps.ready.outcome == 'success' }}"


def test_a_red_step_hides_no_later_one():
    steps = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]["check"]["steps"]
    ready = [step.get("id") for step in steps].index("ready")
    hidden = [step.get("name", step.get("uses")) for step in steps[ready + 1:]
              if step.get("if") != RUNS_ANYWAY]
    assert not hidden, f"skipped when an earlier check is red: {hidden}; give each `if: {RUNS_ANYWAY}`"


def test_no_step_is_let_off_its_failure():
    job = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]["check"]
    excused = [step.get("name") for step in job["steps"] if "continue-on-error" in step]
    assert "continue-on-error" not in job and not excused, excused
```

Done when those tests pass and a run on a branch with one check broken on purpose is red, with the steps after it run.

IT WAITS on OH-669, which claims rules.yml for a patch to the same steps. When OH-669 is done, set this to open and add .github/workflows/rules.yml to its touches before editing. The push carries a workflow file, so it needs a login with the `workflow` scope.

TURNED DOWN: two jobs, one for what reads upstream. The line would show at a glance whose fault a red is, but the test suite reads upstream too, so it would have to be split as well, and the corpus failure would still have hidden the rest. Pinning upstream: rules/upstream-sync.md section 4 refuses it.

**Note 2027-01-01:** Blocked: it waits on OH-669 to be done and to stop claiming .github/workflows/rules.yml.

**Note 2027-01-01:** The test file needs, above the two tests: `import pathlib`, `import yaml` and `WORKFLOW = pathlib.Path(__file__).resolve().parents[2] / '.github' / 'workflows' / 'rules.yml'`. OH-669, which this waits on, itself waits on a push from a login with the workflow scope.
