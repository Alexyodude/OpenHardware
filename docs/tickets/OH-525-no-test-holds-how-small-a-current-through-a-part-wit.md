---
id: OH-525
title: No test holds how small a current through a part with no model may be ignored
status: open
priority: P2
created: '2026-12-25'
---

Found in OH-516 by its reviewer; the line is OH-488's. `noMinimum` in webui/static/circuit.js ignores a part with no model that carries 1e-7 A or less, which is what a diode that is off can leak. Raise that to 1e-4 and all of tests/webui/test_circuit.py still passes, while 20,000 random benches give 162 currents, each said as a minimum, that a real value for the part would undercut. Needs: a bench in the tests where the part with no model carries between 1e-7 and 1e-4 A and the part beside it must not be given a current. Done when a test in tests/webui/test_circuit.py fails with 1e-4 and passes with 1e-7. Take it after OH-516. Files it needs: tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-25:** Found by OH-516's reviewer on the patches that stand on OH-471's: the floor can also let a false "at least" through, so 1e-7 A may be wrong as well as untested. On the Uno supply, with a pull-up of 20 to 50 kohm: 13 an input with its pull-up on, 1 ohm from 3V3 to 13, and a buzzer with no model across the 1 ohm. The 1 ohm is told "at least 0.03 mA through it; too little to draw as lit". With 0.002 ohm where the buzzer is it carries next to nothing, as the 1 ohm leaves so few volts across the stand-in that it carries under 1e-7 A. It needs a resistance under about 10 ohm across the part with no model, and gives no `amps` and no verdict there. Judging the volts across the stand-in, or a floor just above what the solver leaves of 0, would close it. The same bench belongs in the test.

**Note 2026-12-25:** Skipped by batch-oh-524 and set P2, nothing changed. noMinimum is not on origin/master (no match in webui/static/circuit.js): it arrives with OH-488's patch, which waits for OH-161, so no test can be shown to fail at 1e-4 and pass at 1e-7 yet, in test_circuit.py (claimed by OH-161) or in a new file. It becomes one test once OH-488 is in.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
