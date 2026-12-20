---
id: OH-375
title: rules skips patch 0002's compile test, because rules.yml never sets $PICSIM_INCLUDE,
  so an upstream PICSimLab change breaks the x86 build unseen
status: in-progress
priority: P2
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

- [ ] 1. Locally, with lcgamboa/picsim HEAD shallow-cloned and `$PICSIM_INCLUDE` set to its `include/`, `pytest -rs tests/rules/test_patch_0002.py` passes against PICSimLab HEAD with no PICSIM_INCLUDE skip.
- [ ] 2. A new test in tests/rules/test_patch_0002.py fails on the current rules.yml (no PICSIM_INCLUDE in the check job) and passes on the edited one.
- [ ] 3. rules.yml shallow-clones lcgamboa/picsim at HEAD after the PICSimLab clone, exports PICSIM_INCLUDE through $GITHUB_ENV with no self-symlink, and has a daily `schedule:` trigger; the step's script run locally leaves a PICSIM_INCLUDE holding picsim.h.
- [ ] 4. `python tools/checkall.py` passes in the worktree with the change.
- [ ] 5. The change is on origin/master (a push with `workflow` scope) and a rules run on it shows test_patched_sources_compile_and_board_is_concrete passed, not skipped.
