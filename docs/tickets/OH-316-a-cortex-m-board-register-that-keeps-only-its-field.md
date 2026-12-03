---
id: OH-316
title: 'A Cortex-M board register that keeps only its field: a mapped word with a
  reset value and a write mask'
status: open
priority: P3
created: '2026-12-03'
touches:
- tests/cortexm0/test_masked_register*
---

Found 2026-12-03 under OH-279. The nRF52840's TEMP coefficients (A0-A5 12 bits, B0-B5 14 bits, T0-T4 8 bits; PS v1.7's TEMP register table) keep only their field and read zeros above it, and each resets to a printed value. Errata 66's workaround in SystemInit writes each from its FICR TEMP word, whose upper bits are all ones (0xFFFFF320 for A0), so on the part A0 then reads 0x320 and in webui/boards/nrf52840.py's install_temp, which uses map_register, it reads 0xFFFFF320. No primitive says this: map_register stores the whole word, and map_mirror(address, address, mask) masks the read but starts at zero, losing the reset value. Done when the core can map a word with a reset value whose writes keep only a stated mask, a test in tests/cortexm0 holds both, and install_temp uses it so a read after the workaround answers the field alone (tests/webui/test_nrf52840_vendor_blink.py then asserts the whole word). Needs core/cortexm0/cpu.h, cpu.cc, abi.h, abi.cc and abi.py, which OH-311 means to claim; take them with tickets set --touch once OH-311 is done, and webui/boards/nrf52840.py once OH-279 is done.
