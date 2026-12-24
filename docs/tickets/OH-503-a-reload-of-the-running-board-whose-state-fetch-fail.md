---
id: OH-503
title: A reload of the running board whose state fetch fails never tells the new session
  what the bench drives
status: in-progress
priority: P2
owner: worker/oh-503
created: '2026-12-25'
---

Found by OH-487's reviewer, in a page. Load a board, run it, then press Load again for the same board with an address in the watch box that the server refuses. The load succeeds, but the line `renderBoardState(await api(boardStateUrl()))` throws before `window.boardPins?.reload()`, so the page never redraws the board. Its pins already say the session runs it, so OH-487's re-fetch on a poll does not fire either, and `view.posted` in webui/static/board3d.js still holds the statement the previous session was given. Seen: 0 posts to /api/board/drive after that load and 0 after Run, where a load whose state fetch works makes 1. The pin table looks right while the new session runs without the bench's inputs (that last effect is read from `BoardSession.inputs` belonging to each session, not run). The code before OH-487 does the same. OH-499 does not cover it: there the session leaves the drawn board, and here it never does. A fix the reviewer tried: put the state fetch in `try/finally` at the three load sites in webui/static/emulator.js, with `reload()` in the `finally`; the refused load then made 1 pins request and 1 post. Done when a test reloads the running board with a refused state fetch and sees the bench posted once to the new session.

**Note 2026-12-25:** Waits for OH-161: the fix needs webui/static/emulator.js, which OH-161 (in progress) claims, so the claim check refuses it in this ticket's touches. Add it with `tickets.py set OH-503 --touch` once OH-161 is done.

**Note 2026-12-25:** Taken. webui/static/emulator.js is still OH-161's, so nothing is claimed. The fix is built and tested in a copy outside the repository, on origin/master and over OH-487's change and the patches waiting for the same file.

## Milestones

- [ ] A test runs the page's own emulator.js, board3d-panel.js and board3d.js, reloads the running board with a state fetch the server refuses, and sees the bench posted once to the new session; it fails on the code before
- [ ] The same holds for each of the three load sites (Load, a listed artefact, Build), and taking the fix out of any one fails the test
- [ ] A refused state fetch is still reported in the board panel, and a refused load still posts nothing
- [ ] The change applies over the patches waiting for webui/static/emulator.js, and tests/webui passes with it or fails only where its base does
- [ ] An opus reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its file, the patch in this ticket applies to origin/master and its tests pass from it
