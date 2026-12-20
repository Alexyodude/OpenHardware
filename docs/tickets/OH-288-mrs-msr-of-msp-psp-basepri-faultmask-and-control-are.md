---
id: OH-288
title: 'MRS/MSR of MSP, PSP, BASEPRI, FAULTMASK and CONTROL are refused: one stack
  pointer and no execution priority'
status: done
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

**Note 2026-12-20:** test_thumb2_exec.py claimed again now that OH-287 has landed (c3fee57). Its refused list loses mrs r0, msp, mrs r0, basepri and msr control, r0 and gains msr SYSm 4, r0; an nPRIV msr control was not used, since run_one zeroes r0 and the write then runs. Following OH-287's note, the twelve mrs/msr keys of m4_oracle.REFUSED go in NO_LONGER_REFUSED, which asserts each one runs. Taking them out of REFUSED is OH-364's job, since tools/m4_oracle.py is OH-297's.

**Note 2026-12-20:** Decisions. MSR MSP/PSP writes the value whole: the low two bits are kept, as the rest of this core and Unicorn keep them, and B5.2.3's word-alignment is UNPREDICTABLE to violate rather than masked. MSR FAULTMASK writes bit 0 whatever the execution priority is. B5.2.3 guards the write with ExecutionPriority() > -1, and the only -1 this core has is FAULTMASK's own, where setting it again changes nothing. Read literally, the guard would also ignore a clear while FAULTMASK is set; this core clears it, as CPSIE f does, and test_msr_faultmask_clears_it_while_it_is_set holds that. CONTROL.nPRIV stays unmodelled: an MSR that would set it is refused untouched, and every image runs privileged. R13 is always the active stack, and the other one is banked in SystemControl so that clear_registers puts Thread mode back on MSP. Leaving Armv7E-M clears PRIGROUP, BASEPRI, FAULTMASK and SPSEL.

**Note 2026-12-20:** Milestones (1)-(4) ticked. tests/cortexm0/test_special_registers.py has 19 tests: 17 fail on the pre-OH-288 core and the 2 refusal guards pass on it; all 19 pass now. pytest tests/cortexm0 shows 393 passed and 11 skipped. Follow-ups: OH-364 (an oracle for these forms, and their removal from REFUSED), OH-365 (Armv6-M decodes no MRS/MSR/DMB/DSB/ISB), OH-366 (the host ABI cannot see MSP, PSP, BASEPRI, FAULTMASK or SPSEL) and OH-367 (clear_registers leaves FPCA set). For OH-279: webui/boards/nrf52840.py says the vendor Blink's FreeRTOS scheduler needs "the process stack", and it now has one; RTC1 is still missing.

**Note 2026-12-20:** Checked by hand against Unicorn 2.1.4 (cortex-m4) with a scratch script that runs MSR then MRS, not a committed vector. They agree on these:
- MSP and PSP are written whole, with the low bits kept.
- BASEPRI_MAX only raises the priority, or sets it from zero.
- MRS BASEPRI_MAX reads BASEPRI.
- FAULTMASK takes bit 0, and MSR FAULTMASK, 0 clears it while it is set.
- CONTROL.SPSEL moves R13 to PSP and leaves MSP banked.
- CONTROL.FPCA is written.

They differ in two places, both chosen:
- Unicorn implements all eight BASEPRI bits (0x1FF reads 0xFF, and 0x41 reads 0x41). This core keeps only the bits its own NVIC priority fields keep, so a BASEPRI_MAX of 0x1F against 0x20 is a write of 0 here and is ignored. The width is IMPLEMENTATION DEFINED, and a vector would have to pin it.
- Unicorn sets CONTROL.nPRIV. This core refuses that write, because it has no unprivileged mode.

**Note 2026-12-20:** Reviewed by an architect agent (opus): approved, no defects in banking, EXC_RETURN or priority. It found that clear_registers reset the bank while R13 still held PSP, so the process stack's value survived as the main one. clear_registers now swaps R13 back to MSP first, and test_clear_registers_puts_thread_mode_back_on_the_main_stack fails without that change. Two tests were added: test_msr_writes_a_stack_pointer_whole and test_a_lazy_fp_frame_on_the_process_stack_is_filled_there. The comments in cpu.h and exception.h now give the execution priority with FAULTMASK and grouped BASEPRI. The stale CONTROL comments in core/abi.cc and abi.h are OH-366's.

**Note 2026-12-20:** A second architect pass (opus) found the core correct and rejected on one gap: the return through 0xFFFFFFFD was not followed by an MRS MSP in Thread mode. test_an_exception_from_the_process_stack_stacks_there_and_returns_to_it now reads it and expects the handler's MSP. test_basepri_holds_off_what_it_does_not_outrank also runs SysTick at 0x40 under BASEPRI 0x40 and 0x80, to_process_stack lost two parameters it ignored, and NO_LONGER_REFUSED's comment names OH-364 beside OH-363. The test and pass counts in the earlier notes are as they were then; run pytest for today's.

**Note 2026-12-20:** Landing came back once: the code landed at 0e932b7, then the push of OH-364's ticket file was refused because the landing agent chained it behind a piped pytest, whose exit status the pipe hid. A second agent pushed it, and the three ticket files after it, each as its own command after its claims check and tests had passed.
