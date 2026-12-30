#pragma once

#include <cstdint>

#include "driver/gpio.h"

struct ButtonConfig
{
    gpio_num_t pin;      // Push button GPIO (wired with pull-up resistor)
    uint32_t debounceMs; // Debounce time in ms
    bool activeLow;      // true when pressing pulls the pin to GND
};

struct ButtonStatus
{
    bool pressed = false;      // Debounced state (true = pressed)
    bool justPressed = false;  // Pressed on this poll
    bool justReleased = false; // Released on this poll
    uint32_t pressCount = 0;   // Total presses since boot
};

// Configure the push button input with internal pull-up enabled (active-LOW).
void initButton(const ButtonConfig &config);
// Read and debounce the push button.
ButtonStatus pollButton();
// Last debounced state, without edge flags.
ButtonStatus getButtonStatus();
