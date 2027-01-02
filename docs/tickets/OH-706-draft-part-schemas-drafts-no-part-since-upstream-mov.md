---
id: OH-706
title: draft_part_schemas drafts no part since upstream moved to snprintf
status: blocked
priority: P3
created: '2027-01-01'
touches:
- tests/rules/test_draft_part_schemas.py
---

From MOI-3621. tools/draft_part_schemas.py drafts a part's schema from upstream's source. On upstream 3c4f1cf9 it drafts none of the 64 parts: each is skipped as "does not use the `sprintf(prefs, \"...\", ...)` shape". Upstream went from `sprintf(prefs, "..."` to `snprintf(prefs, sizeof(prefs), "..."` in b28748679 (2026-12-06), and the pattern `_SPRINTF` reads only the first.

THE CHANGE. `_SPRINTF` reads both shapes. Such a pattern, tried in memory, drafts 60 parts, and all 12 that have a schema get as many fields as it has; DS18B20, Jumper Wires, LCD ili9341 and D. Transfer Function are left to do by hand. No test runs this tool today, so add one, tests/rules/test_draft_part_schemas.py: a small source of each shape gives the same draft, and on the upstream checkout at least the 12 parts that have a schema are drafted with as many fields as the schema has.

Waits for OH-703, which makes the tool look for .cpp files; without it, it finds no source at all.

**Note 2027-01-01:** Blocked: it waits on OH-703 to be done and to stop claiming tools/draft_part_schemas.py. Then set it open and add that file to its touches before editing.
