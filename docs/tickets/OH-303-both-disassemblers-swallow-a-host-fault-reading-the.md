---
id: OH-303
title: Both disassemblers swallow a host fault reading the image and show it as the
  end of a region
status: in-progress
priority: P2
created: '2026-12-03'
touches:
- tests/webui/test_disasm_host_fault.py
---

core/cortexm0/disasm.py (~1331, ~1335) and core/riscv32/disasm.py (~520, ~529) wrap cpu.read_block in except Exception: break, meaning a read off the end of a region. That also catches the OSError ctypes raises for a fault on the host inside the core's read, and the binding's HostFault, so a core that broke while being read shows a short listing and nothing else. OH-230 made BoardSession.state catch (OSError, HostFault) from listing_view and answer listing present:false with the fault, and stop the board as faulted; that path is reachable only once the disassemblers let those two through. Narrow each except to the core's MemoryFault/AbiError refusal (or re-raise OSError and HostFault first). Test: fault <core>_read_block from inside disassemble_range and expect GET /api/board/state to carry a 'listing' faults entry; tests/webui/test_board_state_fault.py (OH-230) has the fault_read helper.

**Claims only its test yet.** Its fix needs `core/cortexm0/disasm.py` (held by OH-285) and `core/riscv32/disasm.py` (held by OH-210); two open tickets may not claim one file (rules/ticket-claims.md §2), so whoever takes this adds them with `tickets set --touch` once their holders are done.
