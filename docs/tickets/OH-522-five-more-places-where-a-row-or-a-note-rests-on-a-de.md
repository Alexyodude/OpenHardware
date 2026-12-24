---
id: OH-522
title: Five more places where a row or a note rests on a destroyed part and does not
  say so
status: open
priority: P2
created: '2026-12-25'
---

Found in OH-504, whose patch re-solves the bench with the destroyed parts failed open and failed short, and says so on a live part whose row would change. Five places it does not reach, all measured under node with that patch on an Uno supply (5 V, 40 ohm source, 40 mA absolute maximum) with bare 2.2 V LEDs (30 ohm, 30 mA absolute maximum). The first matters most, because it destroys a part.

1. **A live part can be destroyed by a circuit that rests on a destroyed one.** 13 high, a destroyed LED the wrong way round across 13 and GND, a live LED from 13 to GND: the live one is told "Destroyed: at least 40 mA through a part whose absolute maximum is 30 mA ...", which latches. With the destroyed one in place as 1 ohm the live one carries nothing. The verdict's reason does not say what it assumes. The same is so with OH-491's patch alone.
2. **Two destroyed parts that failed in different ways are not tried.** 13 high, destroyed LEDs from 13 to j and from j to GND, live LEDs from j to k and from k to GND: both live rows say "no current: nothing is driving it" and no more. With the first failed short and the second open they carry at least 5.9 mA. OH-504 fails the destroyed parts all together and each alone, both ways; every mix of k parts costs 3^k solves, so a bound on k or another method is needed.
3. **Only over OH-481's patch:** a destroyed LED from A0 (unknown) to 13, 13 high, 231 ohm from 13 to GND. The resistor is told "in a circuit with A0, which this board description cannot answer for", with nothing about the destroyed LED. With that LED gone it carries at least 18 mA. The part failed open is still a diode there, and `groups` joins what a diode joins.
4. **A destroyed part can still speak of a circuit nobody solved.** A destroyed LED from j to GND, where j reaches the unknown pad A0 only through a resistor, says "so the circuit shown here is still the intact one", while the resistor is told that the board description cannot answer for its pad. `blind` looks only at the pads a part is joined to directly.
5. **The bench's note says nothing of it.** A destroyed LED alone from 13 to GND: the note is "Pin 13 carries at least 40 mA, past the 20 mA ...", which holds only if that LED still conducts. The same is so with OH-491's patch alone.

Needs: 1, 2, 3 and 5 say what they assume, as OH-504's rows do, or do not make the claim; and 4 leaves the circuit out of its reason. For 1, choose first whether a part may latch destroyed on a circuit that rests on another destroyed one. Done when tests in tests/webui/test_circuit.py give these benches and fail on the code before; 3 only once OH-481 has landed. Take it after OH-504, whose patch it builds on. Files it needs: webui/static/circuit.js and tests/webui/test_circuit.py, which OH-161 claims now, so touches is empty and this waits for it.

**Note 2026-12-25:** Brief check: this hand-out's brief or instruction files name what the repository lacks:
- the brief:1 names tools/tickets/tickets.mjs, which is not in the repository
