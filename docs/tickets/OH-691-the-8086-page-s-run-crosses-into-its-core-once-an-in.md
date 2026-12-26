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
- tests/webui/test_emulator.py
- tools/build_site.py
---

Found by OH-681, which did this for the AVR and Cortex-M cores and holds the same for RISC-V. `Session.run` in webui/emulator.py calls `self.step()` once an instruction, and each is a Python method and a ctypes call into core/i8086.

Measured on 2026-12-26, on Linux with CPython, in processor time: `Session.run` took 1,019 ns an instruction, and a loop in C over the same `i8086_step` took 27 ns. Both are medians of 15 turns of 20,000 instructions of `inc ax` and a jump back.

The likely fix is what OH-681 put in core/avr/abi.{h,cc,py}: `i8086_run(cpu, limit, volatile uint32_t* retired)`, and `Cpu.run(limit)` in Python, which returns how many it took and what stopped it. What `Session.step` does around each instruction has to be kept: a halt, a gap in the core and a host fault each stop the run where stepping stops it, with the same status, detail and count.

core/i8086/abi.cc and core/i8086/abi.py are claimed by OH-8, so only webui/emulator.py is claimed here. Whoever takes this should ask for those two files, and core/i8086/abi.h, first.

Done when a run of the 8086 page crosses into its core once and not once an instruction, a test runs the same programs both ways, to a halt, a gap and a host fault as well, and finds the same registers, memory and count, and the time an instruction is written here before and after.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-26:** Plan. OH-8 still holds core/i8086/abi.{h,cc,py}, so they are left alone. `i8086_run` goes in a file of its own, core/i8086/run.cc, as a loop over the public `i8086_step`, and its Python half in core/i8086/run.py. Neither needs anything private to abi.cc. If OH-8 or a later ticket wants them in the abi files, moving them there is a cut and paste.

**Note 2026-12-26:** Done. `Session.run` and `Session.step` now share one method, which calls `core.i8086.run.run`, so a budget is one call into the core. On this machine, Linux and CPython, the median of 15 turns of `Session.run(20000)` over `inc ax` and a jump back, in processor time, three runs of each:

| | ns an instruction |
|---|---|
| before | 1,061, 1,066, 1,053 |
| after | 28, 25, 22 |

In the page Pages publishes, with both builds' cores compiled to WebAssembly by the pinned Emscripten and run in Chromium, `/api/run` for 20,000 steps took 49 to 56 ms before and about 1 ms after (medians of 15, wall time, two runs of each).

`Session()` now refuses a library built before core/i8086/run.cc, and says to run tools/build_core.py. `abi.load` cannot tell, because the ABI version it checks is abi.h's and that did not change. Whoever pulls this has to rebuild the cores.

The tests were checked by breaking the code: the old webui/emulator.py fails the test that counts the calls, and each of 15 small faults put into run.cc, run.py and `Session` fails at least one test.

**Note 2026-12-26:** Reviewed twice by one architect agent. It rejected the change once: at an opcode the core has not got, a host fault in the decoder that words the message left `run` as an exception, and the steps before it went uncounted. `run` now returns that fault as well, with a test that failed before. The second review approved. The approval could not be recorded in ralph's own state, as on earlier tickets, so it is kept here.

## Milestones

- [x] The core exports `i8086_run`, which stops at a halt or a gap and writes its count after every step: tests/i8086/test_run.py watches the count from another thread.
- [x] The same programs stepped and run, in chunks of 1, 7 and the whole, leave the same registers, memory, count and answer, to a halt and to a gap as well: tests/i8086/test_run.py.
- [x] A host fault in a run is told as a step tells it, with the steps before it counted: tests/i8086/test_run.py and tests/webui/test_host_fault.py.
- [x] `Session.run` crosses into the core once for a whole budget, and a test that counts the calls fails on the old code.
- [x] The time an instruction before and after is written here, measured the same way on one machine.
