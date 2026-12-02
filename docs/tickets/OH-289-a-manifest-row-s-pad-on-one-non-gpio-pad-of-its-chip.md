---
id: OH-289
title: A manifest row's pad on one non-GPIO pad of its chip gets a caption, and the
  supply pads' null stops being a rule this repository imposed
status: open
priority: P2
created: '2026-12-03'
---

Split out of OH-172, its slice 2 LEFT (1), when OH-172 closed on 2026-12-03.

OH-172 made chip_pin a caption only (slice 1: the page's 'not modelled' reads api.level_keys' modelled flag) and let read_seeed_traced caption a XIAO SMD pad whose net reaches exactly one non-GPIO pad of the MCU (slice 2: MG24_EN -> RESET, nRF54_EN -> ~{RESET}, the nRF54 SWD pads). _trace, which reads every manifest row's own CAD, still returns Traced(None, via) for the same case, so the row's pad carries why_null 'no GPIO: the vendor's board file traces ...' instead of the pin it reaches.

Measured from the committed files' why_null at OH-172 slice 2 (2026-10-13), the same one-pad rule in _trace would caption: the 3.3V pad of every row whose module puts the rail on one 3V3 pin; the QT Py's GND (its pad 33 alone); the KB2040's D+ and D- (USB_DP, USB_DM) and !RESET (RUN); and each row's EN or RESET pad that reaches the module's EN. The name to use is table.not_gpio's for that pad; a pad past the page's count is no pin and stays uncaptioned.

What moves with it, and must move together:
- The Thing Plus ESP32-C6's typed ESP_EN reason is displaced (_trace reaches U1 pad 3 = EN there), so test_every_reason_is_on_a_pad_and_carried_by_it and both pilot-reason tests are restated.
- tests/rules/test_import_pindefs.py's SUPPLY_LABELS and test_every_pad_either_names_its_pin_or_says_why_it_has_none, which counts supply pads as having no MCU pin by construction (OH-172's original step 3: if a supply pad gains a name, that sentence and the count change together). EN, RESET and RST in SUPPLY_LABELS are the question OH-209's note raised.
- Plural captions: a net on several pads (GND on GND and TESTEN on the KB2040; the MG24's GND on RFVSS, VREFN, CREGVSS and PAD) names none today. Decide whether a caption may be plural, or say why not.
- inventory's TWINS pins layer, which counts named pads.

Needs every row's vendor CAD on disk (python tools/get_board_sources.py <row>) to regenerate with python tools/board_manifest.py; without it the generator writes no file, so nothing can be verified.

**Note 2026-12-03:** Claims nothing until taken: two open tickets may not claim one file (rules/ticket-claims.md §2), and OH-290, OH-291 and OH-289 each need tools/import_pindefs.py, so one takes it at a time. When taken, it claims: tools/import_pindefs.py; tests/rules/test_import_pindefs.py; tests/rules/test_board_manifest.py; tools/inventory.py; tests/rules/test_inventory.py; webui/boards/Adafruit Feather ESP32-C6.json; webui/boards/Adafruit KB2040.json; webui/boards/Adafruit QT Py ESP32-C3.json; webui/boards/Olimex ESP32-C3-DevKit-Lipo.json; webui/boards/Olimex ESP32-C6-EVB.json; webui/boards/PCBCUPID Glyph C3.json; webui/boards/PCBCUPID Glyph C6.json; webui/boards/PCBCUPID Glyph Mini RP2040.json; webui/boards/SparkFun Pro Micro ESP32-C3.json; webui/boards/SparkFun Qwiic Pocket ESP32-C6.json; webui/boards/SparkFun Thing Plus ESP32-C5.json; webui/boards/SparkFun Thing Plus ESP32-C6.json.
