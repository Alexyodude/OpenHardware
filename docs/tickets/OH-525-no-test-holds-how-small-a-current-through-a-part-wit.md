---
id: OH-525
title: No test holds how small a current through a part with no model may be ignored
status: open
priority: P3
created: '2026-12-25'
---

Found in OH-516 by its reviewer; the line is OH-488's. `noMinimum` in webui/static/circuit.js ignores a part with no model that carries 1e-7 A or less, which is what a diode that is off can leak. Raise that to 1e-4 and all of tests/webui/test_circuit.py still passes, while 20,000 random benches give 162 currents, each said as a minimum, that a real value for the part would undercut. Needs: a bench in the tests where the part with no model carries between 1e-7 and 1e-4 A and the part beside it must not be given a current. Done when a test in tests/webui/test_circuit.py fails with 1e-4 and passes with 1e-7. Take it after OH-516. Files it needs: tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.
