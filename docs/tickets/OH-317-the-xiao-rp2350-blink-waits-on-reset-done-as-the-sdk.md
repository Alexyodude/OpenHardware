---
id: OH-317
title: The XIAO RP2350 blink waits on RESET_DONE as the SDK does, rebuilt where GCC
  14.2 is
status: in-progress
priority: P2
created: '2026-12-03'
touches:
- tests/webui/xiao_rp2350/**
---

Found under OH-210 (its milestone M4). Since OH-210 the RP2350 model's RESETS_RESET_DONE reads as the inverse of RESET within its 29 bits, as silicon's does once each block comes out of reset (core/riscv32 map_mirror). The committed tests/webui/xiao_rp2350/blink.c still clears RESET for IO_BANK0 and PADS_BANK0 and goes on without waiting for RESET_DONE, which pico-sdk's unreset_block_wait does and which real hardware needs: the comment in blink.c says so. A hand-encoded program in test_xiao_rp2350_board.py (test_a_program_that_waits_on_reset_done_gets_past_the_wait) already shows the wait is passed; what is missing is blink.bin itself doing it. It could not be rebuilt under OH-210 because the riscv32-esp-elf GCC 14.2 that test_the_committed_binary_matches_its_source requires is not on that machine. Done when blink.c waits on RESET_DONE for the blocks it unresets, blink.bin is rebuilt with the pinned compiler, test_the_committed_binary_matches_its_source passes on it, and the D3 blink tests still pass.

**Note 2026-12-20:** Skipped by the OH-297 batch 2026-12-20: the riscv32-esp-elf GCC 14.2 that test_the_committed_binary_matches_its_source requires is not on this machine (no riscv32-esp-elf-gcc on PATH, no ~/.espressif), so blink.bin cannot be rebuilt here. Needs a machine with that compiler.

**Note 2026-12-20:** Taken 2026-12-20. The pinned compiler is public: espressif/crosstool-NG release esp-14.2.0_20260121, asset riscv32-esp-elf-14.2.0_20260121-x86_64-linux-gnu.tar.xz, checked against the release's own sha256 file and unpacked outside the repo, then put on PATH for the tests. Milestones: M1 the pinned compiler rebuilds the CURRENT committed blink.bin byte for byte here (test_the_committed_binary_matches_its_source passes before any source change); M2 a test reads the committed image and fails unless it loads RESETS.RESET_DONE and loops on the two banks' bits before its first store to IO_BANK0 -- failing on the old blink.bin; M3 blink.c waits on RESET_DONE for IO_BANK0|PADS_BANK0 and blink.bin is rebuilt, test_the_committed_binary_matches_its_source and test_the_image_is_the_same_bytes_under_the_hazard3s_whole_isa pass with the compiler on PATH; M4 every test in tests/webui/test_xiao_rp2350_board.py passes (the D3 blink tests and the rvcpp lockstep where it runs); M5 python tools/checkall.py passes.
