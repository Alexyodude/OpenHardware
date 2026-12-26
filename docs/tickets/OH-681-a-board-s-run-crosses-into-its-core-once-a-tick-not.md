---
id: OH-681
title: A board's run crosses into its core once a tick, not once an instruction
status: in-progress
priority: P1
owner: worker/oh-681
created: '2026-12-26'
touches:
- core/avr/abi.h
- core/avr/abi.cc
- core/avr/abi.py
- core/cortexm0/abi.h
- core/cortexm0/abi.cc
- core/cortexm0/abi.py
- tests/avr/test_run.py
- tests/cortexm0/test_run.py
- tests/avr/test_ports.py
---

Found by OH-680's timing. Running an Uno from the page, the slowest stage is "step the core", the stretch of `BoardSession.run` in webui/api.py that steps the core 200,000 times a tick. On the built site it was 4.91 s of 6.31 s recorded, median 113 ms a tick and p95 269 ms, of a tick whose median was 116 ms. On the local server it was 3.20 s, median 119 ms and p95 182 ms. The machine was busy with other work, so the times are long; the shares are what to read.

Most of that is not the core. `run` calls `self.cpu.step()` once for each instruction, and each is a Python method and a ctypes call into the library. On the same loaded Uno, 200,000 steps took a median of 76.6 ms that way and 8.6 ms from a loop in C over the same `avr_step`, 15 turns each, in processor time and not wall time. So about nine tenths of the stage is Python going back and forth. That was measured on Linux with CPython; the built site runs the same loop in Pyodide, where the split was not measured.

The likely fix is one more function in each core's ABI: step up to N instructions, stop where `step` would have refused, and say how many retired and why it stopped. What it must keep:

- `run` stops at the first instruction refused, leaves the machine as `step` does, and reports the same status and sentence.
- An instruction that rang a refused doorbell retired, and counts (`error.retired`).
- A host fault is still told as `HostFault`, and how many had retired by then is still known.
- `self.retired` is the clock `inputs` is stamped with, so the count must be exact and the results the same to the bit.
- The cores built to WebAssembly export it too.

The files are webui/api.py, and abi.h, abi.cc and abi.py in core/avr, core/cortexm0 and core/riscv32. Other open tickets claim some of them, so none is claimed here. webui/emulator.py has the same loop for the 8086 (`Session.run`), and was not measured.

Done when a board's run crosses into its core once a tick and not once an instruction; a test runs the same images both ways, to a fault as well, and finds the same registers, memory and count; and a recording made with tools/record_latency.py before and after is written here.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-26:** `tools/tickets.py owner` says OH-161 holds webui/api.py and core/riscv32/**, so neither is touched here. The AVR and Cortex-M cores gain the function first. The RISC-V half and `BoardSession.run` are written and tested on a branch, and wait for OH-161's files.

## Milestones

- [ ] The AVR core runs up to N instructions in one call, and tests/avr/test_run.py finds the same registers, memory, count and refusal as one step at a time, to a fault as well.
- [ ] The Cortex-M core does the same, in tests/cortexm0/test_run.py.
- [ ] A host fault part-way through a run is told as `HostFault` with the exact count retired, on both cores.
- [ ] The RISC-V core does the same, and a doorbell rung in a run is answered as `step` answers it, a refused one counting as retired.
- [ ] `BoardSession.run` crosses into the core once a tick, shown by a test that counts the calls.
- [ ] The WebAssembly cores export the new function, and the built site runs a board through it.
- [ ] A recording by tools/record_latency.py before and after is in this ticket.
