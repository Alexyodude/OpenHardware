---
id: OH-665
title: Each answer of the emulator server after a connection's first takes 41 ms,
  and answers overtake each other
status: blocked
priority: P1
owner: worker/oh-665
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

**Note 2026-12-26:** Taken. OH-161 claims webui/emulator_server.py, so nothing is claimed here. The fix is built and tested in a copy outside the repository and goes into this ticket as a patch.

## Milestones

- [x] 1. A test asks the server for several answers on one connection and finds Nagle's algorithm off on that connection's socket at each of them. It uses no time limit, and it fails without the fix.
- [x] 2. The ticket's own measurement, run with the fix and without it: with it, no answer after the first is held for 30 ms.
- [x] 3. webui/bridge.py is looked at, and what is found is written here.
- [x] 4. The whole of tests/webui passes with the fix, or fails only where that fails without it.
- [x] 5. An opus reviewer who did not write it, and Codex, approve the change.

## The fix

`disable_nagle_algorithm = True` on `Handler` in webui/emulator_server.py. Python then sets TCP_NODELAY on each connection as it is taken, before the first request is read, so it covers every write on it: `_send`, the standard library's own error answers and the 100 Continue.

The two other ways were tried by the reviewer and are worse:

- One write of headers and body cures `_send` only. The standard library's `send_error` also writes in two parts.
- A buffered `wfile` keeps the 100 Continue in the buffer while the handler waits for the body, and a refusal sent before `_discard_body` arrives after 5 s instead of at once.

The new test, tests/webui/test_answers_not_held.py, makes three requests on one connection and asks that connection's socket for TCP_NODELAY as each is answered. It needs no core and no node.

### What was checked

- The new test passes with the fix, and fails with its one line taken out.
- The ticket's own measurement, 200 `GET /api/state` on one connection, for 1 byte and for 256, each twice. Without the fix, 199 of 200 took over 30 ms each time, with a median of 41 ms. With it, none did, with a median of 0.3 to 0.4 ms and a longest of 1.6 ms.
- The whole of tests/webui: 1124 passed, 353 skipped, 9 expected failures, none failed. Without the fix and its test it is 1123, 353 and 9. The skips are for tools and builds this copy does not have.
- check_licenses, check_banned_symbols, check_deltas and check_board_claims pass. ruff finds nothing in the new test, and in webui/emulator_server.py the same 7 as before the change.
- An opus reviewer who did not write it approved a2cbfff3, and so did Codex. Codex saw it before its last change, which only reworded the comment and the docstring as Codex asked. Codex was run by hand with `codex exec`, read-only, because the moi-duel skill is not on this machine.

### webui/bridge.py

Nothing to mend there. Its server is asyncio's, which turns Nagle's algorithm off itself. A running bridge, against the stub simulator, had TCP_NODELAY on both for a page's HTTP request and for the websocket. It also closes the connection after each HTTP answer.

### What it does not cover

- An answer can still be overtaken by one on another connection, though rarely now. OH-626, OH-642 and OH-662 are still needed.
- Only Linux was run. The test asks for any value but 0, since a system may answer something other than 1.

### To land it

1. Check that no other ticket claims webui/emulator_server.py (`tickets.py owner` on it; on 2026-12-26 OH-161 does), then `tickets.py set OH-665 --touch webui/emulator_server.py tests/webui/test_answers_not_held.py`.
2. Cherry-pick the local branch `oh-665-owner`, a2cbfff3, or take the patch out of this file and `git apply --3way` it.
3. Build the cores with `python tools/build_core.py`, run tests/webui, then `python tools/checkall.py`.

It can go in before or after the other patches waiting for that file. It goes on without conflict over `oh-455-over-547`, where the new test passes, and its change to webui/emulator_server.py also applies on `oh-455-owner` and `oh-455-over-528`.

## The patch

```diff
diff --git a/tests/webui/test_answers_not_held.py b/tests/webui/test_answers_not_held.py
new file mode 100644
index 00000000..35be26e8
--- /dev/null
+++ b/tests/webui/test_answers_not_held.py
@@ -0,0 +1,46 @@
+# OpenHardware - Nagle's algorithm is off where the emulator server answers.
+#
+# SPDX-License-Identifier: MIT
+# Copyright (c) 2026 the OpenHardware authors. See LICENSE.
+"""Nagle's algorithm is off on every connection the emulator server answers on.
+
+An answer is two writes, headers then body. Nagle's algorithm can hold the body
+until the client has acknowledged the headers, and Linux can delay that by about
+40 ms. Nearly every answer after a connection's first was that late (OH-665).
+
+The test asks the socket rather than a clock: a busy machine can be late too.
+"""
+
+import http.client
+import socket
+import threading
+
+from webui import emulator_server
+
+
+def test_no_answer_on_a_kept_open_connection_is_held():
+    # The samples need no 8086, so no core has to be built.
+    server = emulator_server.build_server("127.0.0.1", 0, session=object())
+    seen = []
+
+    class Watched(server.RequestHandlerClass):
+        def _send(self, *args, **kwargs):
+            seen.append((self.client_address, self.connection.getsockopt(
+                socket.IPPROTO_TCP, socket.TCP_NODELAY)))
+            super()._send(*args, **kwargs)
+
+    server.RequestHandlerClass = Watched
+    threading.Thread(target=server.serve_forever, daemon=True).start()
+    client = http.client.HTTPConnection(*server.server_address, timeout=30)
+    try:
+        for _ in range(3):
+            client.request("GET", "/api/samples")
+            client.getresponse().read()
+    finally:
+        client.close()
+        server.shutdown()
+        server.server_close()
+
+    assert len(seen) == 3
+    assert len({address for address, _ in seen}) == 1, "one connection, kept open"
+    assert all(nodelay for _, nodelay in seen), seen
diff --git a/webui/emulator_server.py b/webui/emulator_server.py
index ef3b0b30..6932739c 100644
--- a/webui/emulator_server.py
+++ b/webui/emulator_server.py
@@ -906,6 +906,10 @@ class Handler(http.server.BaseHTTPRequestHandler):
 
     protocol_version = "HTTP/1.1"
     server_version = SERVER_NAME
+    #: `_send` writes the headers and then the body. Nagle's algorithm can hold
+    #: the body until the client acknowledges the headers, and Linux can delay
+    #: that by about 40 ms. It did for nearly every answer measured (OH-665).
+    disable_nagle_algorithm = True
 
     def log_message(self, fmt: str, *args: object) -> None:
         """Quiet by default. The default handler writes a line per request to
```

**Note 2026-12-26:** Blocked on OH-161, which claims webui/emulator_server.py. The fix is written, tested and approved: local branch `oh-665-owner`, commit a2cbfff3, files webui/emulator_server.py and tests/webui/test_answers_not_held.py. Nothing is left to do here until that file is free; then follow "To land it".

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/emulator_server.py, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.

**Note 2027-01-02:** Still waiting, per MOI's blocked sweep: it waits on OH-161 to stop claiming webui/emulator_server.py, and nothing new on that has been written on the ticket since 2026-12-26. The sweep rechecks it on 2027-01-09; if that is not what blocks it, add a note saying what does.
