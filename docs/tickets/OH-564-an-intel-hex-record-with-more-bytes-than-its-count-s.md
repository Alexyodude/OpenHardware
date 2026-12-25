---
id: OH-564
title: An Intel HEX record with more bytes than its count states loads without a word
status: done
priority: P3
owner: worker/batch-oh-560
created: '2026-12-25'
touches:
- webui/firmware.py
- tests/webui/test_firmware.py
---

Found by OH-563. A record's first byte states how many data bytes it carries. `parse_hex` in `webui/firmware.py` refuses a record holding fewer than that, and says nothing about one holding more: `payload = body[4:4 + count]` drops the rest, and the checksum is taken over the whole line, so a line whose bytes sum to zero passes.

Measured 2026-12-25 on a live server for an Arduino Uno: a type-00 record stating two bytes and holding four, with a checksum over all of them, posted to `/api/board/load` answers 200 with `"bytes": 2`. Two bytes of the file are lost and the report's `notes` are empty. A type-04 record stating two bytes and holding three loads the same way.

The fix is one comparison in `parse_hex`: a record is `count + 5` bytes long, no fewer and no more, and the refusal names the line and both counts. That also covers a record that stops before its checksum, whose last data byte is read as the checksum today.

Done when a test in `tests/webui/test_firmware.py` gives `parse_hex` a record of type 00 and one of type 04 with more bytes than each states, and a correct checksum, and gets a `FirmwareError` naming the line, and when the test fails on the code before.

**Note 2026-12-25:** Fixed: parse_hex takes a record's data as everything between its type and checksum, and refuses one holding more or fewer bytes than it states, naming the line and both counts. Test: test_a_hex_record_holding_another_count_than_it_states_is_refused in tests/webui/test_firmware.py. Landed as bf04f9a8.
