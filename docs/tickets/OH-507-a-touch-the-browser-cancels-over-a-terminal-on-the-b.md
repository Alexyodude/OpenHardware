---
id: OH-507
title: A touch the browser cancels over a terminal on the bench's 3D board joins the
  wire there
status: open
priority: P2
created: '2026-12-25'
---

Found in OH-501, which fixed the same thing in webui/static/scene3d.js. webui/static/board3d.js binds onPointerUp to pointercancel as well as pointerup, and onPointerUp does not look at the event's type, so a wire whose touch the browser cancels over a terminal is joined there. Read in the code; not run.

Needs: a cancelled drag discards the wire, gives the camera back and joins nothing. Done when a test cancels a wire over a terminal, fails on the code before and passes after.

Files it needs: webui/static/board3d.js and tests/webui/test_board3d.py. OH-161 claims board3d.js now, so touches is empty and this waits for it.

**Note 2026-12-25:** Skipped by batch OH-506..511. The pointercancel binding, the handler and the wire being dragged are all inside webui/static/board3d.js, which OH-161 (in progress) claims, so no change in an unclaimed file can discard the wire. Take this after OH-161 gives the file back; see OH-475 and OH-484, whose waiting patches change the same handlers.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
