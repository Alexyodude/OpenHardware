---
id: OH-270
title: Armv6-M executes UDF (0xDE00-0xDEFF) as a branch rather than stopping
status: in-progress
priority: P2
owner: oh-270
created: '2026-11-05'
touches:
- core/cortexm0/exec.cc
- tests/cortexm0/test_program.py
- docs/tickets/OH-270-*
---

Found 2026-11-05 under OH-64. core/cortexm0/exec.cc decodes Format 16, the conditional branch, as (encoding & 0xF000) == 0xD000 -- which takes 0xDE00-0xDEFF too, so UDF #imm8 runs as a branch on condition 0xE, which condition_holds treats as always. The architecture makes 0xDExx permanently undefined: a real Cortex-M0+ takes a HardFault. GCC emits udf for __builtin_trap, so an RP2040 or SAMD21 image that traps branches somewhere instead of stopping and naming the address. SVC (0xDFxx) is caught before Format 16 and is not affected.

OH-64 refuses UDF only under the Armv7E-M profile (the guard beside the IT checks in exec.cc), and left Armv6-M as found because changing it moves the behaviour the M0+ suites pin; the m4 vectors' 'udf #0' case in tests/cortexm0/test_thumb2_exec.py covers the M4 half only.

Done when: under Armv6-M, 0xDE00-0xDEFF returns Unimplemented with the PC at the instruction, as the Armv7E-M path does; a test in tests/cortexm0 is red on the old behaviour; the M0+ suites still pass. exec.cc is OH-64's until it lands.

**Note 2026-12-03:** Milestones (tools/tickets.py has no milestone command, so they are listed here and ticked by later notes): M1 a test in tests/cortexm0/test_program.py runs 0xDE00 and 0xDEFF under Armv6-M and expects abi.Unimplemented with PC at the instruction and nothing moved, and is red on the unfixed exec.cc; M2 exec.cc refuses 0xDE00-0xDEFF under Armv6-M and that test is green; M3 pytest tests/cortexm0 passes whole; M4 python tools/checkall.py passes.

**Note 2026-12-03:** M1 done: test_udf_is_refused_not_run_as_a_branch_on_condition_e failed with 'DID NOT RAISE Unimplemented' on the unfixed core. M2 done: exec.cc refuses (encoding & 0xFF00) == 0xDE00 before Format 16; the test passes after python tools/build_core.py (ensure_built does not rebuild a stale library). M3 done: pytest tests/cortexm0 195 passed, 22 skipped -- skips are the absent arm-none-eabi toolchain, rp2040js and the Armv6-M corpus, which is formats 1-4 only (below 0x4400) and holds no 0xDExx.

**Note 2026-12-03:** M4 not met as written, for reasons outside this ticket: python tools/checkall.py fails two rows. 'no two tickets claim one file' compares against the worktree's stale local master; tools/check_ticket_claims.py --base origin/master passes (262 tickets). 'the test suites pass' is 5 failed, 2698 passed, 791 skipped -- all five in tests/rules/test_compose_board_3d.py, for third_party/arduino-uno/UNO-TH_Rev3e.brd and the fetched layouts absent from a fresh worktree, which is OH-250. Independent review (code-reviewer) approved the diff. The simplify CLI named in the brief does not exist on this machine, so that step was skipped.
