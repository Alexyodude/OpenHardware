// OpenHardware — one analogRead against each reference, printed.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// OH-440. A sketch that reads a sensor. Before the simulated Uno had an ADC the
// first `analogRead` never returned, so nothing here was printed and pin 13
// stayed low.
//
// A0 and A3 are read against the 5 V supply and A3 again against the internal
// 1.1 V, so a channel or a reference that is ignored shows as a wrong number.
//
// As with every sketch here the binary is not committed, for the licence
// reason `blink.cpp` states.

#include <Arduino.h>

void setup() {
    pinMode(13, OUTPUT);
    Serial.begin(9600);
    Serial.println(analogRead(A0));
    Serial.println(analogRead(A3));
    analogReference(INTERNAL);
    Serial.println(analogRead(A3));
    digitalWrite(13, HIGH);
}

void loop() {}
