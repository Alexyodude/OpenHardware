---
id: OH-563
title: An Intel HEX start-address record of the wrong length gets no answer from /api/board/load
status: done
priority: P2
owner: worker/oh-563
created: '2026-12-25'
touches:
- webui/firmware.py
- tests/webui/test_firmware.py
---

Found by the review of OH-548. A type-03 record in an Intel HEX file, the start segment address, carries four data bytes. `parse_hex` in `webui/firmware.py` unpacks its payload with `struct.unpack(">HH", payload)` and never checks the length, so a record of any other length with a good checksum raises `struct.error: unpack requires a buffer of 4 bytes`. That is not a `FirmwareError`, so nothing turns it into a refusal.

Measured: a HEX file with such a record of 0, 1, 2, 3, 5 or 6 bytes raises it from `api.load_firmware` on an Arduino Uno, an XIAO-RP2040-DIP and an XIAO-ESP32-C3-DIP. Posted to `/api/board/load` on a live server for an Uno, a record of two bytes closes the connection with no answer.

The other record types were tried from 0 to 7 with 0 to 6 bytes, and none raises anything that is not a refusal. But types 02, 04 and 05 take a payload of any length as a number, so a type-04 record of three bytes moves the image to an address the file does not state. The format fixes those lengths too: two bytes for 02 and 04, four for 05, none for 01.

The fix is a check of the payload's length by record type in `parse_hex`, raising a `FirmwareError` that names the line, the type, and both lengths.

Done when a test in `tests/webui/test_firmware.py` gives `parse_hex` each of these record types at a wrong length and gets a `FirmwareError` naming the line, and records of the right length still load.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [x] 1. A test gives `parse_hex` records of type 01, 02, 03, 04 and 05 at every wrong length from 0 to 6 bytes, gets a `FirmwareError` naming the line, the type and both lengths each time, and fails on the code before
- [x] 2. The same test loads a record of each type at its right length, with the address or entry it states
- [x] 3. A type-03 record of two bytes posted to `/api/board/load` on a live server is answered with a 400, where the code before closes the connection
- [x] 4. tests/webui and tests/rules pass with the change, or fail only where its base does
- [x] 5. A reviewer who did not write the change approves it
- [x] 6. The change is on origin/master

**Note 2026-12-25:** parse_hex now checks each record's length against HEX_LENGTHS, by type. On a live server for an Arduino Uno a two-byte type-03 record got no answer before and gets a 400 now; a three-byte type-04 record loaded before and gets a 400 now; a four-byte type-03 record still loads. The new test fails on the code before, and fails with any one entry of the table removed.

**Note 2026-12-25:** An opus architect reviewed the change and approved it: 53 real .hex files under ~/.cache/avr-isa-tools parse the same before and after, and 300,000 random files raised nothing but FirmwareError. It is stricter than objcopy's reader in two cases, a two-byte type-05 record and a type-01 record with data, as this ticket asks. A record with more bytes than its count states still loads; that is to be filed on its own.

**Note 2026-12-25:** The whole suite passes with the change, tests/webui and tests/rules included: 3,635 passed, 827 skipped, 5 expected failures.

**Note 2026-12-25:** Landed on origin/master as 2923527e.
