---
id: OH-358
title: The bridge refuses a non-loopback bind only once websockets imports, so without
  it the refusal is a ModuleNotFoundError
status: done
priority: P3
created: '2026-12-14'
touches:
- webui/bridge.py
---

Found 2026-12-14 running the full suite in a checkout with pytest and PyYAML but no websockets. webui/bridge.py's serve() imports websockets first and checks bind against LOOPBACK second, so tests/webui/test_binding_a_non_loopback_interface_is_refused fails with ModuleNotFoundError rather than BridgeError: the one refusal the bridge exists to make depends on an optional import it does not need. Done when: serve() refuses a non-loopback bind before importing websockets, and that test, red without websockets on the old order, is green without it.

**Note 2026-12-14:** Done 2026-12-14: serve() checks LOOPBACK before importing websockets. In a checkout without websockets, test_binding_a_non_loopback_interface_is_refused was red on the old order (the full suite's one failure: 1 failed, 3032 passed, 720 skipped) and is green now; tests/webui/test_bridge.py 14 passed; python tools/checkall.py --quiet: all 12 checks pass.
