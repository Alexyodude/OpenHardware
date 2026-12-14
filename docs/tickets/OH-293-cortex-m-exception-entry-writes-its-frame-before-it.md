---
id: OH-293
title: Cortex-M exception entry writes its frame before it reads the vector, so a
  bad vector table changes memory
status: in-progress
priority: P3
created: '2026-12-03'
touches:
- core/cortexm0/exception.cc
- core/cortexm0/exec.cc
- tests/cortexm0/test_exceptions.py
- core/cortexm0/exception.h
- core/cortexm0/cpu.h
- tests/cortexm0/test_multiword_store.py
---

Found in the OH-271 architect review; inherited, not introduced there. EnterException (core/cortexm0/exception.cc) writes the eight stacked words -- and on a v7E-M core with FPCA set the S0-S15/FPSCR words -- and only then reads the handler address from vector_table + 4*number. If that read fails it returns false with SP and PC untouched but the frame already written below SP, so step's contract (a non-Ok result leaves state untouched) is broken in memory. The FP words have the same shape: a failure partway through them leaves the earlier ones written. Fix: read the vector, and check every frame word is writable, before writing any of them. Also ReturnFromException checks only EXC_RETURN[3:0] and bit 4; write_pc_or_return (core/cortexm0/exec.cc) requires only value >= 0xF0000000, so bits 27:5 are never required to be all ones and a handler branching to 0xF000_0009 unstacks a frame as if it were 0xFFFF_FFF9. A test for each: an unmapped vector table entry leaves the stack bytes unchanged; an EXC_RETURN with a cleared high bit is refused.

Claims: core/cortexm0/exception.cc (OH-271's while it is in progress), core/cortexm0/exec.cc and tests/cortexm0/test_exceptions.py; take them when this starts.
