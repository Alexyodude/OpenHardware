---
id: OH-493
title: A 5 V sensor on a 3.3 V board's bus is a device though its lines cannot reach
  its high level
status: open
priority: P2
created: '2026-12-24'
---

Found while fixing OH-481, and older than that change; that ticket states it as a limit.

An MCP9808 reads a bus line as high from 0.7 VDD (DS25095A p.4, cited in `tools/import_3d_model.py`). On a 5 V supply that is 3.5 V. The XIAO ESP32-C3's bus is open-drain and pulled up to 3.3 V, so the line never reaches it, and the datasheet does not promise that the sensor hears the board. The bench (`readDevices` in `webui/static/circuit.js`) still states the sensor as a device at 5 V, with no note.

Reproduced on 2026-12-24 on OH-481's branch `oh-481-owner` (05fc1728): VDD on 5V with bare lines, and again with 4.7k from D4 to 5V and 4.7k from D4 to GND.

OH-481's check compares a line only with the levels at or below the board's supply (`.filter((level) => level <= supply.volts)`), which keeps a sensor on 5 V from being refused by that change. So this is a choice to make: refuse the sensor, or keep it as a device with a note that names both voltages. Many people wire a 5 V sensor this way and it often works, so a note may be the more honest answer. The line can also be pulled up to 5 V, which the ESP32-C3's pads do not allow; the ticket should say what the bench does then.

It will need `webui/static/circuit.js` and `tests/webui/test_circuit.py`. OH-161 claims both today, and OH-471, OH-476 and OH-481 have waiting patches on them, so this ticket names no touches. Take it after those land.

**Note 2026-12-25:** Skipped by the OH-490 batch, no code changed. The fix is in readDevices (webui/static/circuit.js) with tests in tests/webui/test_circuit.py, both claimed by OH-161, in progress, so no unclaimed file can carry it. It also has a choice to make first, refuse the sensor or keep it with a note that names both voltages; the ticket's own lean is the note. Take after OH-161 gives the files back and the waiting patches of OH-471, OH-476 and OH-481 land.
