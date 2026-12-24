---
id: OH-509
title: The MCP9808 model cites its 6.0 V absolute maximum to the wrong page
status: in-progress
priority: P2
owner: worker/oh-509
created: '2026-12-25'
---

Found while fixing OH-492. `webui/devices/mcp9808.py` gives the MCP9808's 6.0 V absolute maximum as DS25095A p.2, twice: in the docstring of `hold` and in the refusal it raises for a VDD above 5.5 V, which a user reads. The datasheet states it on p.3, under Absolute Maximum Ratings, on the same page as the 2.7 V to 5.5 V operating range the same sentence cites correctly.

What would be right: both say p.3. Open DS25095A and check the page before changing it, and look for a test that quotes the message. The fix needs only `webui/devices/mcp9808.py`, and OH-161 claims that file while it is open, so this ticket names no touches: take it once OH-161 is done, and claim the file then.

**Note 2026-12-25:** Skipped by the OH-506 batch on 2026-12-25: waits for OH-161, which is in progress and claims webui/devices/**, where the fix is (webui/devices/mcp9808.py). Nothing was changed. tests/webui/test_mcp9808.py asserts on the refusal message and is the place for the page test.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository

## Milestones

- [ ] The page that states the 6.0 V maximum is read in DS25095A itself, by the page number printed on it
- [ ] Every other p.2, p.3 and p.4 citation in webui/devices/mcp9808.py is checked against the same copy
- [ ] The refusal for a VDD above 5.5 V and the docstring of `hold` both cite p.3, held by a test in tests/webui/test_mcp9808.py that fails on the code before
- [ ] tests/webui/test_mcp9808.py and the tests that drive the part pass with the change
- [ ] A reviewer who did not write the change approves it
- [ ] The change is on origin/master, or, while OH-161 claims its files, the patch in this ticket applies to origin/master and its tests pass from it
