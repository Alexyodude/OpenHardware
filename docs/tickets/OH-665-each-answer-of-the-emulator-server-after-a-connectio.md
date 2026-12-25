---
id: OH-665
title: Each answer of the emulator server after a connection's first takes 41 ms,
  and answers overtake each other
status: open
priority: P1
created: '2026-12-26'
---

Found while OH-662 was fixed. Measured on 2026-12-26 on webui/emulator_server.py as on master, over loopback on Linux: on one connection kept open, 199 of 200 `GET /api/state` took over 30 ms, with a median of 41 ms, for 1 byte of memory and for 256. With Nagle's algorithm off (`disable_nagle_algorithm = True` on the server's own request handler, set by the measuring script) none of 200 did, with a median of 0.4 ms. Each was measured twice, in turn.

`_send` writes an answer in two parts: `end_headers` flushes the headers, and `self.wfile.write(body)` sends the body. Nagle's algorithm holds the second small write until the first is acknowledged, and Linux delays that acknowledgement by about 40 ms. The connection's first answer is not held.

Two things follow. A page that asks for one thing after another, as the 8086's Run and Step do, spends most of its time waiting: a redraw during a run asks twice. And a browser has several connections open, so an answer that is held on one can arrive after a later answer on another. OH-626, OH-642 and OH-662 each mend something in the page that such an overtaking makes likely. Turning Nagle's algorithm off makes it rare and not impossible, so those are still needed.

The likely fix is `disable_nagle_algorithm = True` on the handler class, or one write of headers and body together. webui/bridge.py was not looked at.

The fix needs webui/emulator_server.py, which OH-161 claims. No claim is made here, because the claim check allows a file one open ticket.

Done when a test asks the server for several answers on one connection and finds none held, by the socket's option or by the writes the handler makes and not by a time limit a busy machine can miss; and that it fails without the fix.

**Note 2026-12-26:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
