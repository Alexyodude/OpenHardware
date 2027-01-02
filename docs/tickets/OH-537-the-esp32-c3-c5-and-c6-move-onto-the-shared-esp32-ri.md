---
id: OH-537
title: The ESP32-C3, C5 and C6 move onto the shared ESP32 RISC-V module
status: blocked
priority: P2
owner: worker/oh-537
created: '2026-12-25'
---

OH-535 adds `webui/boards/esp32_riscv.py`, one behaviour module for these
chips, and leaves the three hand-written files as they are because OH-161
claims them. They are then the copies: nine commits have already had to change
all three together. Move each onto the shared module, one chip a commit, its
own tests unchanged. The C5 breaks two constants the module holds as shared,
the plain-GPIO output select (256 against 128) and its mask (9 bits against
8), and `espressif/svd` publishes no file for it, so those become fields and
its facts stay hand-written.

Blocked until OH-535 lands and OH-161 gives the three files back.

## Milestones

- [x] An ESP32-C6 is installed by the shared module with the same core calls, in the same order, as the hand-written `esp32c6.py` made, and answers each I2C, pin, voltage, time and UART case the same; a test holds it to a recording taken before the move, and fails when the shared module is changed
- [x] The same for the ESP32-C5, whose output select (256), mask (9 bits) and other differences are fields, with its facts still hand-written
- [x] The same for the ESP32-C3
- [x] No file under `tests/riscv32/` changes, and every test of the three chips and their boards passes
- [x] None of `esp32c3.py`, `esp32c5.py` and `esp32c6.py` holds a copy of `serve_i2c`, `i2c_pad`, `adc_code` or an `install_*` body, and a test holds that
- [x] An opus reviewer who did not write the change approves it, one chip a commit
- [x] The change is on origin/master, or, while OH-161 and OH-544 claim its files, it applies to origin/master from the branch this ticket names and its tests pass from there

**Note 2026-12-25:** Reopened by MOI's blocked sweep: what it waited on holds: OH-535 is done.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Skipped by batch-oh-537: webui/boards/esp32c3.py, esp32c5.py and esp32c6.py are still in OH-161's touches (in-progress). The blocked sweep reopened it because OH-535 is done, but the second wait, OH-161 giving the three files back, does not hold. OH-544 (blocked) also claims webui/boards/esp32_riscv.py, the module the chips move onto. No source file changed.

**Note 2026-12-25:** Written, reviewed and waiting. It is six commits on the
local branch `oh-537-owner` (2d8ebc6e), based on origin/master 57500574. It
waits for OH-161 to give back the three chip files and
`webui/devices/mcp9808.py`, and for OH-544 to give back
`webui/boards/esp32_riscv.py` and `tests/webui/test_esp32_riscv.py`. No source
file has changed on master.

To land it:

1. Claim `webui/boards/esp32_riscv.py`, `webui/boards/esp32c3.py`,
   `webui/boards/esp32c5.py`, `webui/boards/esp32c6.py`,
   `webui/devices/mcp9808.py`, `tests/webui/test_esp32_riscv.py`,
   `tests/webui/test_esp32_by_hand.py`, `tests/webui/esp32_recording.py` and
   `tests/webui/esp32_by_hand.json`. The last three are new.
2. `git cherry-pick origin/master..oh-537-owner`. If a chip file changed on
   master first, record it again before its move, as the docstring of
   `esp32_recording.py` says, or the test holds the chip to the old behaviour.
3. Build the cores, then run pytest on `tests/riscv32`,
   `tests/webui/test_esp32_by_hand.py`, `tests/webui/test_esp32_riscv.py` and
   `tests/webui/test_board_run.py`, and then `tools/checkall.py`.

What overlaps it:

- OH-471 (`oh-471-owner`, and the branches stacked on it) changes the three
  chip files. A trial merge conflicts, among this ticket's files, only in a
  docstring of `esp32c3.py`. OH-471 also adds a `pull_up_on` function to each
  chip file, which this ticket's test for copies refuses. Whoever lands second
  puts the function in `esp32_riscv.py`, with a field for the pads USB pulls
  up. That has not been tried.
- OH-544 fixes one loop in `esp32_riscv.py` instead of four once this is in.

Left as it is: `ONETIME_CONVERSION` and `I2C_WRITE_TRIGGER` in the chip files
are now read only by tests, which this ticket may not change.

What was checked, on 2d8ebc6e unless it says otherwise:

- The recording was made from the untouched files at 2edf6c59. The reviewer
  made it again from an export of that commit and got the same bytes.
- 21 of 21 deliberate one-value changes to the shared module and the three
  chips' fields failed the new test (run before the last rebase).
- The seven test suites, in parallel parts, and every `tools/check_*.py` but
  the claim check passed on 766af5f2. The commits after that change one
  docstring and one test, and the tests they reach passed again.
- Most sketch-compiling tests skip on this machine. With GCC 14.2 from
  `~/toolchains` and the vendor's variants linked into a throwaway PlatformIO
  directory, `tests/webui/test_board_run.py` ran with nothing skipped and
  passed. Two tests under `tests/riscv32/`, eight board tests and one in
  `test_compile.py` fail in that arrangement, and the same ones fail on
  master. Ten of them compare a committed image with a fresh build, which
  wants the pinned older compiler, and the last wants a pin the linked variant
  does not name.
- The six commits applied to origin/master 468fe0c6 with no conflict, and the
  RISC-V, ESP32 and board-run tests passed there.
- An opus reviewer approved 2d8ebc6e. They first refused it for a citation that
  mixed two lines of ESP-IDF, and for a test that let a body stand before the
  shared call. Both are fixed.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/boards/esp32c3.py, OH-161 to stop claiming webui/boards/esp32c5.py, OH-161 to stop claiming webui/boards/esp32c6.py, OH-161 to stop claiming webui/devices/mcp9808.py, OH-544 to stop claiming webui/boards/esp32_riscv.py, OH-544 to stop claiming tests/webui/test_esp32_riscv.py, and nothing new on that has been written on the ticket since 2026-12-25. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
