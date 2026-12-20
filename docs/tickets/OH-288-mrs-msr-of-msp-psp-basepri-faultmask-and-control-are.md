---
id: OH-288
title: 'MRS/MSR of MSP, PSP, BASEPRI, FAULTMASK and CONTROL are refused: one stack
  pointer and no execution priority'
status: in-progress
priority: P2
created: '2026-12-03'
touches:
- core/cortexm0/thumb2.cc
- core/cortexm0/cpu.h
- core/cortexm0/cpu.cc
- core/cortexm0/exception.cc
- core/cortexm0/exception.h
- core/cortexm0/exec.cc
- tests/cortexm0/test_special_registers.py
- tests/cortexm0/test_thumb2_exec.py
---

Found 2026-12-03 under OH-272, which vectored MRS/MSR of the xPSR views and PRIMASK and refused the rest (m4_oracle.REFUSED; test_what_the_interpreter_refuses_it_refuses_untouched holds mrs msp, mrs basepri and msr control). MSP, PSP, BASEPRI, BASEPRI_MAX, FAULTMASK and CONTROL need what OH-67 deliberately left out: a banked stack pointer (CONTROL.SPSEL, PSP, EXC_RETURN to thread mode on the process stack) and an execution priority beyond PRIMASK (BASEPRI masks by priority, FAULTMASK raises it to -1), which needs per-exception priorities. FreeRTOS's Cortex-M4 port reaches every one of them (vPortSVCHandler and xPortPendSVHandler switch PSP; portRAISE_PRIORITY uses BASEPRI), so no RTOS image runs on the M4 core until this is done. Needs core/cortexm0/thumb2.cc, cpu.h, cpu.cc, exception.cc, tools/m4_oracle.py and tests/cortexm0/test_thumb2_exec.py, which OH-272 holds until it lands, so none is in touches; claim them when taking this. Done when each register is read and written as B5.2.2/B5.2.3 give, exception entry and return honour SPSEL and the priority masks, and each is held to an oracle or to a hand test where the oracles cannot run it.

**Note 2026-12-20:** Skipped in a batch run: bigger than a P3 (a banked stack pointer, SPSEL, EXC_RETURN handling and execution priority across cpu, exception and the oracle), and it needs tools/m4_oracle.py, which OH-297 claims. Wants its own plan before anyone takes it.

**Note 2026-12-20:** Taken. Milestones, each proven by a named check: (1) MRS/MSR of MSP, PSP, BASEPRI, BASEPRI_MAX, FAULTMASK and CONTROL read and write as B5.2.2/B5.2.3 give -- held by tests/cortexm0/test_special_registers.py, which fails on master; (2) exception entry from Thread mode on the process stack stacks on PSP and leaves 0xFFFFFFFD/0xFFFFFFED in LR, and return through them unstacks from PSP and sets SPSEL -- hand test in the same file; (3) BASEPRI and FAULTMASK raise the execution priority (B1.5.4, grouped by PRIGROUP), FAULTMASK clears on exception return, CPSID/CPSIE f under Armv7E-M -- hand tests; (4) a two-task PendSV context switch in FreeRTOS's own shape (MSR PSP, BASEPRI, EXC_RETURN 0xFFFFFFFD) runs both tasks -- hand test; (5) pytest tests/cortexm0 and python tools/checkall.py pass. Oracles (unicorn, icicle) are not installed here and tools/m4_oracle.py is OH-297's, so vectoring these against both oracles and dropping them from m4_oracle.REFUSED is a follow-up ticket.

**Note 2026-12-20:** tests/cortexm0/test_thumb2_exec.py dropped from touches: OH-287 claimed it first (ede1184), and two claims turned the rules CI's check_ticket_claims red (MOI-2404). The file waits for OH-287 to land. Its test_what_the_interpreter_refuses_it_refuses_untouched holds mrs r0, msp, mrs r0, basepri and msr control, r0 as refused, and this ticket makes all three run, so this ticket cannot land until OH-287 has landed and the file can be claimed here to swap those three for forms that stay refused (an nPRIV-setting msr control, an unallocated SYSm).
