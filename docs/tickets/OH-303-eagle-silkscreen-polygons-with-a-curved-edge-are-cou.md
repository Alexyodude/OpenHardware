---
id: OH-303
title: EAGLE silkscreen polygons with a curved edge are counted and not drawn
status: open
priority: P2
created: '2026-12-03'
---

Split out of OH-262 (2026-12-03). An EAGLE silkscreen <polygon> with a curved edge -- a vertex carrying a `curve` attribute -- is counted as `polygon` by tools/eagle.py's _ink and not drawn. One per SparkFun board: the open-source-hardware gear on the Pro Micro ESP32-C3, the Qwiic Pocket ESP32-C6 and the Thing Plus ESP32-C6. The fix flattens each curved edge with eagle.arc_points, as OH-262 does for curved wires, and draws the result as a Fill.

Paths it will want, claimed when it is started rather than now because open tickets may not share a claim: tools/eagle.py and tests/rules/test_eagle.py (held by OH-262 until it lands); tests/rules/test_compose_board_3d.py, which pins {"polygon": 1} for those boards near line 3314 (held by OH-199).

Done when: no fetched EAGLE board leaves a `polygon` unread on its ink layers, and the composer's pin is moved to match.
