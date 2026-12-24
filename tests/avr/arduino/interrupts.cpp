// OpenHardware — three pins that interrupt, and an output for each.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// OH-446. `loop` does nothing, so an output here moves only when a handler
// ran, and it moves once each time one did:
//
//   2  attachInterrupt, FALLING        -> 13
//   3  attachInterrupt, CHANGE         -> 12
//   8  a pin change interrupt          -> 11
//
// As with every sketch here the binary is not committed, for the licence
// reason `blink.cpp` states.

#include <Arduino.h>

static void toggle(uint8_t pin) {
    digitalWrite(pin, !digitalRead(pin));
}

static void on_two() { toggle(13); }
static void on_three() { toggle(12); }
ISR(PCINT0_vect) { toggle(11); }

void setup() {
    pinMode(2, INPUT_PULLUP);
    pinMode(3, INPUT_PULLUP);
    pinMode(8, INPUT_PULLUP);
    pinMode(11, OUTPUT);
    pinMode(12, OUTPUT);
    pinMode(13, OUTPUT);
    attachInterrupt(digitalPinToInterrupt(2), on_two, FALLING);
    attachInterrupt(digitalPinToInterrupt(3), on_three, CHANGE);
    *digitalPinToPCMSK(8) |= bit(digitalPinToPCMSKbit(8));
    *digitalPinToPCICR(8) |= bit(digitalPinToPCICRbit(8));
}

void loop() {}
