---
id: OH-312
title: AIRCR is not mapped, so priority grouping, VECTKEY writes and SYSRESETREQ are
  missing
status: open
priority: P2
created: '2026-12-03'
touches:
- tests/cortexm0/test_aircr*
---

Found 2026-12-03 under OH-310. The core maps no AIRCR (0xE000ED0C), so an access to it is a fault, and OH-310 took priority grouping as all-preemption (PRIGROUP 0) rather than model it. FreeRTOS's Cortex-M4 port reads AIRCR in xPortStartScheduler under configASSERT to check PRIGROUP, and CMSIS's NVIC_SetPriorityGrouping and NVIC_SystemReset write it with VECTKEY 0x05FA. Done when AIRCR reads VECTKEYSTAT 0xFA05, ENDIANNESS 0 and PRIGROUP, ignores a write without VECTKEY, and PRIGROUP splits each priority into group and subpriority so only the group pre-empts (DDI0403E B1.5.4, B3.2.6), held by a hand test; SYSRESETREQ is reported, not acted on, unless a board asks for it. Its fix also needs core/cortexm0/cpu.h, cpu.cc and exception.cc, which OH-310 claims; take them with tickets set --touch once OH-310 is done.
