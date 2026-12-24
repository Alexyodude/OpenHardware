// OpenHardware — a sketch that keeps two bytes in the EEPROM.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// OH-441. A fresh cell, then two writes in a row, because the second is the one
// that waits for the first to finish. Pin 13 goes high once all of it is done.
//
// As with every sketch here the binary is not committed, for the licence
// reason `blink.cpp` states.

#include <Arduino.h>
#include <EEPROM.h>

void setup() {
    pinMode(13, OUTPUT);
    Serial.begin(9600);
    Serial.println(EEPROM.read(5));
    EEPROM.write(5, 42);
    EEPROM.write(1023, 7);
    Serial.println(EEPROM.read(5));
    Serial.println(EEPROM.read(1023));
    digitalWrite(13, HIGH);
}

void loop() {}
