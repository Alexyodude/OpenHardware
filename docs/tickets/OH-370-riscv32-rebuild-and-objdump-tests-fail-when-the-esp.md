---
id: OH-370
title: riscv32 rebuild and objdump tests fail when the esp-14.2.0 compiler the RP2350
  blink pins is on PATH
status: open
priority: P2
created: '2026-12-20'
---

Found landing OH-317 (2026-12-20). The XIAO RP2350 blink is pinned to riscv32-esp-elf GCC crosstool-NG esp-14.2.0_20260121 (OH-157, OH-317), so whoever rebuilds or checks it puts that toolchain on PATH. With it there, four tests outside the RP2350's files fail, because each takes whichever riscv32-esp-elf is first on PATH (shutil.which) while its committed bytes and expected text came from PlatformIO's toolchain-riscv32-esp (GCC 8.4 / its binutils): tests/riscv32/test_esp32c3_board.py and tests/riscv32/test_esp32c6_board.py test_the_committed_binary_matches_its_source (the rebuilt blink.bin differs from byte 10), and the objdump sweeps in tests/riscv32/test_rvc.py and tests/riscv32/test_disasm.py (the newer objdump prints .insn where the older named the instruction). Without that toolchain on PATH they skip or use PlatformIO's and pass. Each test should state which compiler/binutils its expectation was made with and either find that one or skip naming the one it found, rather than failing on a different version; the RP2350 tests already do this by checking --version. touches is empty because all four files are claimed by OH-161; take them when it lets go.

**Note 2026-12-20:** Skipped by the OH-367/370/371 batch (2026-12-20): all four test files (tests/riscv32/test_esp32c3_board.py, test_esp32c6_board.py, test_rvc.py, test_disasm.py) are claimed by OH-161, which is in-progress, so this is not taken until OH-161 lets go. Raised to P2 per the batch rule.
