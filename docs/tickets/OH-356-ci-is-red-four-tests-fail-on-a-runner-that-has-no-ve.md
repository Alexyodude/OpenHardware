---
id: OH-356
title: 'CI is red: four tests fail on a runner that has no vendor files, a sliced
  corpus and a newer ESP32 package'
status: open
priority: P1
created: '2026-12-03'
touches:
- tests/rules/test_import_pindefs.py
- tests/rules/test_compose_board_3d.py
- tests/i8086/test_timing.py
---

The rules workflow has failed on every master push since 2026-08-23 (293 of the last 313 runs). Run 47073689512 (2026-12-03) fails 10 tests, from four causes, none in product code: (1) five tests in tests/rules/test_compose_board_3d.py read the Arduino Uno's .brd, the fetched KiCad layouts or the modelled USB sockets, which CI never has, and fail where their siblings skip by name; (2) three tests in tests/rules/test_import_pindefs.py read board sources that live outside third_party/bsp (third_party/adafruit-feather-esp32-c6, third_party/seeed-pcb), which --fetch does not clone, and raise PindefError; (3) test_the_s3s_usb_pads_rest_on_the_same_five_variants_as_its_jtag pins five esp32s3 variants stating MTMS=42, and upstream arduino-esp32 at 6793dff states it in four (kodedot no longer does), against an unpinned package; (4) tests/i8086/test_timing.py samples one corpus file in 13, which over CI's 44-opcode slice reads lengths 2-5 only. Done when the rules workflow passes on master.
