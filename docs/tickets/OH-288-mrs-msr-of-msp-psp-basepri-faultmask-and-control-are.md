---
id: OH-288
title: 'MRS/MSR of MSP, PSP, BASEPRI, FAULTMASK and CONTROL are refused: one stack
  pointer and no execution priority'
status: open
priority: P2
created: '2026-12-03'
---

Found 2026-12-03 under OH-272, which vectored MRS/MSR of the xPSR views and PRIMASK and refused the rest (m4_oracle.REFUSED; test_what_the_interpreter_refuses_it_refuses_untouched holds mrs msp, mrs basepri and msr control). MSP, PSP, BASEPRI, BASEPRI_MAX, FAULTMASK and CONTROL need what OH-67 deliberately left out: a banked stack pointer (CONTROL.SPSEL, PSP, EXC_RETURN to thread mode on the process stack) and an execution priority beyond PRIMASK (BASEPRI masks by priority, FAULTMASK raises it to -1), which needs per-exception priorities. FreeRTOS's Cortex-M4 port reaches every one of them (vPortSVCHandler and xPortPendSVHandler switch PSP; portRAISE_PRIORITY uses BASEPRI), so no RTOS image runs on the M4 core until this is done. Needs core/cortexm0/thumb2.cc, cpu.h, cpu.cc, exception.cc, tools/m4_oracle.py and tests/cortexm0/test_thumb2_exec.py, which OH-272 holds until it lands, so none is in touches; claim them when taking this. Done when each register is read and written as B5.2.2/B5.2.3 give, exception entry and return honour SPSEL and the priority masks, and each is held to an oracle or to a hand test where the oracles cannot run it.

**Note 2026-12-20:** Skipped in a batch run: bigger than a P3 (a banked stack pointer, SPSEL, EXC_RETURN handling and execution priority across cpu, exception and the oracle), and it needs tools/m4_oracle.py, which OH-297 claims. Wants its own plan before anyone takes it.
