---
id: OH-365
title: Armv6-M decodes no MRS, MSR, DMB, DSB or ISB, so CMSIS barriers and FreeRTOS
  ARM_CM0 stop
status: in-progress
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

1. [ ] Under V6M, MRS and MSR of every SYSm Armv6-M allocates (APSR group 0-3 and 5-7, MSP, PSP, PRIMASK, CONTROL) execute, and BASEPRI, BASEPRI_MAX, FAULTMASK and an unallocated SYSm are refused -- tests in tests/cortexm0/test_special_registers_v6m.py that fail on origin/master's core and pass on this one.
2. [ ] DMB, DSB and ISB retire under V6M, and the Armv7-M-only wide forms beside them (NOP.W and the hints, CLREX) stay refused there -- tests as in (1).
3. [ ] Under V6M an exception taken from the process stack stacks on PSP and returns through EXC_RETURN 0xFFFFFFFD, as under V7EM -- a test as in (1).
4. [ ] rp2040js's answers for the same forms are recorded in the test file and re-derived by tools/gen_armv6m_system.mjs wherever a built rp2040js exists; the re-derive test passes with RP2040JS_ROOT set.
5. [ ] python tools/checkall.py and bare pytest pass in this worktree.
