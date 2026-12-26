---
id: OH-692
title: record_latency.py cannot record a board whose core has no LED_BUILTIN
status: open
priority: P3
created: '2026-12-26'
touches:
- tools/record_latency.py
---

Found by OH-681, which wanted a recording of three boards before and after. `tools/record_latency.py --board NAME` types one sketch into every board, a blink on `LED_BUILTIN`. On 2026-12-26, against the local server, only the Arduino Uno could be recorded. For XIAO-ESP32-C3-DIP the compiler says `LED_BUILTIN` was not declared. For XIAO-RP2040-DIP the build ran past the tool's 60 seconds, on a machine at a load of about 50, so that may be only the machine. Both were the same on master without OH-681's change.

A sketch that names a pin the board has, or an option for the sketch's file, would do for the first. The second wants a run on a quiet machine before anything is changed, and perhaps a longer wait for the build.

Done when the tool records a tick on an Uno, an RP2040 board and an ESP32-C3 board.
