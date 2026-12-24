---
id: OH-448
title: The AVR core maps a timer or USART at an address outside its data space
status: open
priority: P3
created: '2026-12-24'
---

Found by the review of OH-435. In core/avr/abi.py, map_timer and map_usart pass their addresses to ctypes as c_uint16, which keeps the low 16 bits before core/avr/cpu.cc checks them. Measured 2026-12-24: map_timer(counter=0x10046, ...) and map_usart(data=0x100C6, ...) are both accepted, and map 0x46 and 0xC6. OH-435 fixed the same thing in map_port and drive_port by checking in Python first. Second, by reading only: Cpu::configure drops the mapped ports but not the timer or the USART, whose addresses index data_ without a further check, so configuring a smaller data space after map_timer would read and write past its end. No board does either today. Done when both calls raise AbiError for an address outside the data space, and configure forgets the timer and the USART, each with a test in tests/avr. Files it needs: core/avr/abi.py, core/avr/cpu.cc and a test under tests/avr.
