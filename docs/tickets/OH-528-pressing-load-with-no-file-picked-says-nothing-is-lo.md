---
id: OH-528
title: Pressing Load with no file picked says nothing is loaded over a board that
  still steps
status: open
priority: P2
created: '2026-12-25'
---

Found by OH-511's reviewer and seen in Chromium: load an image, clear the file picker and press Load. The report line reads "Nothing loaded yet." beside "Choose a compiled image first.", while Run and Step stay enabled and Step still steps the loaded board. loadBoardImage() and loadArtefact() in webui/static/emulator.js write that line in their early returns (no board picked, no file or build picked) without looking at boardImage, which they have not cleared. With OH-511's change a file that cannot be read after that keeps the wrong line, since it keeps whatever the report says.

The other half, also seen in Chromium: a load the server refuses clears boardImage, so the page says "Nothing loaded yet." and disables Run and Step, but the server still holds the board from before and answers /api/board/state with it. Decide which of the two is right there, and say so in the code. Done when a test presses Load and the artefact Load with nothing picked over a loaded board and sees the report still name the loaded image beside the reason, and says "Nothing loaded yet." only when nothing is.

**Note 2026-12-25:** Waits for OH-161, whose webui/static/emulator.js the fix needs (the claim check refuses it in this ticket's touches), and for OH-503 and then OH-511, whose patches change the same lines. Add it with `tickets.py set OH-528 --touch` once those are done. tests/webui/test_refused_state_load.py, in their patches, already presses all three buttons.

**Note 2026-12-25:** Skipped by the batch-oh-524 worker, no code changed. The reason in the note above still holds: in-progress OH-161 claims webui/static/emulator.js, and OH-503 and OH-511, whose patches change the same lines, are both still blocked.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
