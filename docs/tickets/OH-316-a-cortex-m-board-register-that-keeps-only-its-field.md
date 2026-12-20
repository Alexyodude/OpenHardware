---
id: OH-316
title: 'A Cortex-M board register that keeps only its field: a mapped word with a
  reset value and a write mask'
status: open
priority: P2
created: '2026-12-03'
touches:
- tests/cortexm0/test_masked_register*
---

Found 2026-12-03 under OH-279. The nRF52840's TEMP coefficients (A0-A5 12 bits, B0-B5 14 bits, T0-T4 8 bits; PS v1.7's TEMP register table) keep only their field and read zeros above it, and each resets to a printed value. Errata 66's workaround in SystemInit writes each from its FICR TEMP word, whose upper bits are all ones (0xFFFFF320 for A0), so on the part A0 then reads 0x320 and in webui/boards/nrf52840.py's install_temp, which uses map_register, it reads 0xFFFFF320. No primitive says this: map_register stores the whole word, and map_mirror(address, address, mask) masks the read but starts at zero, losing the reset value. Done when the core can map a word with a reset value whose writes keep only a stated mask, a test in tests/cortexm0 holds both, and install_temp uses it so a read after the workaround answers the field alone (tests/webui/test_nrf52840_vendor_blink.py then asserts the whole word). Needs core/cortexm0/cpu.h, cpu.cc, abi.h, abi.cc and abi.py, which OH-311 means to claim; take them with tickets set --touch once OH-311 is done, and webui/boards/nrf52840.py once OH-279 is done.

**Note 2026-12-14:** Core half landed in 6b432d8; the ticket stays open for install_temp. Cpu::map_masked(address, value, mask) maps a word that resets to value and answers stored & mask on every read (Mapped.mask, which map_mirror already used for its read); a store keeps the whole word, as map_register's does, because the bits above the field are never read back and masking the write too would be a branch that changes nothing. A mirror, alias or field sourced from it would see those bits; nothing maps one onto a field register. Not a plain word, so map_compare refuses it. Cpu.map_masked refuses with AbiError, mapping nothing, a reset with bits outside the mask. New cortexm0_map_masked under ABI 22 (shared with OH-325/326/328; abi.py's comment for 22 names it). Red then green: all five tests in tests/cortexm0/test_masked_register.py failed against fa3ca77 (no map_masked) and pass, A0 reading 0x326 at reset, 0x320 after errata 66's 0xFFFFF320, and 0xB26 after a STRB of 0xAB to byte 1. Left: install_temp in webui/boards/nrf52840.py should call cpu.map_masked(TEMP + offset, value, field) for A 0xFFF, B 0x3FFF, T 0xFF (and its Cpu Protocol gain map_masked), and tests/webui/test_nrf52840_vendor_blink.py assert the whole word -- both wait on OH-279, which claims that board file. The core touches are dropped from this ticket so it no longer holds cpu.h/cpu.cc/abi.* while it waits; take webui/boards/nrf52840.py with tickets.py set --touch once OH-279 is done. OH-324's rebase meets map_masked beside map_register in cpu.h/cpu.cc and one new ABI entry; no Counter or Compare field changed.

**Note 2026-12-20:** Skipped by the OH-297 batch 2026-12-20: what is left is install_temp in webui/boards/nrf52840.py, claimed by open OH-279. Take it once OH-279 is done.
