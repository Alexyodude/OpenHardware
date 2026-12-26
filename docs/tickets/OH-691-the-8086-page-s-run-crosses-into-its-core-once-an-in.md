---
id: OH-691
title: The 8086 page's run crosses into its core once an instruction
status: in-progress
priority: P2
owner: worker/oh-691
created: '2026-12-26'
touches:
- webui/emulator.py
- core/i8086/run.cc
- core/i8086/run.py
- core/i8086/CMakeLists.txt
- tests/i8086/test_run.py
- tests/webui/test_host_fault.py
- tests/webui/test_emulator_session.py
---

Found by OH-681, which did this for the AVR and Cortex-M cores and holds the same for RISC-V. `Session.run` in webui/emulator.py calls `self.step()` once an instruction, and each is a Python method and a ctypes call into core/i8086.

Measured on 2026-12-26, on Linux with CPython, in processor time: `Session.run` took 1,019 ns an instruction, and a loop in C over the same `i8086_step` took 27 ns. Both are medians of 15 turns of 20,000 instructions of `inc ax` and a jump back.

The likely fix is what OH-681 put in core/avr/abi.{h,cc,py}: `i8086_run(cpu, limit, volatile uint32_t* retired)`, and `Cpu.run(limit)` in Python, which returns how many it took and what stopped it. What `Session.step` does around each instruction has to be kept: a halt, a gap in the core and a host fault each stop the run where stepping stops it, with the same status, detail and count.

core/i8086/abi.cc and core/i8086/abi.py are claimed by OH-8, so only webui/emulator.py is claimed here. Whoever takes this should ask for those two files, and core/i8086/abi.h, first.

Done when a run of the 8086 page crosses into its core once and not once an instruction, a test runs the same programs both ways, to a halt, a gap and a host fault as well, and finds the same registers, memory and count, and the time an instruction is written here before and after.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-26:** Plan. OH-8 still holds core/i8086/abi.{h,cc,py}, so they are left alone. `i8086_run` goes in a file of its own, core/i8086/run.cc, as a loop over the public `i8086_step`, and its Python half in core/i8086/run.py. Neither needs anything private to abi.cc. If OH-8 or a later ticket wants them in the abi files, moving them there is a cut and paste.

## Milestones

- [ ] The core exports `i8086_run`, which stops at a halt or a gap and writes its count after every step: tests/i8086/test_run.py watches the count from another thread.
- [ ] The same programs stepped and run, in chunks of 1, 7 and the whole, leave the same registers, memory, count and answer, to a halt and to a gap as well: tests/i8086/test_run.py.
- [ ] A host fault in a run is told as a step tells it, with the steps before it counted: tests/i8086/test_run.py and tests/webui/test_host_fault.py.
- [ ] `Session.run` crosses into the core once for a whole budget, and a test that counts the calls fails on the old code.
- [ ] The time an instruction before and after is written here, measured the same way on one machine.
