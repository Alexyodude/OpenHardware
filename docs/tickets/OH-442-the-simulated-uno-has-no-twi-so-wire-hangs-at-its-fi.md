---
id: OH-442
title: The simulated Uno has no TWI, so Wire hangs at its first transmission
status: open
priority: P2
created: '2026-12-24'
---

Split out of OH-435. Wire is driven wholly by the TWI interrupt (libraries/Wire/src/utility/twi.c), and core/avr has no TWI: TWCR is a plain byte and no TWI vector is ever taken, so endTransmission() waits on twi_state forever, its timeout being off by default. Measured 2026-12-24: a sketch had not returned from it after 3,000,000 instructions. Needs: TWCR, TWSR, TWDR, TWBR and the interrupt, with at the least the answer of an empty bus, an address not acknowledged (status 0x20), so that an I2C scanner sketch finishes and finds nothing. A simulated device on the bus is a further step. Done when a compiled sketch's Wire.beginTransmission(0x3C); Wire.endTransmission() returns 2, address NACK. Files it needs: core/avr/{cpu.h,cpu.cc,exec.cc,abi.h,abi.cc,abi.py}, webui/boards/atmega328p.py and a new test under tests/avr.
