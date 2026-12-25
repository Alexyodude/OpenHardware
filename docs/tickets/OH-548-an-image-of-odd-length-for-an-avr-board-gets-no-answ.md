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

## Milestones

- [ ] 1. A test posts an odd-length raw image for an Arduino Uno to `/api/board/load` on a live server and gets a 400 whose error says a program image is whole words, and the test fails on the code before
- [ ] 2. The same test shows that the board loaded before is still there after the refusal, with its registers and count as they were
- [ ] 3. Each core's load path has been given odd lengths, odd, negative and over-wide addresses and a bad vector table, and any error that is not a refusal with a reason is fixed here or has its own ticket
- [ ] 4. tests/avr and tests/webui pass with the change, or fail only where its base does
- [ ] 5. A reviewer who did not write the change approves it
- [ ] 6. The change is on origin/master
