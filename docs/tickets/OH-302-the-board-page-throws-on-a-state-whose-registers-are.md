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

**Note 2026-12-03:** Not started; blocked on two things, neither settled here. (1) webui/static/emulator.js is still OH-161's (in-progress). A lend like OH-298's (dropping it from OH-161's touches) was refused in this session as loosening another ticket's claim without the owner, so this waits for OH-161 to finish or for the owner to approve a lend. (2) The reply this ticket describes is not on origin/master (66668b0) or any local ref: BoardSession.state in webui/api.py has no faults key and tests/webui/test_board_state_fault.py does not exist. OH-230 is in-progress and its note says it lands only once api.py can be claimed, so the keys of a faults entry are not fixed yet. Proposed fix, once both clear: renderBoardState finds pc without throwing; an empty registers list draws one note row in #registers giving the registers fault's why; state.faults is shown in #detail under Disassembly, which only the 8086 writes; runLine and stepLine say 'pc unread' rather than 'pc 0x...' when there is no pc. Test: the real renderBoardState under node with the fake DOM tests/webui/test_board_session_fault.py uses, on OH-230's reply; today it throws a TypeError.

**Note 2026-12-03 (later):** (2) has cleared: OH-230 is done, and a faults entry is {section, why} (webui/api.py BoardSession.state, `faulted`), with tests/webui/test_board_state_fault.py on origin/master. Still blocked on (1) alone: the lend of webui/static/emulator.js was put to the owner and not answered, so it is not redone; this waits for OH-161 to finish or for the owner to approve the lend.

**Note 2026-12-03:** Waits on OH-161 (owner's ruling 2026-12-03): OH-161's claim on webui/static/emulator.js is not to be freed or edited, so this is not taken again until OH-161 is done or no longer claims that file. Status stays blocked; the tickets tool has no field naming one ticket's dependency on another (docs/tickets/README.md, tools/tickets.py STATUSES), so this note is the record. Whoever takes it next: check OH-161 first, then tickets set OH-302 --touch webui/static/emulator.js, and build the fix proposed above against OH-230's faults entries ({section, why}).

**Note 2026-12-25:** Still waiting, per MOI's blocked sweep: it waits on OH-536 to stop claiming webui/static/emulator.js, and nothing new has been written on the ticket since 2026-12-03. The sweep rechecks it on 2027-01-01; if that is not what blocks it, add a note saying what does.

**Note 2026-12-29:** Reopened by MOI's blocked sweep: the files it waited on are no longer claimed: nobody claims webui/static/emulator.js.

**Note 2026-12-29:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
