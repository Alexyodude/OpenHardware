---
id: OH-285
title: The Thumb-2 disassembler prints .word for every group OH-272 made the core
  run
status: in-progress
priority: P3
created: '2026-12-03'
touches:
- core/cortexm0/disasm.py
- tests/cortexm0/test_thumb2_disasm.py
- tools/sweep_thumb2.py
---

Found 2026-12-03 under OH-272. core/cortexm0/thumb2.cc now executes the PC-relative loads and ADR, TBB/TBH, LDREX/STREX/CLREX, MRS/MSR, the barriers and wide hints, and the DSP extension (the parallel add/subtract, QADD and kin, SEL, PKH, the halfword, dual and long DSP multiplies, USAD8), but disasm.py's _wide returns None for every one of them, so the debugger prints .word over instructions the core runs: _wide(0xF3EF, 0x8000) (mrs r0, apsr), _wide(0xE8D0, 0xF001) (tbb), _wide(0xFA82, 0xF081) (qadd), _wide(0xFB11, 0x3002) (smlabb) all return None. Of the DSP forms it names only ssat, usat, ssat16 and usat16. thumb2.cc's file note says the two trees are split the same way so a reader can check one against the other. Done when _wide names each group, held to objdump as OH-50's sweep holds the rest (tools/sweep_thumb2.py).
