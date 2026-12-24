---
id: OH-474
title: A part that reaches an unknown pin through a resistor is told no current flows
status: open
priority: P3
created: '2026-12-24'
---

Found in OH-460. webui/static/circuit.js marks a part as one it cannot answer for only when the part is wired straight to a pad whose state is unknown. One resistor further on it is given an answer instead. Measured with `analyse` under node: A0 unknown, R1 from A0 to R2, R2 to GND. R2 is told "no current: both its leads are at the same voltage", which nobody knows. Needs: a part whose voltage depends on an unknown pad says so, however many parts lie between, while a part whose own two nodes are held by rails keeps its answer. Done when a test in tests/webui/test_circuit.py gives that circuit and R2 gives the unknown pad as its reason, and it fails on the code before. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py. OH-161 claims them now, so touches is empty and this waits for it.
