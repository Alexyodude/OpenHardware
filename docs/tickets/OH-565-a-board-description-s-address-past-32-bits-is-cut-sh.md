---
id: OH-565
title: A board description's address past 32 bits is cut short, so a region or a register
  lands where nobody put it
status: in-progress
priority: P2
owner: worker/oh-565
created: '2026-12-25'
touches:
- tests/webui/test_wide_board_descriptions.py
- core/arguments.py
- tests/webui/test_site_build.py
- tools/build_site.py
---

Found by OH-562, which made the Cortex-M binding refuse an address its `uint32_t` cannot hold wherever memory is read, written or asked about, and holds the same fix for the RISC-V one as a patch. The calls that describe a board still hand ctypes whatever they are given, and it keeps the low 32 bits without a word. On both bindings, `add_region(0x120000000, 0x1000)` makes a region at `0x20000000`, `map_register(0x140000000, 1)` maps `0x40000000`, and `write_word(0x20000000, 0x100000007)` writes 7.

No way was found for a page to reach these: the callers are the constants in `webui/boards/` and the tests. So the likely cost is a mistyped constant that describes a different board and says nothing, not a wrong answer today.

In `core/cortexm0/abi.py` the calls are `add_region`, every `map_*` and the value half of the write calls, though `map_input` already checks its masks. In `core/riscv32/abi.py` they are the same less what that file checks by now: all of `map_doorbell` and `map_fifo`, the masks of `map_input`, the value of `map_register` and `map_sampler`, and the rate of `map_snapshot_counter`. Its `_fits_32` raises naming the number, so it is the model for the rest. `set_regs` is not one of them: it keeps the low 32 bits with a mask of its own, on purpose. `core/avr/abi.py` was not looked at for this. `_in_32_bits`, which OH-562 adds, is the check to use; one place that checks every `c_uint32` argument, an `argtypes` class with a `from_param` for instance, may be less code than one check in each call.

It claims nothing yet: `core/cortexm0/abi.py` is OH-562's while that is open, and `core/riscv32/abi.py` is OH-161's.

Done when a test over both bindings shows each of those calls refusing an address or a value outside 0 to `0xffffffff`, and each board still builds.

**Note 2026-12-25:** Skipped from a batch of small tickets on 2026-12-25: the fix has to go in core/riscv32/abi.py, which OH-161 (in progress) claims, and Done when asks for both bindings. core/cortexm0/abi.py is unclaimed now, so the whole ticket can go once OH-161 gives the RISC-V file back.

**Note 2026-12-25:** OH-324 (in progress) has since claimed core/cortexm0/abi.py, which an earlier note here calls unclaimed. Check both OH-161 and OH-324 before taking this.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [ ] M1 A new test file, tests/webui/test_wide_board_descriptions.py, gives every `add_region`, `map_*` and write call of both bindings each of its 32-bit arguments past 32 bits and below zero, one at a time, and is red on master.
- [ ] M2 In a clone with the fix, that file passes on both bindings, and no refused call leaves a region or a register behind.
- [ ] M3 In that clone every board in `webui/boards/` still builds: tests/cortexm0, tests/riscv32, tests/webui and tests/rules fail nothing that master does not.
- [ ] M4 The patch in this ticket applies to origin/master over OH-562's RISC-V patch, and tests/webui/test_wide_addresses.py passes with both.
- [ ] M5 The test file is on origin/master, with a strict xfail on each half whose binding another ticket holds, and so is core/arguments.py, the check both halves call, with a test of its own bounds and its place in the browser site's bundle.
- [ ] M6 The fix is on origin/master in both bindings.
