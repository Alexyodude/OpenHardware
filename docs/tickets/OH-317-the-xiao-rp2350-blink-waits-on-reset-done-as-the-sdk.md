---
id: OH-317
title: The XIAO RP2350 blink waits on RESET_DONE as the SDK does, rebuilt where GCC
  14.2 is
status: open
priority: P2
created: '2026-12-03'
touches:
- tests/webui/xiao_rp2350/**
---

Found under OH-210 (its milestone M4). Since OH-210 the RP2350 model's RESETS_RESET_DONE reads as the inverse of RESET within its 29 bits, as silicon's does once each block comes out of reset (core/riscv32 map_mirror). The committed tests/webui/xiao_rp2350/blink.c still clears RESET for IO_BANK0 and PADS_BANK0 and goes on without waiting for RESET_DONE, which pico-sdk's unreset_block_wait does and which real hardware needs: the comment in blink.c says so. A hand-encoded program in test_xiao_rp2350_board.py (test_a_program_that_waits_on_reset_done_gets_past_the_wait) already shows the wait is passed; what is missing is blink.bin itself doing it. It could not be rebuilt under OH-210 because the riscv32-esp-elf GCC 14.2 that test_the_committed_binary_matches_its_source requires is not on that machine. Done when blink.c waits on RESET_DONE for the blocks it unresets, blink.bin is rebuilt with the pinned compiler, test_the_committed_binary_matches_its_source passes on it, and the D3 blink tests still pass.

**Note 2026-12-20:** Skipped by the OH-297 batch 2026-12-20: the riscv32-esp-elf GCC 14.2 that test_the_committed_binary_matches_its_source requires is not on this machine (no riscv32-esp-elf-gcc on PATH, no ~/.espressif), so blink.bin cannot be rebuilt here. Needs a machine with that compiler.
