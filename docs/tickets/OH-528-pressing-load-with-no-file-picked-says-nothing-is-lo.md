---
id: OH-528
title: Pressing Load with no file picked says nothing is loaded over a board that
  still steps
status: in-progress
priority: P2
owner: worker/oh-528
created: '2026-12-25'
---

Found by OH-511's reviewer and seen in Chromium: load an image, clear the file picker and press Load. The report line reads "Nothing loaded yet." beside "Choose a compiled image first.", while Run and Step stay enabled and Step still steps the loaded board. loadBoardImage() and loadArtefact() in webui/static/emulator.js write that line in their early returns (no board picked, no file or build picked) without looking at boardImage, which they have not cleared. With OH-511's change a file that cannot be read after that keeps the wrong line, since it keeps whatever the report says.

The other half, also seen in Chromium: a load the server refuses clears boardImage, so the page says "Nothing loaded yet." and disables Run and Step, but the server still holds the board from before and answers /api/board/state with it. Decide which of the two is right there, and say so in the code. Done when a test presses Load and the artefact Load with nothing picked over a loaded board and sees the report still name the loaded image beside the reason, and says "Nothing loaded yet." only when nothing is.

**Note 2026-12-25:** Waits for OH-161, whose webui/static/emulator.js the fix needs (the claim check refuses it in this ticket's touches), and for OH-503 and then OH-511, whose patches change the same lines. Add it with `tickets.py set OH-528 --touch` once those are done. tests/webui/test_refused_state_load.py, in their patches, already presses all three buttons.

**Note 2026-12-25:** Skipped by the batch-oh-524 worker, no code changed. The reason in the note above still holds: in-progress OH-161 claims webui/static/emulator.js, and OH-503 and OH-511, whose patches change the same lines, are both still blocked.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/emulator.js is still OH-161's, so nothing is claimed. The fix is built and tested in a copy outside the repository, over OH-503's and OH-511's changes, which wait for the same file.

**The choice:** the server is right. A load it refuses leaves the board it had, as a build that fails does, so the page keeps that board too: its report, its count, its console, Run and Step.

## Milestones

- [ ] 1. A test presses Load with no board and with no file picked, and the artefact Load with no board and with no address for a raw .bin, over a loaded board; the report still names the loaded image beside the reason, and the test fails on the code before
- [ ] 2. A load the server refuses over a loaded board leaves the report, the count and the console of that board, with Run and Step enabled, and a Step after it steps that board
- [ ] 3. With no board loaded, each of those presses says "Nothing loaded yet." beside the reason, and Run and Step stay disabled
- [ ] 4. tests/webui passes with the change over OH-511's, or fails only where its base does, and the patches of OH-455 and OH-471 still apply over it
- [ ] 5. The sequence in this ticket is seen fixed in Chromium
- [ ] 6. An opus reviewer who did not write the change approves it
- [ ] 7. The change is on origin/master, or, while OH-161 claims its file, the patch in this ticket applies to origin/master with OH-503's and OH-511's and its tests pass from it
