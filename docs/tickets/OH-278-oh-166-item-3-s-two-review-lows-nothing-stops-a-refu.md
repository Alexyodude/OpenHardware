---
id: OH-278
title: 'OH-166 item 3''s two review LOWs: nothing stops a refusal draining without
  close=True'
status: open
priority: P2
created: '2026-12-03'
---

Left by the last confirm review of OH-166 item 3 (merged at 333ce38), filed when OH-166 closed. Both are in webui/emulator_server.py, which OH-161 claims; this ticket declares no touches because a second open claim on that file fails tools/check_ticket_claims.py, so take it once OH-161 is done and claim the file then.

1. Nothing structural stops a future refusal that drains the body with _discard_body and answers without close=True, which is the keep-alive Origin bypass OH-166 closed: a refused request's body parsed as the next request. A tripwire at the top of _discard_body, or one reply-close-then-drain helper that every refusal goes through.
2. _send's own self.close_connection = True is redundant with send_header('Connection', 'close').

Done when a refusal that forgets to close fails a test, shown red by adding one, and _send closes a connection in one way only, with its tests still passing.

**Note 2026-12-20:** Skipped in a batch run: its fix is in webui/emulator_server.py, which OH-161 (in-progress) claims, and a second open claim on that file fails check_ticket_claims. Take it once OH-161 is done.
