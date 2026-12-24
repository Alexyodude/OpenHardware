// OpenHardware — an I2C scanner, on a bus with nothing on it.
//
// SPDX-License-Identifier: MIT
// Copyright (c) 2026 the OpenHardware authors. See LICENSE.
//
// OH-442. Every way an ordinary sketch asks `Wire` whether something is
// there, each result printed on a line of its own. All of them wait inside
// `Wire` for the TWI interrupt, so with no TWI the first never returned.
//
// As with every sketch here the binary is not committed, for the licence
// reason `blink.cpp` states.

#include <Arduino.h>
#include <Wire.h>

void setup() {
    Serial.begin(9600);
    Wire.begin();

    Wire.beginTransmission(0x3C);
    Serial.println(Wire.endTransmission());

    // With a byte to send, and asking to keep the bus afterwards.
    Wire.beginTransmission(0x3C);
    Wire.write(0x00);
    Serial.println(Wire.endTransmission(false));

    Serial.println(Wire.requestFrom(0x3C, 1));

    int tried = 0;
    int found = 0;
    for (uint8_t address = 1; address < 127; address++) {
        Wire.beginTransmission(address);
        found += Wire.endTransmission() == 0;
        tried++;
    }
    Serial.println(tried);
    Serial.println(found);

    Wire.end();
    Wire.begin();
    Wire.beginTransmission(0x3C);
    Serial.println(Wire.endTransmission());
}

void loop() {}
