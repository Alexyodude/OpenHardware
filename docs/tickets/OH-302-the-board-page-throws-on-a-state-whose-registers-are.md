---
id: OH-302
title: The board page throws on a state whose registers are empty, which a host fault
  reading them now answers
status: open
priority: P2
created: '2026-12-03'
touches:
- tests/webui/test_board_page_faults.py
---

Since OH-230, GET /api/board/state answers a host fault reading the registers with registers: [], flags: [] and pc: null, a faults entry, and a listing whose note says why there is no pc. renderBoardState in webui/static/emulator.js (line 1215 when filed) does state.registers.find(r => r.name === 'pc') and reads .value from the result, which is undefined on that reply, so the page throws and shows none of the sections that did arrive. It should draw the registers panel as unread with the fault's why, and show state.faults somewhere a reader looks (status line or each section's own note). Evidence: tests/webui/test_board_state_fault.py::test_a_register_read_that_faults_leaves_no_pc_to_list_from builds that reply on both cores.

**Claims only its test yet.** Its fix needs `webui/static/emulator.js` (held by OH-161); two open tickets may not claim one file (rules/ticket-claims.md §2), so whoever takes this adds it with `tickets set --touch` once OH-161 is done.
