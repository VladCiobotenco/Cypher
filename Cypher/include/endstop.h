#pragma once

#include <cstdint>

#include "driver/gpio.h"

struct EndstopConfig
{
    gpio_num_t signalPin; // Endstop SIG pin
    gpio_num_t ledPin;    // LED that mirrors the endstop state
    uint32_t debounceMs;
    bool activeLow; // true for the MakerBot Mechanical Endstop v1.2
};

struct EndstopStatus
{
    bool triggered = false;     // Debounced state (true = pressed)
    bool justTriggered = false; // Pressed on this poll
    bool justReleased = false;  // Released on this poll
    uint32_t triggerCount = 0;  // Total presses since boot
};

// Configure the endstop input and the LED output.
void initEndstop(const EndstopConfig &config);
// Read and debounce the endstop, then update the LED.
EndstopStatus pollEndstop();
// Last debounced state, without edge flags.
EndstopStatus getEndstopStatus();
