---
id: OH-489
title: A second finger in the 3D wiring view takes over the wire, and the first finger's
  drop joins the wrong pin
status: in-progress
priority: P2
owner: worker/oh-489
created: '2026-12-24'
touches:
- webui/static/scene3d.js
- tests/webui/test_scene3d_drag.py
---

Found in OH-484, which fixes the same thing on the other bench. This is the "3D wiring" view of the PICSimLab bridge page (webui/static/app.js draws it with webui/static/scene3d.js). In `_bindPointer` a press on a part's pin sets `this.drag` without looking for a drag already running, and the move and lift handlers never look at which pointer the event came from. Run under node with the page's own handlers: pointer 7 presses pin A, pointer 8 presses pin B, and pointer 7 lifts over header pin 3. The page then joins B to pin 3, which is not the pin that finger pressed, A keeps its highlight, and pointer 8 is still captured. With one press, another pointer's move or lift drives the wire too. Two fingers on a touch screen would do it (reasoned, not tried on a device or in a browser). Needs: a press during a drag starts no second one, and only the pointer that began the drag moves or ends it. Done when a test with two pointer ids fails on the code before and passes after. The `isBystander` guard in OH-484's patch is the shape to copy; here `this.drag` has to be given its pointer's id first.

## Milestones

tools/tickets.py has no milestone command, so they are kept here.

- [x] A test in tests/webui/test_scene3d_drag.py drives the page's own scene3d.js under node: pointer 7 presses pin A, pointer 8 presses pin B, pointer 7 lifts over a header pin, and A is what is joined; it fails on the code before
- [x] A test there finds that another pointer's move, lift or cancel neither moves nor ends the wire, and that the canvas holds no pointer and no pin keeps its highlight once the drag is over; it fails on the code before
- [x] Taking out any one of the guards fails one of those tests
- [x] In Chromium, two touches on two pins of the 3D wiring view join only the pin the first one pressed, and the camera turns afterwards
- [x] tests/webui and tools/checkall.py pass with the change, or fail only where master does

## Notes

- **What changed.** `this.drag` carries the id of the pointer that began it. A press during a drag starts nothing, and a move, lift or cancel from another pointer is ignored. The shape is OH-484's, written as one comparison instead of a helper.
- **What was run.** Both tests fail on master's scene3d.js. Taking out the press guard fails the first, and taking out the move or the lift guard fails the second. In Chromium, on the real index.html with a stub model and no bridge, two CDP touches on two pins joined only the first one's pin whichever lifted first, and a drag on the bench turned the camera afterwards; master joined the second one's pin and left the first lit. It was not tried on a physical touch screen.
- **Also mended.** On master a finger already turning the camera ended the wire when it lifted. It no longer does.
- tests/webui, tests/rules and the core suites pass. Of the rows in tools/checkall.py, check_layering, check_board_contract and check_part_schemas were SKIPPED, having no PICSimLab source here; the others pass.
- An architect review (sonnet) approved it.
- **Left for its own ticket:** a touch the browser cancels over a header pin is joined as if dropped there. That was so before. It is filed once this ticket is done, because the claim check refuses a second claim on scene3d.js until then.
