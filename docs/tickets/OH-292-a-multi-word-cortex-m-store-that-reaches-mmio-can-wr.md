---
id: OH-292
title: A multi-word Cortex-M store that reaches MMIO can write some words and then
  fault
status: in-progress
priority: P3
created: '2026-12-03'
touches:
- core/cortexm0/cpu.cc
- core/cortexm0/cpu.h
- core/cortexm0/exec.cc
- core/cortexm0/thumb2.cc
- core/cortexm0/vfp.cc
- tests/cortexm0/test_multiword_store.py
---

Found in the OH-271 architect review; inherited, not introduced there. STM/PUSH (core/cortexm0/exec.cc, thumb2.cc) and VSTM/VPUSH (core/cortexm0/vfp.cc) check each word is accessible -- Cpu::is_mapped or in_range -- and then write word by word. A mapped word can still refuse the write: Cpu::mmio_write returns false for a stream whose enable register was never mapped (a board-description mistake it faults on deliberately) and wherever scs_write refuses. A store whose later word fails that way has already written the earlier ones -- and a stream write is a side effect, a byte appended to a UART -- before step returns MemoryFault, against step's contract that a non-Ok result leaves state untouched. Narrow: no correct board description reaches it today. Fix: ask each MMIO word whether it would accept the write before writing any, or document that MMIO side effects are exempt from the contract and say so in cpu.h. Test: a board with a stream whose gate is unmapped, an STM covering a RAM word then the stream, and the RAM word unchanged after the fault.

Claims: core/cortexm0/cpu.cc, cpu.h, exec.cc, thumb2.cc and vfp.cc (vfp.cc is OH-271's while it is in progress), tests/cortexm0/; take them when this starts.
