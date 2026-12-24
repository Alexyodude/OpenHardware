---
id: OH-511
title: A load whose state fetch is refused says nothing is loaded, though the board
  is
status: open
priority: P2
created: '2026-12-25'
---

Found while fixing OH-503, and seen in Chromium: load an image, type an address the server refuses (0x1zz) in the watch box and press Load again. The load succeeds and the board can be run, yet the report line reads "Nothing loaded yet.", because the click handlers of board-load and artefact-load in wire() of webui/static/emulator.js say that for every throw, the state fetch's included. The registers, the listing and the memory also keep the last board's, since renderBoardState never ran. Done when a test loads a board with a refused state fetch and sees the report name the loaded image, beside the refusal, and a load the server itself refuses still says that nothing was loaded.

**Note 2026-12-25:** Waits for OH-161, whose webui/static/emulator.js the fix needs (the claim check refuses it in this ticket's touches), and for OH-503, whose tests/webui/test_refused_state_load.py already runs these buttons with a refused state fetch. Add both files with `tickets.py set OH-511 --touch` once those are done.

**Note 2026-12-25:** Skipped by the OH-506 batch on 2026-12-25: still waits for OH-161, which claims webui/static/emulator.js, and for OH-503 and its test file, as the note above says. Nothing was changed.
