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
- core/cortexm0/exception.cc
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

**Note 2026-12-03:** M2 ticked: TBB/TBH are a 'table' group in groups.json.gz, with the table after the instruction (Rn = PC, PC read unaligned as address+4) or in the sandbox; test_every_group_case_matches_both_oracles passes, and fails against the literal-only thumb2.cc. Unicorn faults some TBH cases of both forms (23 of tbh [pc], 18 of tbh [rn] attempts) whose far target lands off its map; the two agree on every case both run. TBB/TBH with SP, Rm = PC, or not last in an IT block stay refused (UNPREDICTABLE).

**Note 2026-12-03:** M3 ticked: LDREX/STREX/CLREX (word, byte, halfword) are an 'exclusive' group in groups.json.gz, each case run after a CLREX so it starts with the monitor closed: the load alone, the store with nothing marked, load then store, and load, CLREX, store. test_every_group_case_matches_both_oracles passes, with no parted cases, and fails against d529519's core. The monitor lives in Cpu and is cleared by reset, CLREX, every STREX, and exception entry and return. test_an_exception_between_ldrex_and_strex_makes_the_strex_fail fails with exception.cc's clears removed. Refused as Unimplemented, with test_an_exclusive_the_architecture_leaves_open_is_refused_untouched: a STREX to an address other than the marked one (IMPLEMENTATION DEFINED), at another size (UNPREDICTABLE), and an unaligned exclusive (a UsageFault this core does not model). LDREXD/STREXD are not Armv7-M and stay refused. The exclusives left the random single-step generator for UNVECTORED, because a lone step would start on whatever monitor the case before it left.

**Note 2026-12-03:** M4 ticked: a 'system' group in groups.json.gz holds DSB/DMB/ISB (any option), NOP.W, MRS of APSR/EAPSR/EPSR and MSR APSR with each mask; it passes and fails against 61d7956's core. Icicle parts on every MSR APSR (it writes the wrong bits; Unicorn matches B5.2.3) and on MRS APSR with GE set (it drops GE), so those cases are kept only where both agree and the rest are held by test_mrs_reads_q_and_ge_and_msr_writes_only_its_mask, whose MSR rows are the first parted case for each mask. IPSR, IAPSR, XPSR and PRIMASK fault in icicle and are held by hand: test_mrs_reads_ipsr_in_a_handler, test_msr_primask_holds_off_an_exception_and_mrs_reads_it. Every wide hint retires as a NOP (test_every_wide_hint_retires_as_a_nop); icicle faults on all of them and Unicorn on yield.w and wfe.w. APSR now carries Q and GE under Armv7E-M only. Refused, with test_what_the_interpreter_refuses_it_refuses_untouched holding each: wide CPSID/CPSIE (UNDEFINED in Armv7-M, and both oracles fault), MSP/PSP/BASEPRI/BASEPRI_MAX/FAULTMASK/CONTROL (listed in REFUSED: one stack pointer, no execution priority but PRIMASK's), an empty or mismatched MSR mask, SP/PC operands, CLREX with option other than 1111, and UDF.W.

**Note 2026-12-03:** M5 ticked: the DSP extension (the S/Q/SH/U/UQ/UH parallel add and subtract, SEL, QADD/QSUB/QDADD/QDSUB, SSAT/USAT and their 16-bit forms, PKHBT/PKHTB, the halfword and dual multiplies, SMLAW/SMULW, SMMLA/SMMLS/SMMUL, USAD8/USADA8, the SMLAL halfword and dual long multiplies, UMAAL) is a 'dsp' group in groups.json.gz, drawn with Q and GE in the PSR and operands at the saturation edges a third of the time; test_every_group_case_matches_both_oracles passes and fails against 182b6f6's core. Icicle faults on the Q-prefixed SIMD forms, QADD and its kin, SMLAW/SMULW and USAD8/USADA8, and saturates SSAT/USAT/SSAT16/USAT16 to the wrong bound while clearing Q; parted records each. Those are held by five hand tests to the pseudocode's values (the saturating arithmetic, the saturating SIMD lanes, the word-by-halfword multiplies, the absolute differences, SSAT/USAT and Q stickiness), all five failing against 182b6f6's core; a one-off run of every DSP form against Unicorn alone agreed with the core. SSAT/USAT/SSAT16/USAT16 left the random single-step generator for UNVECTORED, since its PSR never holds Q. Refused, held by test_what_the_interpreter_refuses_it_refuses_untouched: SP or PC as any operand, the unallocated parallel op and prefix, SMMLS with no accumulator, a dual or SMMLA form with hw2[5] set or hw2[7:6] non-zero, a long multiply with RdLo = RdHi, and PKH with S set.

**Note 2026-12-03:** Landing came back: id collision. The first landing pushed only the four tickets filed under this one, as OH-64 landed OH-273..276 before its code. It stopped before pushing because origin took OH-281 and OH-282 (OH-251's) between its id check and its push; nothing was pushed. The four are refiled as OH-285..288 (OH-280 is skipped on origin and may be held unpushed elsewhere; OH-283/284 are left for whoever files next). Their tickets no longer list in touches the files this one holds: they name them in the body, as OH-202 and OH-248 do, so no two open tickets claim one file.

**Note 2026-12-03:** Landing held: tools/m4_oracle.py, thumb2.cc, cpu.h, cpu.cc, exception.cc, test_thumb2_exec.py and m4/** are claimed on master by OH-271 (a6b977d, 02:40), and this ticket's claims on them were never pushed, so while both are open check_ticket_claims and test_tickets fail on the collision, and with this one done its code is a write into OH-271's files. OH-271's session was asked to land first; this branch then rebases onto it and lands.
