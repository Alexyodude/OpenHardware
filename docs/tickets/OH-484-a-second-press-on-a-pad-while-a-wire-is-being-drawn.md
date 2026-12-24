---
id: OH-484
title: A second press on a pad while a wire is being drawn leaves the first wire on
  the bench
status: in-progress
priority: P2
owner: worker/oh-484
created: '2026-12-24'
---

Found in OH-475. `onPointerDown` in webui/static/board3d.js starts a wire and sets `view.dragging` without looking for a drag already running, and `onPointerUp` does not look at which pointer was lifted. Measured by running the page under node, with OH-475's patch applied: pointer 7 presses a pad, pointer 8 presses a pad, and pointer 7 lets go in mid-air. One wire is then left on the bench, joined to nothing, with no drag running, and it stays after pointer 8 lets go too. With one press, pointer 8 letting go ends pointer 7's drag. The review of OH-475 saw the same wire left on master's code. Two fingers on two pads of a touch screen would do it (reasoned, not tried on a device). Needs: a press during a drag starts no second wire, and only the pointer that began the drag moves or ends it. Done when a test in tests/webui/test_bench_drive.py does both with two pointer ids and fails on the code before; the `DRAG` probe in OH-475's patch drives the handlers. Files it needs: webui/static/board3d.js and tests/webui/test_bench_drive.py. OH-161 claims them now, so touches is empty and this waits for it. OH-475's patch gives the wire the id of its pointer, so take this after it.

**Note 2026-12-24:** Skipped by batch-oh-478, not started, and raised from P3 to P2. It needs webui/static/board3d.js and tests/webui/test_bench_drive.py, which OH-161 (in-progress) claims, so they could not be claimed here and nothing was changed. OH-475, whose patch the text above says to take it after, is blocked. Take it once OH-161 has given those two files back and OH-475 has landed.

**Note 2026-12-24:** Taken. webui/static/board3d.js and tests/webui/test_bench_drive.py are still OH-161's (in-progress, held by no session here), and OH-485 claims webui/static/board3d-panel.js, so nothing is claimed. The fix is built and tested in a copy outside the repository, on top of OH-475's patch, and kept here as a patch.

## Milestones

- [ ] A test in tests/webui/test_bench_drive.py presses a second pad with a second pointer while a wire is being drawn and finds one wire, still the first pointer's; it fails with OH-475's patch alone
- [ ] A test there finds that only the pointer that began the drag moves the wire's end or ends the drag, and it fails with OH-475's patch alone
- [ ] In Chromium, two touches on two pads leave no wire on the bench once both are lifted, and the board turns afterwards
- [ ] tests/webui passes with the change, or fails only where the code before does
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies over OH-475's on origin/master and its tests pass from it
