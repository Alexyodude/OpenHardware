---
id: OH-369
title: Armv6-M executes BLX immediate (op2 1x0) as BL
status: done
priority: P2
owner: session/oh-369
created: '2026-12-20'
touches:
- core/cortexm0/exec.cc
- tests/cortexm0/test_bl_v6m.py
---

execute_wide in core/cortexm0/exec.cc takes any second halfword with bits [15:14] = 11 as BL. That includes op2 = 1x0 -- hw2 0xC000-0xC7FF and 0xE000-0xE7FF, BLX (immediate) in Armv7 and UNDEFINED on Armv6-M (DDI0419 A5.3, BL is op2 = 1x1) -- so under V6M an encoding that should raise HardFault branches and writes LR instead. The test is `(second & 0xD000) == 0xD000`; whatever is left goes to execute_system_v6m, which already refuses it. Needs a test that BLX-immediate under V6M is refused with state unchanged, and that every BL still decodes. Found while doing OH-365, which claims exec.cc until it lands.

## Milestones

1. [x] Under V6M, every BLX (immediate) second halfword (0xC000-0xCFFF and 0xE000-0xEFFF; J2 is hw2[11], so all 8192) is refused as Unimplemented with r0-r15 and APSR unchanged -- a test in tests/cortexm0/test_bl_v6m.py that fails on origin/master's core and passes on this one.
2. [x] Under V6M every BL second halfword (0xD000-0xDFFF, 0xF000-0xFFFF, all 8192) with every first halfword (0xF000-0xF7FF) covered at least once still branches to the DDI0419 A6.7.13 target and writes LR = next | 1 -- a test in the same file, passing before and after the fix.
3. [x] python tools/checkall.py and bare pytest pass in this worktree.

**Note 2026-12-20:** Fixed: execute_wide takes BL only at (second & 0xD000) == 0xD000, op2 1x1; the rest goes to execute_system_v6m, which refuses it, and step_once puts PC back. tests/cortexm0/test_bl_v6m.py runs all 8192 BLX-immediate hw2 (refused, r0-r15 and APSR unchanged; fails on origin/master's core) and all 8192 BL hw2 across all 2048 hw1 against DDI0419 A6.7.13's target. An opus critic caught that the first cut's ranges (0xC000-0xC7FF etc.) held J2 = 0 and so covered half; widened. checkall and bare pytest pass. V7EM was already right (thumb2.cc branch() refuses link && !wide_form).

**Note 2026-12-20:** Landing came back: the landing subagent's tests, checkall and claim check all passed on a rebased tree (cortexm0 419 passed), but three pushes lost the race to other workers (non-fast-forward), and the fourth was refused by the permission layer because it chained the claim check and the push into one command, which the landing sequence forbids. Landed by the parent session instead, with each step as its own command.

**Note 2026-12-20:** MOI's spec review: passed; no item is unmet in what landed (2 commits; 2 met, 0 unmet, 1 unverified).

- MET: Under V6M, all 8192 BLX (immediate) second halfwords are refused as Unimplemented with r0-r15 and APSR unchanged, with a test that fails on the old core (In 6477a43, `exec.cc` now requires `(second & 0xD000) == 0xD000` for BL, and `test_bl_v6m.py` covers 0xC000-0xCFFF and 0xE000-0xEFFF, asserting the exception and unchanged state; the old mask would ha)
- MET: Under V6M, every BL second halfword, with every first halfword, still branches to the A6.7.13 target and writes LR = next \ (1 | `test_bl_v6m.py` (6477a43, tidied in 880be8d) runs all 8192 BL values, asserts that all 2048 first halfwords are seen, and checks PC, LR and APSR; the new mask still matches all of these, as the o)
- UNVERIFIED: `python tools/checkall.py` and bare `pytest` pass in the worktree (The diff shows no run; output or CI results from both commands on the landed tree would show it.)
