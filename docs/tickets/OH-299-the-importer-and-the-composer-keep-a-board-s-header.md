---
id: OH-299
title: The importer and the composer keep a board's header pads by one rule (OH-218's
  item 5)
status: open
priority: P2
created: '2026-12-03'
---

Split from OH-218, which could not do this because OH-199 holds tools/compose_board_3d.py.

`stated_header_pads` in tools/compose_board_3d.py approximates which pads tools/import_board.py keeps: the importer keeps through-hole pads, one per number and net, and every pad with no net; the composer keeps the SMD pads of header elements and drops a castellated half-hole with no net beside a whole hole. No current board differs, and a future one that did would be refused on the page, not misplaced. Derive both from one rule, so the board file's pads and the model's stated header pads cannot disagree.

Note that OH-218 changed the importer's FOOTPRINT reader (a .kicad_mod): it now keeps every SMD pad whose number has no through-hole pad, besides the through-hole pads. The composer reads board files (.kicad_pcb, .brd), so that change does not reach it, but whichever rule is shared should be checked against both readers.

Done when one function decides which pads are a board's header pads for both tools, and a test fails if either tool keeps a pad the other does not.

**Claims nothing yet.** Its fix needs `tools/compose_board_3d.py` (held by OH-199), `tools/import_board.py` (held by OH-218); two open tickets may not claim one file (rules/ticket-claims.md §2), so whoever takes this adds them with `tickets set --touch` once their holders are done.

**Note 2026-12-20:** Skipped by the OH-297 batch 2026-12-20: its fix needs tools/compose_board_3d.py, claimed by in-progress OH-199 (rules/ticket-claims.md section 2). Take it once OH-199 is done.
