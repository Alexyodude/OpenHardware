---
id: OH-369
title: Armv6-M executes BLX immediate (op2 1x0) as BL
status: open
priority: P2
created: '2026-12-20'
touches:
- core/cortexm0/exec.cc
---

execute_wide in core/cortexm0/exec.cc takes any second halfword with bits [15:14] = 11 as BL. That includes op2 = 1x0 -- hw2 0xC000-0xC7FF and 0xE000-0xE7FF, BLX (immediate) in Armv7 and UNDEFINED on Armv6-M (DDI0419 A5.3, BL is op2 = 1x1) -- so under V6M an encoding that should raise HardFault branches and writes LR instead. The test is `(second & 0xD000) == 0xD000`; whatever is left goes to execute_system_v6m, which already refuses it. Needs a test that BLX-immediate under V6M is refused with state unchanged, and that every BL still decodes. Found while doing OH-365, which claims exec.cc until it lands.
