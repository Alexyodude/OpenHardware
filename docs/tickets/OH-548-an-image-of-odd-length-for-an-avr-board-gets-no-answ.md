---
id: OH-548
title: An image of odd length for an AVR board gets no answer from the server
status: open
priority: P2
created: '2026-12-25'
---

Found by OH-528's reviewer, and seen again on a server started for it: `/api/board/load` for an Arduino Uno with a raw image of 3 bytes at base 0 closes the connection with no reply, while one of 4 bytes answers 200. The page then shows a network error such as "Failed to fetch" instead of the reason.

The reason exists: `write_program_block` in `core/avr/abi.py` raises `AbiError`, "a program image is whole words: 3 bytes is half of one, and which half is a question this cannot answer". `_api` in `webui/emulator_server.py` catches `BoardRunError`, `FirmwareError`, `ApiError`, `EmulatorError` and `ValueError`, and `AbiError` is none of them, so it ends in the server's log as a traceback.

The better place is probably `load_firmware` in `webui/api.py`, which turns every other refusal into a `BoardRunError` with a reason. Other errors a core raises while an image is written may get out the same way, so look at each core's.

`webui/emulator_server.py` is claimed by OH-161.

Done when a test posts an image of odd length for an AVR board and gets a 400 with that reason, and when the board loaded before is still there afterwards.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
