// OpenHardware — `analogWrite` on a pad of timer 0.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// Pin 6 is OC0A and timer 0 is the one Arduino's `init()` puts in fast PWM, so
// the pad is high for 129 counts of 256. Pin 7 is beside it, a plain output on
// the same port.

#include <Arduino.h>

void setup() {
    pinMode(7, OUTPUT);
    digitalWrite(7, HIGH);

    analogWrite(6, 128);
}

void loop() {}
