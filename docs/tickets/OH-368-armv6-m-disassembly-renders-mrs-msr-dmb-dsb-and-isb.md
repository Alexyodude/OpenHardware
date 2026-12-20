---
id: OH-368
title: Armv6-M disassembly renders MRS, MSR, DMB, DSB and ISB as .short, two bytes
  wide
status: done
priority: P2
created: '2026-12-20'
touches:
- core/cortexm0/disasm.py
- tests/cortexm0/test_disasm.py
---

Since OH-365 the core executes MRS, MSR, DMB, DSB and ISB under V6M, but core/cortexm0/disasm.py under the V6M profile still treats BL as the only 32-bit instruction: each of the five renders as `.short 0xNNNN` with width 2, so the second halfword is then decoded as an instruction of its own and the listing desyncs from what executes. The Armv7-M paths at disasm.py ~1061-1086 already render them; the V6M path needs the same five (and only those five, with Armv6-M's SYSm set and op2 000), width 4. The docstring at tests/cortexm0/test_disasm.py:282 ("The one 32-bit instruction Armv6-M has") is false since OH-365 and should change with it. Found while doing OH-365.

## Milestones

1. [x] Under V6M, `disasm.decode` names MRS and MSR of every SYSm Armv6-M allocates, and DSB, DMB and ISB `sy`, at width 4, each equal to `arm-none-eabi-objdump -m armv6-m`'s rendering after the special-register respelling -- tests in tests/cortexm0/test_disasm.py that fail against origin/master's disasm.py and pass with the fix.
2. [x] Under V6M the Armv7-M-only neighbours (MRS/MSR of BASEPRI, BASEPRI_MAX and FAULTMASK, MSR with a mask other than 10, NOP.W and the wide hints, CLREX, op2 other than 000) still render as `.short`, width 2 -- a test as in (1).
3. [x] Across hw1 0xF380-0xF38F, 0xF3AF, 0xF3BF and 0xF3EF and every hw2 with op2 000, the V6M listing gives width 4 exactly where the V6M core executes the pair -- a test stepping the core, failing on origin/master.
4. [x] The docstrings that call BL Armv6-M's only 32-bit instruction (disasm.py, test_disasm.py:282) say six; `python tools/checkall.py` and bare `pytest` pass in this worktree.

## Notes

- 2026-12-20: `_system_v6m` in disasm.py, called from format 19 before the BL check. It reuses `_wide_system`'s spellings and narrows them to op2 000, Armv6-M's SYSm set, MSR mask 10, and Rd/Rn not SP or PC. That is exactly the set `execute_system_v6m` runs, so a barrier with a reserved option (which the core runs) is `.word`, width 4.
- Five tests were added to test_disasm.py. Four fail against origin/master's disasm.py, and all 21 in the file pass with the fix. The core sweep steps 77,824 pairs and finds 356 that run.
- `test_armv7_m_neighbours_stay_short_under_v6m` (milestone 2) passes on origin/master too. That is by design: master already rendered them `.short`, so the test guards against the fix claiming too much. The milestone 3 sweep fails in that direction as well.
- 2026-12-20: landed on master as d7656f0.
