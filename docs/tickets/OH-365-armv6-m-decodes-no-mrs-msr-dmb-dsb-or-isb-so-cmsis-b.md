---
id: OH-365
title: Armv6-M decodes no MRS, MSR, DMB, DSB or ISB, so CMSIS barriers and FreeRTOS
  ARM_CM0 stop
status: open
priority: P2
created: '2026-12-20'
---

Found 2026-12-20 under OH-288. Armv6-M (ARM DDI0419, A6.7) has six 32-bit instructions: BL, MRS, MSR, DMB, DSB and ISB. This core's Armv6-M path in core/cortexm0/exec.cc decodes only BL, and its comment at 'Format 19' calls BL 'the one 32-bit instruction Armv6-M has'. So an M0/M0+ image that calls __DSB(), __ISB(), __get_PRIMASK() or __set_MSP() -- CMSIS, the Pico SDK, FreeRTOS's ARM_CM0 port, which switches tasks with MRS/MSR PSP -- is refused at that instruction. Done when each of the five decodes under V6M with Armv6-M's SYSm set (APSR group, IPSR, EPSR, MSP, PSP, PRIMASK, CONTROL; no BASEPRI or FAULTMASK), a return to the process stack (EXC_RETURN 0xFFFFFFFD) is accepted under V6M as it is under V7EM, and each is held against rp2040js where it runs them and by hand where it does not. core/cortexm0/exec.cc and exception.cc are claimed by OH-288 until it lands and so are named here rather than in touches.
