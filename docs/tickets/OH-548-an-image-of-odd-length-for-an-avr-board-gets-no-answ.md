---
id: OH-548
title: An image of odd length for an AVR board gets no answer from the server
status: in-progress
priority: P2
owner: worker/oh-548
created: '2026-12-25'
touches:
- core/avr/machine.py
- tests/avr/test_uno_board.py
- tests/webui/test_board_session_fault.py
---

Found by OH-528's reviewer, and seen again on a server started for it: `/api/board/load` for an Arduino Uno with a raw image of 3 bytes at base 0 closes the connection with no reply, while one of 4 bytes answers 200. The page then shows a network error such as "Failed to fetch" instead of the reason.

The reason exists: `write_program_block` in `core/avr/abi.py` raises `AbiError`, "a program image is whole words: 3 bytes is half of one, and which half is a question this cannot answer". `_api` in `webui/emulator_server.py` catches `BoardRunError`, `FirmwareError`, `ApiError`, `EmulatorError` and `ValueError`, and `AbiError` is none of them, so it ends in the server's log as a traceback.

The better place is probably `load_firmware` in `webui/api.py`, which turns every other refusal into a `BoardRunError` with a reason. Other errors a core raises while an image is written may get out the same way, so look at each core's.

`webui/emulator_server.py` is claimed by OH-161.

Done when a test posts an image of odd length for an AVR board and gets a 400 with that reason, and when the board loaded before is still there afterwards.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** The fix is one check in `refuses` in `core/avr/machine.py`, and needed none of the files OH-161 holds. `load_firmware` already asks `refuses` about every segment before it writes and turns the answer into a `BoardRunError`; the AVR's knew an odd address and not an odd length. The server swaps the session's board only after a load succeeds, so the board loaded before stays.

**Note 2026-12-25:** Each core was probed through `load_firmware`: 400 loads over the eight chips that run firmware (ATmega328P, SAMD21, RP2040, RP2350, nRF52840, ESP32-C3, C5 and C6), with odd lengths, odd, negative and over-wide bases, bad vector tables and bad reset vectors. Among those loads the only errors that were not refusals before the change were the AVR's `AbiError` for an odd length, raw or Intel HEX (6 of the 400); after it there are none. The probe also found loads that should have been refused: on the Cortex-M and RISC-V cores an address past 32 bits is cut short by ctypes and the image loads. That is OH-562. The reviewer then found an error outside the cores: an Intel HEX start-address record (type 03) that is not four bytes long raises `struct.error` in `webui/firmware.py`, on every board. That is OH-563. The other record types and damaged UF2 files were tried and raise nothing of the kind; no ELF file was.

**Note 2026-12-25:** `tests/avr` and `tests/webui`: 1520 passed, 353 skipped, none failed. The files that cover the AVR and the load path were run again with `avr-g++` on the path: 587 passed, and the 35 skipped want the RISC-V compiler or Arduino's ESP32 files. A reviewer who did not write the change approved it after OH-563 was filed, and reports 9000 loads of damaged ELF and UF2 files with no error that was not a refusal.

## Milestones

- [x] 1. A test posts an odd-length raw image for an Arduino Uno to `/api/board/load` on a live server and gets a 400 whose error says a program image is whole words, and the test fails on the code before
- [x] 2. The same test shows that the board loaded before is still there after the refusal, with its registers and count as they were
- [x] 3. Each core's load path has been given odd lengths, odd, negative and over-wide addresses and a bad vector table, and any error that is not a refusal with a reason is fixed here or has its own ticket
- [x] 4. tests/avr and tests/webui pass with the change, or fail only where its base does
- [x] 5. A reviewer who did not write the change approves it
- [ ] 6. The change is on origin/master
