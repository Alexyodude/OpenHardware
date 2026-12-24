---
id: OH-420
title: The two probe workflows state no permissions and leave their token where every
  later step can read it
status: in-progress
priority: P2
created: '2026-12-24'
---

Found while doing OH-416, which does the same for rules.yml. .github/workflows/nogui-probe.yml and .github/workflows/x86-board-probe.yml state no `permissions`, so their token gets the repository's default, and their checkout step leaves that token in openhardware/.git/config, where every later step can read it. Both then clone PICSimLab and run its build scripts. Neither clone needs the token: the repositories are public.

The change: `permissions: contents: read` at the top of both files, and `persist-credentials: false` on their checkout. The test OH-416 adds for rules.yml, test_no_step_can_find_a_token_that_writes in tests/rules/test_checkers_are_wired_into_ci.py, can then cover all the workflows that only read.

OH-347 holds nogui-probe.yml and OH-372 holds x86-board-probe.yml, so this ticket claims neither until they are done. The push needs a credential with GitHub's `workflow` scope, which the workers' does not have.

Done when: that test covers both files and fails without the change, and a run of each by hand gets as far as it did before.

**Note 2026-12-24:** Not taken in the OH-417 batch: OH-347 (in progress) still claims .github/workflows/nogui-probe.yml and OH-372 (open, owner) claims x86-board-probe.yml, and the workers' push credential lacks the workflow scope, so a worker cannot land it. It needs those two done and a push by someone with that scope.

## Milestones

- [ ] 1. `test_no_step_can_find_a_token_that_writes` covers nogui-probe.yml and x86-board-probe.yml as well as every other workflow that only reads, and fails for each of the two on master's version of the file.
- [ ] 2. Both files state `permissions: contents: read` at the top and `persist-credentials: false` on their checkout; the test passes and `actionlint` finds nothing new.
- [ ] 3. No step in either file uses the token: every clone in them, and in the PICSimLab scripts they run, is of a public repository.
- [ ] 4. The patch in this ticket applies to origin/master and an Opus critic has approved it.
- [ ] 5. The patch is on master, and a run of each workflow by hand gets as far as it did before.
