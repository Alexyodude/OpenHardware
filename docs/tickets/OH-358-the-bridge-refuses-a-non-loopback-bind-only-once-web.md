---
id: OH-358
title: The bridge refuses a non-loopback bind only once websockets imports, so without
  it the refusal is a ModuleNotFoundError
status: open
priority: P3
created: '2026-12-14'
touches:
- webui/bridge.py
---

Found 2026-12-14 running the full suite in a checkout with pytest and PyYAML but no websockets. webui/bridge.py's serve() imports websockets first and checks bind against LOOPBACK second, so tests/webui/test_binding_a_non_loopback_interface_is_refused fails with ModuleNotFoundError rather than BridgeError: the one refusal the bridge exists to make depends on an optional import it does not need. Done when: serve() refuses a non-loopback bind before importing websockets, and that test, red without websockets on the old order, is green without it.
