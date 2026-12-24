---
id: OH-475
title: Clearing the page's bench while a wire is being drawn leaves the board unable
  to turn
status: in-progress
priority: P2
owner: worker/oh-475
created: '2026-12-24'
---

Found in OH-460. A press on a pad sets `view.controls.enabled = false` and captures the pointer, and `onPointerUp` gives both back. `clearBench` in webui/static/board3d.js sets `view.dragging = null` without doing either, so when the bench is cleared in the middle of a drag, `onPointerUp` returns early and the picture can no longer be turned. It does so before OH-460's patch as well. That patch gives the same two back for a held button, in `letGo`. Done when a test in tests/webui/test_bench_drive.py clears the bench in the middle of a drag and finds the controls enabled and the pointer released, and it fails on the code before. Files it needs: webui/static/board3d.js and tests/webui/test_bench_drive.py. OH-161 claims them now, so touches is empty and this waits for it.

**Note 2026-12-24:** Skipped by batch-oh-472 and set open at P2. It needs webui/static/board3d.js and tests/webui/test_bench_drive.py, which OH-161 (in progress) still claims on origin/master. Nothing was changed. Take it once OH-161 gives those files up.

**Note 2026-12-24:** Taken. webui/static/board3d.js and tests/webui/test_bench_drive.py are still OH-161's (in-progress, held by no session here), and OH-479 claims webui/static/board3d-panel.js, so nothing is claimed. The fix is built and tested in a copy outside the repository and kept here as a patch.

## Milestones

- [ ] A test in tests/webui/test_bench_drive.py presses a pad, clears the bench in the middle of the drag, and finds the controls enabled and the pointer released; it fails on master's board3d.js
- [ ] A drag that ends by itself, on a terminal or in mid-air, still gives both back once, and a clear with no drag running releases nothing
- [ ] In Chromium, a board whose bench was cleared in the middle of a drag turns again, and does not turn before the change
- [ ] tests/webui passes with the change, or fails only where master does
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master and its tests pass from it
