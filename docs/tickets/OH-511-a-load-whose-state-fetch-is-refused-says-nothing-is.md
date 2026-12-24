---
id: OH-511
title: A load whose state fetch is refused says nothing is loaded, though the board
  is
status: in-progress
priority: P2
owner: worker/oh-511
created: '2026-12-25'
---

Found while fixing OH-503, and seen in Chromium: load an image, type an address the server refuses (0x1zz) in the watch box and press Load again. The load succeeds and the board can be run, yet the report line reads "Nothing loaded yet.", because the click handlers of board-load and artefact-load in wire() of webui/static/emulator.js say that for every throw, the state fetch's included. The registers, the listing and the memory also keep the last board's, since renderBoardState never ran. Done when a test loads a board with a refused state fetch and sees the report name the loaded image, beside the refusal, and a load the server itself refuses still says that nothing was loaded.

**Note 2026-12-25:** Waits for OH-161, whose webui/static/emulator.js the fix needs (the claim check refuses it in this ticket's touches), and for OH-503, whose tests/webui/test_refused_state_load.py already runs these buttons with a refused state fetch. Add both files with `tickets.py set OH-511 --touch` once those are done.

**Note 2026-12-25:** Skipped by the OH-506 batch on 2026-12-25: still waits for OH-161, which claims webui/static/emulator.js, and for OH-503 and its test file, as the note above says. Nothing was changed.

**Note 2026-12-25:** Taken. webui/static/emulator.js is still OH-161's, so nothing is claimed. The fix is built and tested in a copy outside the repository, over OH-503's change, which waits for the same file.

## Milestones

- [ ] A test presses Load and the artefact Load with a state fetch the server refuses, and the report names the image just loaded, beside the refusal; it fails on the code before
- [ ] After Build with a refused state fetch, the report line names the image just built and not the one before it
- [ ] A load the server itself refuses still says "Nothing loaded yet.", with the server's words beside it
- [ ] After a refused state fetch the registers, the listing and the memory are the new board's and not the last one's
- [ ] tests/webui passes with the change over OH-503's, or fails only where its base does, and the patches waiting for webui/static/emulator.js still apply
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its file, the patch in this ticket applies to origin/master with OH-503's and its tests pass from it
