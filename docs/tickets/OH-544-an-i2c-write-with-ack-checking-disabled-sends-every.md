---
id: OH-544
title: An I2C WRITE with ACK checking disabled sends every byte, though a device does
  not acknowledge one
status: blocked
priority: P3
created: '2026-12-25'
touches:
- webui/boards/esp32_riscv.py
- tests/webui/test_esp32_riscv.py
---

Found while building the ESP32-H2 (OH-535). In serve_i2c, all four of webui/boards/esp32_riscv.py, esp32c3.py, esp32c5.py and esp32c6.py leave a WRITE command's byte loop at the first byte no device acknowledges. They then test I2C_ACK_EN only to decide whether to raise NACK. With I2C_ACK_EN clear, the rest of that command's bytes are therefore taken from the FIFO and never reach the device, and nothing is raised.

ESP32-H2 TRM v1.2 p.848 says the controller does not check the acknowledge level while ACK checking is disabled, so it should send them all. The C3, C5 and C6 manuals have not been read for this: do that first, one chip at a time.

No sketch is known to hit it, and nobody has looked at whether Arduino's Wire can.

The four copies must change together: tests/webui/test_esp32_riscv.py holds the shared module to esp32c6.py answer for answer. A test needs a device that refuses its second byte and records what it is sent, with I2C_ACK_EN clear and then set.

Blocked on OH-161, which claims esp32c3.py, esp32c5.py and esp32c6.py while it is open, so they are not in the touches above. Claim them, and open this, once OH-161 is done.
