#pragma once

#include <cstdint>

#include "driver/gpio.h"
#include "driver/ledc.h"

struct ServoConfig
{
    gpio_num_t signalPin;    // PWM signal pin (power servo from 5V rail, not 3.3V)
    ledc_timer_t timer;      // LEDC timer (e.g. LEDC_TIMER_0)
    ledc_channel_t channel;  // LEDC channel (e.g. LEDC_CHANNEL_0)
    uint32_t minPulseUs;     // Pulse width at -90 deg (typically 500 us)
    uint32_t maxPulseUs;     // Pulse width at +90 deg (typically 2500 us)
    float initialAngleDeg;   // Starting angle in [-90, +90] deg (0 = center)
};

// Configure 50 Hz LEDC PWM and move the servo to initialAngleDeg.
void initServo(const ServoConfig &config);
// Command a signed angle in [-90, +90] deg (0 deg = neutral 1500 us pulse).
void setServoAngle(float angleDeg);
// Last commanded servo angle in degrees.
float getServoAngle();
