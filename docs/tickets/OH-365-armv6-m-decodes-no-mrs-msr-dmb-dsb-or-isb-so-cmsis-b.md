---
id: OH-365
title: Armv6-M decodes no MRS, MSR, DMB, DSB or ISB, so CMSIS barriers and FreeRTOS
  ARM_CM0 stop
status: done
priority: P2
owner: session/oh-365
created: '2026-12-20'
touches:
- core/cortexm0/exec.cc
- core/cortexm0/exception.cc
- core/cortexm0/thumb2.cc
- core/cortexm0/thumb2.h
- core/cortexm0/cpu.h
- core/cortexm0/exception.h
- tests/cortexm0/test_special_registers_v6m.py
- tools/gen_armv6m_system.mjs
---

Found 2026-12-20 under OH-288. Armv6-M (ARM DDI0419, A6.7) has six 32-bit instructions: BL, MRS, MSR, DMB, DSB and ISB. This core's Armv6-M path in core/cortexm0/exec.cc decodes only BL, and its comment at 'Format 19' calls BL 'the one 32-bit instruction Armv6-M has'. So an M0/M0+ image that calls __DSB(), __ISB(), __get_PRIMASK() or __set_MSP() -- CMSIS, the Pico SDK, FreeRTOS's ARM_CM0 port, which switches tasks with MRS/MSR PSP -- is refused at that instruction. Done when each of the five decodes under V6M with Armv6-M's SYSm set (APSR group, IPSR, EPSR, MSP, PSP, PRIMASK, CONTROL; no BASEPRI or FAULTMASK), a return to the process stack (EXC_RETURN 0xFFFFFFFD) is accepted under V6M as it is under V7EM, and each is held against rp2040js where it runs them and by hand where it does not. core/cortexm0/exec.cc and exception.cc are claimed by OH-288 until it lands and so are named here rather than in touches.

## Milestones

1. [x] Under V6M, MRS and MSR of every SYSm Armv6-M allocates (APSR group 0-3 and 5-7, MSP, PSP, PRIMASK, CONTROL) execute, and BASEPRI, BASEPRI_MAX, FAULTMASK and an unallocated SYSm are refused -- tests in tests/cortexm0/test_special_registers_v6m.py that fail on origin/master's core and pass on this one.
2. [x] DMB, DSB and ISB retire under V6M, and the Armv7-M-only wide forms beside them (NOP.W and the hints, CLREX) stay refused there -- tests as in (1).
3. [x] Under V6M an exception taken from the process stack stacks on PSP and returns through EXC_RETURN 0xFFFFFFFD, as under V7EM -- a test as in (1).
4. [x] rp2040js's answers for the same forms are recorded in the test file and re-derived by tools/gen_armv6m_system.mjs wherever a built rp2040js exists; the re-derive test passes with RP2040JS_ROOT set.
5. [x] python tools/checkall.py and bare pytest pass in this worktree.

## Notes

- 2026-12-20: Milestones 1-4 checked. Milestone 5: `tools/checkall.py` passed with all 12 checks (3 skipped for lack of a PICSimLab source tree), bare pytest included. `tests/cortexm0/test_special_registers_v6m.py` was copied into a scratch worktree at origin/master: 6 of its 7 tests fail there, and the seventh is the re-derive test, which checks the oracle only. All 7 pass here. With every core change except `exception.cc`'s, the two process-stack tests still fail, so each part of the fix is held by a test. The re-derive test passed against rp2040js (`RP2040JS_ROOT` pointed at a built clone), and `tools/gen_armv6m_system.mjs` exits 3 with SKIPPED when no rp2040js is found.
- Held by hand because rp2040js disagrees with DDI0419 here:
  - It reads the T bit into xPSR and EPSR. It does not implement IAPSR, EAPSR or IEPSR.
  - Its `MSR xPSR` writes IPSR.
  - It models nPRIV, which this core refuses, as it does under V7EM.
  - It accepts SYSm values Armv6-M does not allocate.
  The harness's header lists all four.
- `MSR APSR` under V6M drops Q with no code change: `Cpu::set_apsr` already masks to the profile's bits (`apsr_bits`).
- Found and filed rather than fixed:
  - `core/cortexm0/disasm.py` renders all five of these as `.short` with width 2 under V6M.
  - `exec.cc`'s BL test accepts op2 = 1x0 (BLX immediate), which Armv6-M leaves undefined.

**Note 2026-12-20:** Landed on master as 3b648e29485c1f021de6b64e86e554b37e38998a.

**Note 2026-12-20:** MOI's spec review: passed; no item is unmet in what landed (1 commit; 4 met, 0 unmet, 2 unverified).

- MET: MRS/MSR of every Armv6-M SYSm executes under V6M; BASEPRI, BASEPRI_MAX, FAULTMASK and unallocated SYSm are refused, with tests (`thumb2.cc` adds `execute_system_v6m` and the profile-aware `allocated()` check, `exec.cc` routes to it, and `test_special_registers_v6m.py` tests execution and refusal (test runs are not shown by the)
- MET: DMB, DSB and ISB retire under V6M while NOP.W, the hints and CLREX stay refused, with tests (`execute_system_v6m` admits only barrier options 4–6 besides MRS/MSR, and the new test file runs the barriers and checks that NOP.W and CLREX are refused)
- MET: A V6M exception from the process stack stacks on PSP and returns through EXC_RETURN 0xFFFFFFFD, with a test (`exception.cc` removes the refusal of process-stack returns without FP, and the `psp_svc` case and `test_an_exception_from_the_process_stack_stacks_there` cover it)
- MET: Each form is held against rp2040js where it runs them and by hand where it does not (`test_special_registers_v6m.py` has `ORACLE` comparisons and separate DDI0419 hand-checked tests, and `tools/gen_armv6m_system.mjs` supplies the oracle cases)
- UNVERIFIED: rp2040js answers are recorded and re-derived by the tool, and the re-derive test passes with `RP2040JS_ROOT` set (The recorded answers, the tool and the re-derive test are in the diff, but showing that it passes needs a run against a built rp2040js)
- UNVERIFIED: `python tools/checkall.py` and bare `pytest` pass in the worktree (Needs the output of both commands run on commit 3b648e2)
