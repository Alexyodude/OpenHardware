---
id: OH-530
title: The SAMD21's absolute maximum table is cited to page 906 and is on page 907
status: in-progress
priority: P3
owner: worker/batch-oh-530
created: '2026-12-25'
touches:
- webui/boards/samd21.py
- tests/cortexm0/test_board_samd21.py
---

`SUPPLY["cited"]["absolute_amps"]` in `webui/boards/samd21.py` says `DS40001882L Table 37-2 on page 906`. In that edition Table 37-2, Absolute Maximum Ratings, and its note 1, which the citation quotes, are on page 907; page 906 is the page before. Read in the PDF on 2026-12-25 while taking the pad's VPIN row from the same table for OH-510, whose patch cites page 907.

The fix is the one number. OH-510's waiting patch adds a key elsewhere in the same `SUPPLY`, so either may land first.
