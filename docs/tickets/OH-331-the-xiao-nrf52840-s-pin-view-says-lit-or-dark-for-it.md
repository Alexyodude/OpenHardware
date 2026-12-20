---
id: OH-331
title: The XIAO nRF52840's pin view says lit or dark for its RGB LED, cited to a schematic
  get_board_sources.py fetches
status: open
priority: P2
created: '2026-12-03'
---

Split out of OH-275, which settled the polarity from Seeed's schematic for the XIAO nRF52840 v1.1 (https://files.seeedstudio.com/wiki/XIAO-BLE/Seeed-Studio-XIAO-nRF52840-Sense-v1.1.pdf, 126,968 bytes, sha256 b109fe7f55e8adf9847760d7a5e23614e6aa10d10d10b189843419c036f19572): RGB6 is common-anode on 3V3, its cathodes through R7, R4 and R3 to P0.26, P0.30 and P0.06, so all three are active low. webui/boards/nrf52840.py's LEDS comment still says the sources disagree and the pin view reports levels only.

Done when: (1) that PDF is a source in tools/board_sources.py, pinned by size and sha256, so python tools/get_board_sources.py fetches it -- OH-275's ticket said it could already, and it cannot; (2) the pin view says lit or dark for LED_RED, LED_GREEN and LED_BLUE, low being lit, with the schematic cited beside the polarity, held by tests/webui/test_nrf52840_led_polarity.py::test_xiao_nrf52840_leds_are_lit_when_their_pin_is_low, which drives P0.26, P0.30 and P0.06 low and asserts the pin view reports LED_RED, LED_GREEN and LED_BLUE lit, then high and asserts dark, and so fails if the polarity is flipped; (3) the LEDS comment in nrf52840.py no longer calls the polarity disputed. No board reports lit or dark today, so (2) is a new pin-view field rather than a table entry: it goes through webui/api.py's pin reporting and the page as well as the board module.

Needs files other open tickets claim, so no touches are stated here -- a second claim on an existing file is a collision the claim check fails: tools/board_sources.py (OH-248), webui/boards/nrf52840.py (OH-279) and webui/api.py (OH-161, lent to OH-230). Take it once those are done.

**Note 2026-12-20:** OH-318 batch skipped it: needs webui/boards/nrf52840.py (OH-279, open) and webui/api.py (OH-161, in-progress), and it spans board module, api and page, which is more than one P3 slice. tools/board_sources.py is free now (OH-248 done). Take it once OH-279 and OH-161 are done.
