---
id: OH-312
title: AIRCR is not mapped, so priority grouping, VECTKEY writes and SYSRESETREQ are
  missing
status: in-progress
priority: P2
created: '2026-12-03'
touches:
- tests/cortexm0/test_aircr*
- core/cortexm0/cpu.h
- core/cortexm0/cpu.cc
- core/cortexm0/exception.cc
---

Found 2026-12-03 under OH-310. The core maps no AIRCR (0xE000ED0C), so an access to it is a fault, and OH-310 took priority grouping as all-preemption (PRIGROUP 0) rather than model it. FreeRTOS's Cortex-M4 port reads AIRCR in xPortStartScheduler under configASSERT to check PRIGROUP, and CMSIS's NVIC_SetPriorityGrouping and NVIC_SystemReset write it with VECTKEY 0x05FA. Done when AIRCR reads VECTKEYSTAT 0xFA05, ENDIANNESS 0 and PRIGROUP, ignores a write without VECTKEY, and PRIGROUP splits each priority into group and subpriority so only the group pre-empts (DDI0403E B1.5.4, B3.2.6), held by a hand test; SYSRESETREQ is reported, not acted on, unless a board asks for it. Its fix also needs core/cortexm0/cpu.h, cpu.cc and exception.cc, which OH-310 claims; take them with tickets set --touch once OH-310 is done.

**Note 2026-12-03:** Blocked on OH-310. OH-310 (in-progress, taken 2026-12-03 07:42 in 7223956, no code on origin/master yet) claims core/cortexm0/cpu.h, cpu.cc and exception.cc. AIRCR has to be mapped where ICSR, VTOR and SHPR2/3 are (cpu.h kScb* and the system-space access in cpu.cc). PRIGROUP's group/subpriority split goes in the preemption check that OH-310 is writing in exception.cc. Claiming those files here would break rules/ticket-claims.md section 2, and a test of the split cannot pass before OH-310's NVIC exists. So nothing was edited. Resume with tickets set OH-312 --touch on those three files once OH-310 is done.

**Note 2026-12-03:** Reopened by MOI's blocked sweep: what it waited on holds: OH-310 is done.
