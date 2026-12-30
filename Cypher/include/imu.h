#pragma once

#include <cstdint>

#include "driver/i2c_master.h"
#include "esp_err.h"

struct ImuConfig
{
    uint8_t address; // 0x68 (AD0 = GND/floating) or 0x69 (AD0 = VCC)
    uint32_t clockHz;
    // Movement inside the dead zone on every axis counts as "at rest".
    float accelDeadzoneG;
    float gyroDeadzoneDps;
    // Movement beyond these limits counts as tampering.
    float accelTamperG;
    float gyroTamperDps;
    uint8_t tamperFrames; // Consecutive frames over the limit
    uint32_t alertHoldMs; // Keep the alert active after motion stops
};

struct Vec3
{
    float x, y, z;
};

struct ImuStatus
{
    bool ready = false;
    // Absolute difference from the resting baseline.
    Vec3 accelDeltaG{};
    Vec3 gyroDeltaDps{};
    float maxAccelDeltaG = 0.0f;
    float maxGyroDeltaDps = 0.0f;

    bool inDeadzone = false;
    bool tamperActive = false;  // Includes the hold time
    bool justTriggered = false; // Alert started on this poll
    bool justCleared = false;   // Alert ended on this poll
    uint32_t tamperCount = 0;   // Total alerts since boot
};

// Attach the GY-521 (MPU6050) to an existing I2C bus, wake it up and
// calibrate the resting baseline.
esp_err_t initImu(i2c_master_bus_handle_t bus, const ImuConfig &config);
// Measure the resting baseline again (blocks for about 250 ms).
esp_err_t calibrateImu();
bool imuIsReady();
// Read the sensor and update the dead zone / tamper state.
ImuStatus pollImu();
// Last status, without an I2C read.
ImuStatus getImuStatus();
