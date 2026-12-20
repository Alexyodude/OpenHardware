---
id: OH-368
title: Armv6-M disassembly renders MRS, MSR, DMB, DSB and ISB as .short, two bytes
  wide
status: open
priority: P2
created: '2026-12-20'
touches:
- core/cortexm0/disasm.py
- tests/cortexm0/test_disasm.py
---

Since OH-365 the core executes MRS, MSR, DMB, DSB and ISB under V6M, but core/cortexm0/disasm.py under the V6M profile still treats BL as the only 32-bit instruction: each of the five renders as `.short 0xNNNN` with width 2, so the second halfword is then decoded as an instruction of its own and the listing desyncs from what executes. The Armv7-M paths at disasm.py ~1061-1086 already render them; the V6M path needs the same five (and only those five, with Armv6-M's SYSm set and op2 000), width 4. The docstring at tests/cortexm0/test_disasm.py:282 ("The one 32-bit instruction Armv6-M has") is false since OH-365 and should change with it. Found while doing OH-365.
