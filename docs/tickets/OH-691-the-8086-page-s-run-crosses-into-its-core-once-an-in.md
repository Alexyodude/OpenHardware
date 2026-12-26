---
id: OH-691
title: The 8086 page's run crosses into its core once an instruction
status: open
priority: P2
created: '2026-12-26'
touches:
- webui/emulator.py
---

Found by OH-681, which did this for the AVR and Cortex-M cores and holds the same for RISC-V. `Session.run` in webui/emulator.py calls `self.step()` once an instruction, and each is a Python method and a ctypes call into core/i8086.

Measured on 2026-12-26, on Linux with CPython, in processor time: `Session.run` took 1,019 ns an instruction, and a loop in C over the same `i8086_step` took 27 ns. Both are medians of 15 turns of 20,000 instructions of `inc ax` and a jump back.

The likely fix is what OH-681 put in core/avr/abi.{h,cc,py}: `i8086_run(cpu, limit, volatile uint32_t* retired)`, and `Cpu.run(limit)` in Python, which returns how many it took and what stopped it. What `Session.step` does around each instruction has to be kept: a halt, a gap in the core and a host fault each stop the run where stepping stops it, with the same status, detail and count.

core/i8086/abi.cc and core/i8086/abi.py are claimed by OH-8, so only webui/emulator.py is claimed here. Whoever takes this should ask for those two files, and core/i8086/abi.h, first.

Done when a run of the 8086 page crosses into its core once and not once an instruction, a test runs the same programs both ways, to a halt, a gap and a host fault as well, and finds the same registers, memory and count, and the time an instruction is written here before and after.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
