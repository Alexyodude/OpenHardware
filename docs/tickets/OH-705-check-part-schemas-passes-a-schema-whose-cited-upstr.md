---
id: OH-705
title: check_part_schemas passes a schema whose cited upstream line no longer holds
  the preferences
status: blocked
priority: P3
created: '2027-01-01'
---

From MOI-3621. Each schema in webui/parts/schemas/ cites the upstream line its field order was read from, and tools/check_part_schemas.py checks that the file exists and is at least that long. It does not look at the line. When upstream's rename broke the citations (OH-703), none of the 12 pointed at its `prefs` line any more, and the check had been green on all of them until then. All 12 were right at upstream bc0fe3ad, its newest commit on 2026-08-12.

What matters is the field order: a part's saved preferences are a list of values by position. If upstream adds or moves one, the schema is wrong, pins get wired to the wrong field, and no check says so. Today the order still agrees in all 12 (read by hand on 3c4f1cf9).

THE CHANGE. Each schema also stores the argument list of the part's preferences write (`sprintf(prefs, ...)` or `snprintf(prefs, ...)`), and check_part_schemas.py compares it with upstream's, found by pattern and not by line. A field added, removed or moved upstream then fails; a line that only moved does not. tests/rules/test_check_part_schemas.py gains both cases.

TURNED DOWN: failing when the cited line does not hold the call. It goes red on harmless edits above it and invites changing the number without reading. Counting the fields alone misses two that swapped places.

Waits for OH-703, which corrects the 12 lines.

**Note 2027-01-01:** Blocked: it waits on OH-703 to be done. Then set it open and add webui/parts/schemas/*.json, tools/check_part_schemas.py and tests/rules/test_check_part_schemas.py to its touches before editing.
