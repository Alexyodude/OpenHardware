---
id: OH-480
title: avr_reg and avr_set_reg take any index up to 255 without a check
status: in-progress
priority: P3
owner: worker/batch-oh-478
created: '2026-12-24'
touches:
- core/avr/abi.cc
- core/avr/abi.h
- tests/avr/test_memory_calls.py
- core/avr/abi.py
---

Found in OH-472's review. `avr_reg` and `avr_set_reg` in core/avr/abi.cc pass their `uint8_t` index to `Cpu::reg` and `Cpu::set_reg` in core/avr/cpu.h, which index the data space with no check. An index of 32 to 255 therefore answers for an I/O register or SRAM. The reviewer measured it on 2026-12-24: with 0x77 at data address 0x28, `avr_reg(0x28)` returned 0x77. By reading the code and not by a run: on a machine nobody configured, which has 0x60 bytes of data, an index of 0x60 or more reads or writes past the end of the vector.

Nothing reaches this today. Since OH-472 the binding in core/avr/abi.py refuses an index outside 0 to 31, and it is the only caller found. It matters to a caller that does not come through Python, which the WASM build would be.

Done when `avr_reg` with an index of 32 or more answers 0 and `avr_set_reg` with one changes nothing, core/avr/abi.h says so, and a test in tests/avr calls both past the binding, as test_the_core_itself_refuses_a_size_no_avr_has does. Put the check in abi.cc and not in `Cpu::reg`, which every instruction uses.

Files it needs, held by OH-473 when this was filed: core/avr/abi.cc and core/avr/abi.h. Also tests/avr/test_memory_calls.py.
