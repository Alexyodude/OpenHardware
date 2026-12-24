---
id: OH-455
title: The page cannot reset a loaded board, so a sketch's EEPROM is never seen to
  survive one
status: in-progress
priority: P2
owner: worker/oh-455
created: '2026-12-24'
touches:
- tests/webui/test_board_reset.py
---

Found in OH-441. The page has no way to reset a board that is loaded. webui/static/emulator.js disables the Reset button whenever a board has the panes, and /api/reset resets the 8086 session only, so the one way to start a sketch again is to load it again. On the simulated Uno the two are not the same: OH-441 decides that a reset keeps the EEPROM and a load starts it erased at 0xFF, because a load builds a new machine. So a sketch that counts its own restarts in EEPROM can never be seen to count from the page. The core already does its half: core/avr's reset() keeps the cells, and a test in tests/avr/test_eeprom.py holds that. Needs: a reset of the loaded board in webui/api.py that puts the core at its reset state with the program still in place, a route for it, and the button enabled for a board that can do it. Say for each core what its reset keeps, and refuse by name on one that cannot. Done when a sketch that adds one to an EEPROM cell in setup() prints a higher number after each Reset on the page, and starts over after a load. Files it needs: webui/api.py, webui/emulator_server.py and webui/static/emulator.js, which OH-161 holds, so this claims only its new test until OH-161 is done; and it waits for OH-441 to land.

## Milestones

- [ ] A loaded board resets with its program still in place: a test in tests/webui/test_board_reset.py loads a sketch, runs it, resets it, and it prints its first line again without a load; it fails without the change.
- [ ] Each core says what its reset keeps, and a board whose core cannot reset is refused by name: a test in tests/webui/test_board_reset.py checks every board's answer.
- [ ] POST /api/board/reset answers the reset board's state, and refuses by name with no board loaded: a test over the real server passes.
- [ ] The page's Reset button is enabled for a loaded board that can reset, and calls that route: a browser test passes, and fails on the page as it was.
- [ ] With OH-441's EEPROM under it, a compiled sketch that adds one to an EEPROM cell in setup() prints a higher number after each Reset, and starts over after a load.
- [ ] The whole suite and every checker pass with the change, compared with the same run on origin/master.

**Note 2026-12-24:** Skipped by the OH-455 batch run; nothing was changed. The files it needs, webui/api.py, webui/emulator_server.py and webui/static/emulator.js, are claimed by OH-161 (in-progress). It also waits for OH-441: its EEPROM is not on origin/master, so the sketch this ticket is done by cannot run yet. Take it once both are done.
