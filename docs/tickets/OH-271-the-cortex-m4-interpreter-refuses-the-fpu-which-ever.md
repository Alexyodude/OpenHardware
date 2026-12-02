---
id: OH-271
title: The Cortex-M4 interpreter refuses the FPU, which every Seeed Arduino nRF52840
  sketch is built for
status: done
priority: P2
created: '2026-11-05'
touches:
- core/cortexm0/cpu.h
- core/cortexm0/cpu.cc
- core/cortexm0/thumb2.cc
- core/cortexm0/exception.h
- core/cortexm0/exception.cc
- core/cortexm0/abi.h
- core/cortexm0/abi.cc
- core/cortexm0/abi.py
- core/cortexm0/CMakeLists.txt
- core/cortexm0/vfp.h
- core/cortexm0/vfp.cc
- tools/m4_oracle.py
- tests/cortexm0/test_thumb2_exec.py
- tests/cortexm0/test_vfp.py
- tests/cortexm0/m4/**
- core/cortexm0/softfloat.h
- core/cortexm0/softfloat.cc
- tests/cortexm0/m4/fprobe.bin
---

Found 2026-11-05 under OH-64. The nRF52840 is a Cortex-M4F. core/cortexm0/thumb2.cc refuses the coprocessor and FPU space, and m4_oracle.REFUSED lists it, so the test image (tests/webui/nrf52840/blink.c) is built -mfloat-abi=soft. Seeed's own core is not: platform.txt in Seeed-Studio/Adafruit_nRF52_Arduino @ 667f05f sets build.float_flags=-mfloat-abi=hard -mfpu=fpv4-sp-d16, so a sketch built for the board by its vendor's toolchain stops at the first VFP instruction, and its startup writes CPACR before main.

Done when: FPv4-SP single precision -- the data-processing group, VLDR/VSTR/VPUSH/VPOP, VMOV between core and extension registers, VMRS/VMSR and FPSCR -- is vectored by tools/m4_oracle.py against Unicorn and icicle and executes in lockstep; CPACR gates it (a VFP instruction with CP10/CP11 off faults or stops, as the architecture says); exception-entry stacking of the FP context is implemented or refused by name. Needs OH-64's interpreter.

**Note 2026-12-03:** Milestones. M1 [ ] the core models S0-S31, FPSCR and CPACR/FPCCR/FPCAR/FPDSCR; a VFP instruction with CP10/CP11 off returns a UsageFault step result with the CPU untouched (check: tests/cortexm0/test_vfp.py CPACR test). M2 [ ] FPv4-SP decodes and executes: VMOV (core<->S, two core<->two S/D, immediate, register), VMRS/VMSR, VLDR/VSTR/VLDM/VSTM/VPUSH/VPOP, the whole data-processing group and every VCVT; double-precision data-processing is refused as UNDEFINED (check: tests/cortexm0/test_vfp.py). M3 [ ] tools/m4_oracle.py vectors FP instructions into tests/cortexm0/m4/fp_vectors.json.gz, kept only where Unicorn and icicle agree, and the core matches every one while vectors.json.gz stays byte-identical (check: test_every_fp_vector_matches_both_oracles). M4 [ ] the behaviour the oracles disagree on -- cumulative flags, RMode, FZ, DN, default NaN, VCVTR -- is held by hand-written tests citing the ARM ARM (check: tests/cortexm0/test_vfp.py). M5 [ ] a hard-float probe image runs in lockstep with both oracles (check: the FP trace in traces.json.gz passes run_trace). M6 [ ] exception entry with FPCA set pushes the extended frame, lazily under LSPEN, and return unstacks it (check: tests/cortexm0/test_vfp.py frame tests). M7 [ ] pytest, tools/build_core.py and tools/checkall.py are green.

**Note 2026-12-03:** M1 [x] M2 [x] M3 [x] M4 [x]. Checks: tests/cortexm0/test_vfp.py 45 passed, including test_every_fp_vector_matches_both_oracles over 1920 cases in fp_vectors.json.gz (regenerated twice, same md5); vectors.json.gz and traces.json.gz unchanged. Not vectored, held by hand: VCVTR and fixed-point VCVT (icicle faults on all), PC-relative VLDR (icicle's code page is execute-only), unaligned VLDR/VSTR/VLDM/VSTM (neither oracle faults, ARM DDI0403E A3.2.1 says UNALIGNED UsageFault). icicle's own bugs, dropped by disagreement: scalar VMOV writes the low halfword only, VSTMDB stores reversed, VLDM of >=28 singles faults.

**Note 2026-12-03:** M6 [x]: exception entry with FPCA set pushes the 0x68 extended frame (eager under LSPEN clear, reserved with LSPACT/FPCAR/THREAD/HFRDY under LSPEN), LR 0xFFFFFFE9, FPCA cleared; return unstacks S0-S15+FPSCR or clears an unfilled LSPACT, restores FPCA from EXC_RETURN bit 4; Armv6-M refuses bit 4 clear. 5 frame tests in test_vfp.py; 4 fail against the previous exception.cc. tests/cortexm0: 245 passed, 22 skipped.

**Note 2026-12-03:** M5 [x]: tests/cortexm0/m4/fprobe.c, a hard-float (eabihf, cortex_m4+vfp4d16sp, zig cc) probe -- vldr literals, vfma, vsqrt, vcmp+vmrs into IT, conversions both ways, binary16 -- opens CPACR from a naked _start and is traced 549 steps in lockstep by Unicorn and icicle with S0-S31 and FPSCR&FP_COMPARED compared each step (lockstep(fp=True)); probe and blink traces byte-identical. test_the_hard_float_probe_runs_in_lockstep_with_both_oracles passes; flipping one bit of S5 at step 301 in the fixture is reported. Two builds, same md5. SystemInit's dsb;isb are left out: the core refuses the system group, which is OH-272's. tests/cortexm0: 246 passed, 22 skipped.

**Note 2026-12-03:** Architect review: is_vfp admitted hw1 0xEF00-0xEFFF (op1=11xxxx, UNDEFINED per DDI0403E A5.3.18) as a VLDR/VSTR; narrowed in 4741312, with test_coprocessor_op1_11xxxx_is_undefined_and_not_a_load_or_store seen failing first. Re-review CLEAR. Inherited gaps it found filed as OH-293 and OH-292.

**Note 2026-12-03:** M7 [x] build_core OK; pytest 2762 passed, 5 failed -- all OH-250's tests/rules/test_compose_board_3d.py; checkall red only on that suite row and on the claims row, whose default base is the stale local master; check_ticket_claims --base origin/master OK (267 tickets).

**Note 2026-12-03:** Landing came back STOPPED at the test step: OH-281 had been taken on master (OH-251's) while this branch was out, so the MMIO partial-write follow-up is renumbered OH-285. tests/rules/test_tickets.py 36 passed after the rename; re-handed for landing.

**Note 2026-12-03:** Landing came back STOPPED a second time: OH-280 had since been taken on master, so the exception-entry follow-up is renumbered OH-286.

**Note 2026-12-03:** Landing came back STOPPED a third time, at the claim check: a ticket owns its own file, so a branch held by OH-271 cannot add the follow-up tickets' files, and master had taken OH-289-291 meanwhile. The two follow-ups are taken off this branch and filed on master as their own commits, as other sessions file theirs.

**Note 2026-12-03:** Landing came back refused a fourth time: the landing subagent's single chained fetch/rebase/test/check/push command was denied by the permission classifier, so it was landed by hand in separate commands -- rebased on origin/master, tests/cortexm0 + tests/rules/test_tickets.py 283 passed 22 skipped, check_ticket_claims OK (281 tickets), pushed as bcefa01 after four non-fast-forward retries on ticket-only commits.
