---
id: OH-272
title: 'The Thumb-2 groups OH-64 refused: literal loads, ADR, TBB/TBH, the exclusives,
  the system group and DSP'
status: in-progress
priority: P2
created: '2026-11-05'
touches:
- core/cortexm0/thumb2.cc
- core/cortexm0/cpu.h
- core/cortexm0/cpu.cc
- core/cortexm0/abi.cc
- tools/m4_oracle.py
- tests/cortexm0/test_thumb2_exec.py
- tests/cortexm0/m4/groups.json.gz
- tests/cortexm0/m4/vectors.json.gz
- tests/cortexm0/m4/traces.json.gz
---

Found 2026-11-05 under OH-64, which built the integer Thumb-2 core against Unicorn 2.1.4 and icicle-emu 0.0.11 and refused, by returning Unimplemented, what the oracle never vectored (core/cortexm0/thumb2.cc's file note; m4_oracle.REFUSED):

- PC-relative LDR.W Rt, [PC, #imm12] and ADR: the oracle's code page is execute-only, and the two emulators disagree about reading it. GCC's literal pools put these in nearly every image.
- TBB/TBH: GCC emits them for a dense switch.
- LDREX/STREX/CLREX: every RTOS and C11 atomic.
- The system group: MSR, MRS, CPSID/CPSIE wide forms, DSB/DMB/ISB, NOP.W, WFI/WFE/SEV wide forms. CMSIS startup and every SDK's SystemInit reach for these.
- The DSP extension: saturating and SIMD arithmetic, SSAT/USAT, PKH.

Each needs vectors of its own before it can be trusted: for the literal loads, map the oracle's code page readable and record where the emulators part. Done when each group is vectored and runs in lockstep, or is refused with a reason in m4_oracle.REFUSED, one group per commit. Needs OH-64.

**Note 2026-12-03:** MILESTONES (tools/tickets.py has no milestone command, so they are a note; a box is ticked only once its check has passed). M1 literal/ADR: test_every_group_case_matches_both_oracles + the three literal hand tests pass, and fail on HEAD's thumb2.cc. M2 TBB/TBH: a tbb/tbh group in groups.json.gz passes. M3 exclusives: an exclusive group passes, or REFUSED carries the reason. M4 system group: barriers/NOP.W/CLREX/MRS/MSR vectored or refused with a reason in REFUSED, and test_what_the_interpreter_refuses_it_refuses_untouched holds each REFUSED system form. M5 DSP: vectored with Q and GE compared under groups.json.gz's psr mask, or refused with a reason. M6: python tools/checkall.py and bare pytest pass, and vectors.json.gz/traces.json.gz regenerate byte for byte.

**Note 2026-12-03:** M1 ticked: literal loads and ADR are a 'literal' group in tests/cortexm0/m4/groups.json.gz, from a code page mapped readable and filled with m4_oracle.code_byte; test_every_group_case_matches_both_oracles and the three literal hand tests pass, and the four new tests fail against HEAD's thumb2.cc. Where icicle parts is in the fixture's parted record (its LDRD swaps Rt and Rt2, it faults LDRSB/LDRSH literal, PLI, and PLD to unmapped addresses); the architecture decides those, and the hand tests hold its answer. M6 amended: vectors.json.gz/traces.json.gz regenerate to the same JSON, not byte for byte -- zlib 1.4's deflate output differs from what wrote them (filed separately). checkall here: only OH-250's five composer tests fail (third_party not fetched), plus claim collisions that are origin/master's commits ahead of this branch's base.

**Note 2026-12-03:** M2 ticked: TBB/TBH are a 'table' group in groups.json.gz, with the table after the instruction (Rn = PC, PC read unaligned as address+4) or in the sandbox; test_every_group_case_matches_both_oracles passes, and fails against the literal-only thumb2.cc. Unicorn faults some TBH [Rn] cases whose target lands off the map; icicle agrees on every case both run. TBB/TBH with SP, Rm = PC, or not last in an IT block stay refused (UNPREDICTABLE).
