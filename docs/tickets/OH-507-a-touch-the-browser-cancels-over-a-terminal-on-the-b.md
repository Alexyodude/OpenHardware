---
id: OH-507
title: A touch the browser cancels over a terminal on the bench's 3D board joins the
  wire there
status: in-progress
priority: P2
owner: worker/oh-507
created: '2026-12-25'
---

Found in OH-501, which fixed the same thing in webui/static/scene3d.js. webui/static/board3d.js binds onPointerUp to pointercancel as well as pointerup, and onPointerUp does not look at the event's type, so a wire whose touch the browser cancels over a terminal is joined there. Read in the code; not run.

Needs: a cancelled drag discards the wire, gives the camera back and joins nothing. Done when a test cancels a wire over a terminal, fails on the code before and passes after.

Files it needs: webui/static/board3d.js and tests/webui/test_board3d.py. OH-161 claims board3d.js now, so touches is empty and this waits for it.

**Note 2026-12-25:** Skipped by batch OH-506..511. The pointercancel binding, the handler and the wire being dragged are all inside webui/static/board3d.js, which OH-161 (in progress) claims, so no change in an unclaimed file can discard the wire. Take this after OH-161 gives the file back; see OH-475 and OH-484, whose waiting patches change the same handlers.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

**Note 2026-12-25:** Taken. webui/static/board3d.js is still OH-161's (in-progress), so nothing is claimed. The fix is built and tested in a copy outside the repository, on top of OH-475's and OH-484's patches, and kept here as a patch.

## Milestones

- [ ] A test in tests/webui/test_bench_drive.py cancels a wire over a terminal and finds no wire, the camera given back and the pointer released; it fails with OH-475's and OH-484's patches alone
- [ ] A pointerup over the same terminal still joins the wire
- [ ] In Chromium, a touch cancelled over a terminal leaves no wire on the bench, and the board turns afterwards; before the change the wire is joined
- [ ] tests/webui passes with the change, or fails only where the code before does
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies over OH-475's and OH-484's on origin/master and its tests pass from it
