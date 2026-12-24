---
id: OH-435
title: The simulated Uno has no timer 1 or 2, no PWM and no input pins, so tone, analogWrite
  and digitalRead do nothing
status: open
priority: P2
created: '2026-12-24'
---

Found while OH-430 made ordinary sketches run. On the simulated Uno: tone() makes no sound, because it needs timer 2; analogWrite has no PWM, because no timer drives a pin; digitalRead always reads LOW, because PINx is not modelled, and shiftIn returns 0 for the same reason; a sketch that waits for the watchdog to restart it never restarts. analogRead, EEPROM, Wire and SPI are not modelled either. Read core/avr and webui/boards/atmega328p.py before starting, and split this into one ticket per peripheral: input pins first, since a button is the commonest thing a beginner wires. Do not start with timers.
