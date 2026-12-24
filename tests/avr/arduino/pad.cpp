// OpenHardware — one pad, read by analogRead and by digitalRead.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// OH-458. A0 pulled up, then a plain input, then driven high by the sketch.
// Each line is what the converter says and what the port says about it. The
// test holds nothing on A0 in one run and 5 V in another.
//
// As with every sketch here the binary is not committed, for the licence
// reason `blink.cpp` states.

#include <Arduino.h>

static void show() {
    Serial.print(analogRead(A0));
    Serial.print(' ');
    Serial.println(digitalRead(A0));
}

void setup() {
    pinMode(13, OUTPUT);
    Serial.begin(9600);
    pinMode(A0, INPUT_PULLUP);
    show();
    pinMode(A0, INPUT);
    show();
    pinMode(A0, OUTPUT);
    digitalWrite(A0, HIGH);
    show();
    digitalWrite(13, HIGH);
}

void loop() {}
