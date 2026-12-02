---
id: OH-310
title: The Cortex-M core takes SVCall, PendSV and external interrupts through an NVIC
status: in-progress
priority: P2
created: '2026-12-03'
touches:
- core/cortexm0/exception.h
- core/cortexm0/exception.cc
- core/cortexm0/cpu.h
- core/cortexm0/cpu.cc
- core/cortexm0/exec.cc
- core/cortexm0/abi.py
- core/cortexm0/abi.cc
- tests/cortexm0/test_nvic*
---

Found 2026-12-03 under OH-279. OH-67 deliberately left out the NVIC, external interrupts, PendSV and SVCall (exception.h says so; SVC answers Unimplemented in exec.cc). Seeed's nRF52 Arduino core runs every sketch inside FreeRTOS: vTaskStartScheduler issues SVC to start the first task, every context switch is a PendSV, and its tick is RTC1's interrupt (IRQ 17) through NVIC ISER/ICER/ISPR/IPR, with VTOR and SHPR2/SHPR3 on Armv7-M. Done when: a test image pends an external IRQ and a PendSV and issues SVC, and each handler runs in priority order, against the Armv7-M ARM (DDI0403E) B1.5 and B3.4 as the oracle. Needs OH-288 for MSP/PSP and CONTROL, since FreeRTOS tasks run on the process stack. Blocks OH-279.
