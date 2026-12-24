---
id: OH-509
title: The MCP9808 model cites its 6.0 V absolute maximum to the wrong page
status: open
priority: P3
created: '2026-12-25'
---

Found while fixing OH-492. `webui/devices/mcp9808.py` gives the MCP9808's 6.0 V absolute maximum as DS25095A p.2, twice: in the docstring of `hold` and in the refusal it raises for a VDD above 5.5 V, which a user reads. The datasheet states it on p.3, under Absolute Maximum Ratings, on the same page as the 2.7 V to 5.5 V operating range the same sentence cites correctly.

What would be right: both say p.3. Open DS25095A and check the page before changing it, and look for a test that quotes the message. The fix needs only `webui/devices/mcp9808.py`, and OH-161 claims that file while it is open, so this ticket names no touches: take it once OH-161 is done, and claim the file then.
