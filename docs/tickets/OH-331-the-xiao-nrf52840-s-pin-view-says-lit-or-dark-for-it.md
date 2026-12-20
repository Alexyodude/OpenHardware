---
id: OH-331
title: The XIAO nRF52840's pin view says lit or dark for its RGB LED, cited to a schematic
  get_board_sources.py fetches
status: in-progress
priority: P2
owner: session/oh-331
created: '2026-12-03'
touches:
- tools/board_sources.py
- tools/get_board_sources.py
- tests/rules/test_board_sources.py
---

Split out of OH-275, which settled the polarity from Seeed's schematic for the XIAO nRF52840 v1.1 (https://files.seeedstudio.com/wiki/XIAO-BLE/Seeed-Studio-XIAO-nRF52840-Sense-v1.1.pdf, 126,968 bytes, sha256 b109fe7f55e8adf9847760d7a5e23614e6aa10d10d10b189843419c036f19572): RGB6 is common-anode on 3V3, its cathodes through R7, R4 and R3 to P0.26, P0.30 and P0.06, so all three are active low. webui/boards/nrf52840.py's LEDS comment still says the sources disagree and the pin view reports levels only.

Done when: (1) that PDF is a source in tools/board_sources.py, pinned by size and sha256, so python tools/get_board_sources.py fetches it -- OH-275's ticket said it could already, and it cannot; (2) the pin view says lit or dark for LED_RED, LED_GREEN and LED_BLUE, low being lit, with the schematic cited beside the polarity, held by tests/webui/test_nrf52840_led_polarity.py::test_xiao_nrf52840_leds_are_lit_when_their_pin_is_low, which drives P0.26, P0.30 and P0.06 low and asserts the pin view reports LED_RED, LED_GREEN and LED_BLUE lit, then high and asserts dark, and so fails if the polarity is flipped; (3) the LEDS comment in nrf52840.py no longer calls the polarity disputed. No board reports lit or dark today, so (2) is a new pin-view field rather than a table entry: it goes through webui/api.py's pin reporting and the page as well as the board module.

Needs files other open tickets claim, so no touches are stated here -- a second claim on an existing file is a collision the claim check fails: tools/board_sources.py (OH-248), webui/boards/nrf52840.py (OH-279) and webui/api.py (OH-161, lent to OH-230). Take it once those are done.

**Note 2026-12-20:** OH-318 batch skipped it: needs webui/boards/nrf52840.py (OH-279, open) and webui/api.py (OH-161, in-progress), and it spans board module, api and page, which is more than one P3 slice. tools/board_sources.py is free now (OH-248 done). Take it once OH-279 and OH-161 are done.

## Milestones

1. [x] tools/board_sources.py has a row for the XIAO nRF52840 v1.1 schematic PDF, fetched over https as one file and pinned at 126,968 bytes and sha256 b109fe7f55e8adf9847760d7a5e23614e6aa10d10d10b189843419c036f19572 -- a test in tests/rules/test_board_sources.py that fails on origin/master.
2. [x] tools/get_board_sources.py fetches a pinned https file into third_party/<source>/, and refuses one whose size or sha256 differs, leaving nothing behind -- tests over a file:// URL that fail on origin/master.
3. [x] python tools/get_board_sources.py on the new row lands the real PDF, and its size and sha256 are the pinned ones -- a live fetch, its output in a note here.
4. [x] python tools/checkall.py and pytest pass with the change.
5. [ ] Done-when (2) and (3): tests/webui/test_nrf52840_led_polarity.py::test_xiao_nrf52840_leds_are_lit_when_their_pin_is_low passes and the LEDS comment no longer calls the polarity disputed. This one waits for OH-279 (webui/boards/nrf52840.py) and OH-161 (webui/api.py), and is not part of this slice.

**Note 2026-12-20:** Slice landed for done-when (1). tools/board_sources.py gains Transport.HTTPS_FILE, a Pin(size, sha256), and the row seeed-xiao-nrf52840-schematic pinned at 126,968 bytes, sha256 b109fe7f55e8adf9847760d7a5e23614e6aa10d10d10b189843419c036f19572. tools/get_board_sources.py fetches such a row with urllib: at most size+1 bytes are read, anything off the pin is refused and nothing is written, a file already there is kept if it matches and refused if not, and a failed write leaves no .part. Tests in tests/rules/test_board_sources.py over file:// URLs; on origin/master the file fails at import (no Pin), and with Pin but the old fetcher the six fetch tests are refused as https-file. Live fetch 2026-12-20 into an empty third_party/seeed-xiao-nrf52840-schematic/: exit 0, Seeed-Studio-XIAO-nRF52840-Sense-v1.1.pdf, 126,968 bytes, sha256 b109fe7f...9572, no .part; a second run keeps it. The PDF was opened: one page, no text layer, title block and metadata name no licence (EAGLE 6.4.0), so the row's licence is NONE_STATED. The wiki (https://wiki.seeedstudio.com/XIAO_BLE/, read 2026-12-20) no longer links this PDF; it now links the KiCad project, the 3D zip and text-layer PDFs, which were downloaded and opened in a scratch directory the same day for the row's YES/PARTIAL OPENED grades -- the follow-up ticket for registering those is filed separately. Full pytest: 3052 passed, 0 failed; ralph gate over tools/checkall.py clean. One observed trap, not a code change: fetching olimex-esp32-poe alone turns 11 tests in test_compose_board_3d.py and test_kicad.py red -- four are OH-322's known gap, seven are OH-250's intended thin-fetch failures -- so that fetch was moved back out of this tree. Done-when (2) and (3) are untouched: they need webui/boards/nrf52840.py (OH-279) and webui/api.py (OH-161).
