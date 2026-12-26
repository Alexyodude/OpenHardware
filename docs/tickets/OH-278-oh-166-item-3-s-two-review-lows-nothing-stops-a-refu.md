---
id: OH-278
title: 'OH-166 item 3''s two review LOWs: nothing stops a refusal draining without
  close=True'
status: blocked
priority: P2
created: '2026-12-03'
---

Left by the last confirm review of OH-166 item 3 (merged at 333ce38), filed when OH-166 closed. Both are in webui/emulator_server.py, which OH-161 claims; this ticket declares no touches because a second open claim on that file fails tools/check_ticket_claims.py, so take it once OH-161 is done and claim the file then.

1. Nothing structural stops a future refusal that drains the body with _discard_body and answers without close=True, which is the keep-alive Origin bypass OH-166 closed: a refused request's body parsed as the next request. A tripwire at the top of _discard_body, or one reply-close-then-drain helper that every refusal goes through.
2. _send's own self.close_connection = True is redundant with send_header('Connection', 'close').

Done when a refusal that forgets to close fails a test, shown red by adding one, and _send closes a connection in one way only, with its tests still passing.

**Note 2026-12-20:** Skipped in a batch run: its fix is in webui/emulator_server.py, which OH-161 (in-progress) claims, and a second open claim on that file fails check_ticket_claims. Take it once OH-161 is done.

**Note 2026-12-20:** Skipped again (2026-12-20 run): webui/emulator_server.py is still claimed by OH-161 (in-progress), and both items are edits to that file only; a red-only test in a new file would fail master's pytest until the file is free, so nothing lands early. Design for the taker, checked against CPython's http.server: (1) at the top of _discard_body, raise (not assert, which -O strips) unless self.close_connection is True; every current caller (the Origin 403, the non-/api/ 404, the 413) sends with close=True first, so only a future refusal that forgets trips it; red test: a Handler subclass whose refusal sends without close and then drains must raise, or answer 500, instead of reading the next request. (2) drop line 'self.close_connection = True' in _send: BaseHTTPRequestHandler.send_header('Connection', 'close') already sets close_connection = True, so the existing keep-alive Origin-bypass tests in tests/webui/test_board_run.py should stay green unchanged. Consider setting this ticket blocked on OH-161 so it stops being handed out.

**Note 2026-12-20:** Blocked only on OH-161's claim on webui/emulator_server.py; nothing else stands in the way. Reopen once OH-161 is done (set by the owner, 2026-12-20; the file is not to be borrowed from OH-161).

**Note 2026-12-27:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/emulator_server.py, and nothing new has been written on the ticket since 2026-12-20. The sweep rechecks it on 2027-01-03; if that is not what blocks it, add a note saying what does.
