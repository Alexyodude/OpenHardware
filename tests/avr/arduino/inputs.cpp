// OpenHardware — a button, a pull-up, a read-back and a shift register.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// OH-435. The four ways an ordinary Uno sketch reads a pin, each answered on
// an output of its own so a test can watch the header instead of the program:
//
//   2  INPUT, driven from outside      -> 13
//   3  INPUT_PULLUP, a button to GND   -> 12
//   7  OUTPUT, read back               -> 8
//   5  data and 6 clock, a shift register read once in `setup`, printed
//
// As with every sketch here the binary is not committed, for the licence
// reason `blink.cpp` states.

#include <Arduino.h>

void setup() {
    pinMode(2, INPUT);
    pinMode(3, INPUT_PULLUP);
    pinMode(7, OUTPUT);
    pinMode(8, OUTPUT);
    pinMode(12, OUTPUT);
    pinMode(13, OUTPUT);

    pinMode(5, INPUT);
    pinMode(6, OUTPUT);
    Serial.begin(9600);
    Serial.println(shiftIn(5, 6, MSBFIRST));
}

void loop() {
    digitalWrite(13, digitalRead(2));
    digitalWrite(12, digitalRead(3));
    digitalWrite(7, HIGH);
    digitalWrite(8, digitalRead(7));
    digitalWrite(7, LOW);
}
