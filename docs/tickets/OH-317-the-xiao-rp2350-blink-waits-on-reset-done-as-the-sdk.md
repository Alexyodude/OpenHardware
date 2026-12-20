---
id: OH-317
title: The XIAO RP2350 blink waits on RESET_DONE as the SDK does, rebuilt where GCC
  14.2 is
status: in-progress
priority: P2
created: '2026-12-03'
touches:
- tests/webui/xiao_rp2350/**
- tests/webui/test_xiao_rp2350_board.py
---

Found under OH-210 (its milestone M4). Since OH-210 the RP2350 model's RESETS_RESET_DONE reads as the inverse of RESET within its 29 bits, as silicon's does once each block comes out of reset (core/riscv32 map_mirror). The committed tests/webui/xiao_rp2350/blink.c still clears RESET for IO_BANK0 and PADS_BANK0 and goes on without waiting for RESET_DONE, which pico-sdk's unreset_block_wait does and which real hardware needs: the comment in blink.c says so. A hand-encoded program in test_xiao_rp2350_board.py (test_a_program_that_waits_on_reset_done_gets_past_the_wait) already shows the wait is passed; what is missing is blink.bin itself doing it. It could not be rebuilt under OH-210 because the riscv32-esp-elf GCC 14.2 that test_the_committed_binary_matches_its_source requires is not on that machine. Done when blink.c waits on RESET_DONE for the blocks it unresets, blink.bin is rebuilt with the pinned compiler, test_the_committed_binary_matches_its_source passes on it, and the D3 blink tests still pass.

**Note 2026-12-20:** Skipped by the OH-297 batch 2026-12-20: the riscv32-esp-elf GCC 14.2 that test_the_committed_binary_matches_its_source requires is not on this machine (no riscv32-esp-elf-gcc on PATH, no ~/.espressif), so blink.bin cannot be rebuilt here. Needs a machine with that compiler.

**Note 2026-12-20:** Taken 2026-12-20. The pinned compiler is public: espressif/crosstool-NG release esp-14.2.0_20260121, asset riscv32-esp-elf-14.2.0_20260121-x86_64-linux-gnu.tar.xz, checked against the release's own sha256 file and unpacked outside the repo, then put on PATH for the tests. Milestones: M1 the pinned compiler rebuilds the CURRENT committed blink.bin byte for byte here (test_the_committed_binary_matches_its_source passes before any source change); M2 a test reads the committed image and fails unless it loads RESETS.RESET_DONE and loops on the two banks' bits before its first store to IO_BANK0 -- failing on the old blink.bin; M3 blink.c waits on RESET_DONE for IO_BANK0|PADS_BANK0 and blink.bin is rebuilt, test_the_committed_binary_matches_its_source and test_the_image_is_the_same_bytes_under_the_hazard3s_whole_isa pass with the compiler on PATH; M4 every test in tests/webui/test_xiao_rp2350_board.py passes (the D3 blink tests and the rvcpp lockstep where it runs); M5 python tools/checkall.py passes.

**Note 2026-12-20:** M1 done: with riscv32-esp-elf-gcc (crosstool-NG esp-14.2.0_20260121) 14.2.0 on PATH, test_the_committed_binary_matches_its_source ran and passed on the unchanged blink.bin -- the Linux x86_64 build of the pinned compiler gives the same bytes as the one that built it. tests/webui/test_xiao_rp2350_board.py: 23 passed, 3 skipped (two rvcpp, one pico-sdk).

**Note 2026-12-20:** M2 done: test_the_committed_image_waits_on_reset_done_before_touching_io_bank0 (RESET_DONE held at 0 by map_register, then set to the banks) fails on the old blink.bin: 'GPIO_CTRL is 0x5 with RESET_DONE at 0'. rvcpp built here too (third_party/hazard3 cloned, build_rvcpp.py), so both lockstep tests run rather than skip.

**Note 2026-12-20:** M3, M4 done: blink.c spins on RESETS_RESET_DONE (resets.h:433, 0x8) until IO_BANK0|PADS_BANK0 are both done, after the CLR-alias release and before the first IO_BANK0 store; blink.bin rebuilt with the pinned compiler (96 -> 112 bytes, md5 aa8564c93cd131d02d7194ce80f1a445). The rvcpp lockstep would have passed vacuously -- RESET_DONE moved into testbench RAM reads 0, so both models spun in the wait for all 3000 cycles (checked: GPIO_CTRL 0, pc in the loop) -- so that test now seeds the banks' bits at the moved RESET_DONE and asserts the run reached GPIO_CTRL=SIO and a GPIO_OUT_XOR store. tests/webui/test_xiao_rp2350_board.py: 26 passed, 1 skipped (pico-sdk headers absent), both rvcpp tests and all three compiler tests running, not skipping. D3 period still 604 steps.

**Note 2026-12-20:** M5 done: python tools/checkall.py, all 12 checks pass (exit 0) with Node 22 and the venv on PATH. With the esp-14.2.0_20260121 toolchain also on PATH, four unrelated tests fail: the ESP32-C3 and C6 committed binaries don't rebuild byte for byte, and test_rvc/test_disasm differ from objdump. Those come from the environment, in files OH-317 doesn't touch; a follow-up ticket is being filed for them. The XIAO file passes with that toolchain on PATH: 26 passed, 1 skipped.

**Note 2026-12-20:** Landing came back from the subagent without a push: after the rebase onto origin/master (which brought OH-363..OH-367's cortexm0 work), checkall's suite step failed 21 tests -- 19 in tests/cortexm0/test_special_registers.py, test_every_entry_in_refused_is_refused_untouched, and test_this_checkouts_libraries_are_not_older_than_their_sources, which named the cause: this worktree's gitignored libcortexm0.so predated core/cortexm0/thumb2.cc. Not OH-317's; python tools/build_core.py rebuilt the cores and checkall was rerun before a second landing. The follow-up found while verifying (four riscv32 tests that fail with the esp-14.2.0 compiler on PATH) is filed as OH-368 and lands separately after this.
