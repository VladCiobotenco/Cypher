#include "imu.h"

#include <algorithm>
#include <cmath>
#include <cstddef>

#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "IMU";

// MPU6050 registers
constexpr uint8_t SMPLRT_DIV = 0x19;
constexpr uint8_t CONFIG = 0x1A;
constexpr uint8_t GYRO_CONFIG = 0x1B;
constexpr uint8_t ACCEL_CONFIG = 0x1C;
constexpr uint8_t ACCEL_XOUT_H = 0x3B;
constexpr uint8_t PWR_MGMT_1 = 0x6B;
constexpr uint8_t WHO_AM_I = 0x75;

// Scale factors for +/-2g and +/-250 degrees/second
constexpr float ACCEL_LSB_PER_G = 16384.0f;
constexpr float GYRO_LSB_PER_DPS = 131.0f;

constexpr int I2C_TIMEOUT_MS = 50;
constexpr int CALIB_SAMPLES = 25;
constexpr int CALIB_DELAY_MS = 10;

static ImuConfig cfg{};
static i2c_master_dev_handle_t mpu = nullptr;
static ImuStatus status{};

// Resting baseline: gravity vector [g] and gyro bias [deg/s]
static Vec3 baseAccel{0.0f, 0.0f, 1.0f};
static Vec3 baseGyro{};

static uint8_t overFrames = 0;
static TickType_t alertUntilTick = 0;

// Write one byte to a sensor register.
static esp_err_t writeRegister(uint8_t reg, uint8_t value)
{
    const uint8_t data[2] = {reg, value};
    return i2c_master_transmit(mpu, data, sizeof(data), I2C_TIMEOUT_MS);
}

// Read one or more consecutive registers.
static esp_err_t readRegisters(uint8_t reg, uint8_t *data, size_t length)
{
    return i2c_master_transmit_receive(mpu, &reg, 1, data, length, I2C_TIMEOUT_MS);
}

// Combine two 8-bit values into one signed 16-bit value.
static int16_t combineBytes(uint8_t high, uint8_t low)
{
    return static_cast<int16_t>((static_cast<uint16_t>(high) << 8) | low);
}

static esp_err_t readImu(Vec3 &accel, Vec3 &gyro)
{
    uint8_t data[14] = {};
    const esp_err_t result = readRegisters(ACCEL_XOUT_H, data, sizeof(data));
    if (result != ESP_OK)
    {
        return result;
    }

    // Convert raw acceleration to g.
    accel.x = combineBytes(data[0], data[1]) / ACCEL_LSB_PER_G;
    accel.y = combineBytes(data[2], data[3]) / ACCEL_LSB_PER_G;
    accel.z = combineBytes(data[4], data[5]) / ACCEL_LSB_PER_G;
    // data[6] and data[7]: temperature
    // Convert raw angular velocity to deg/s.
    gyro.x = combineBytes(data[8], data[9]) / GYRO_LSB_PER_DPS;
    gyro.y = combineBytes(data[10], data[11]) / GYRO_LSB_PER_DPS;
    gyro.z = combineBytes(data[12], data[13]) / GYRO_LSB_PER_DPS;
    return ESP_OK;
}

static void accumulate(Vec3 &sum, const Vec3 &v)
{
    sum.x += v.x;
    sum.y += v.y;
    sum.z += v.z;
}

static Vec3 absDelta(const Vec3 &a, const Vec3 &b)
{
    return {std::fabs(a.x - b.x), std::fabs(a.y - b.y), std::fabs(a.z - b.z)};
}

static float maxAxis(const Vec3 &v)
{
    return std::max({v.x, v.y, v.z});
}

esp_err_t calibrateImu()
{
    if (!status.ready)
    {
        return ESP_ERR_INVALID_STATE;
    }

    Vec3 sumAccel{};
    Vec3 sumGyro{};
    int valid = 0;
    for (int i = 0; i < CALIB_SAMPLES; ++i)
    {
        Vec3 accel{};
        Vec3 gyro{};
        if (readImu(accel, gyro) == ESP_OK)
        {
            accumulate(sumAccel, accel);
            accumulate(sumGyro, gyro);
            valid++;
        }
        vTaskDelay(pdMS_TO_TICKS(CALIB_DELAY_MS));
    }

    if (valid == 0)
    {
        ESP_LOGW(TAG, "Calibration failed (no valid samples)");
        return ESP_FAIL;
    }

    baseAccel = {sumAccel.x / valid, sumAccel.y / valid, sumAccel.z / valid};
    baseGyro = {sumGyro.x / valid, sumGyro.y / valid, sumGyro.z / valid};

    ESP_LOGI(TAG, "Baseline (%d samples): Accel [g]: X=%.2f Y=%.2f Z=%.2f | "
                  "Gyro [deg/s]: X=%.1f Y=%.1f Z=%.1f",
             valid, baseAccel.x, baseAccel.y, baseAccel.z,
             baseGyro.x, baseGyro.y, baseGyro.z);
    return ESP_OK;
}

esp_err_t initImu(i2c_master_bus_handle_t bus, const ImuConfig &config)
{
    if (bus == nullptr)
    {
        return ESP_ERR_INVALID_ARG;
    }

    cfg = config;
    status = {};
    overFrames = 0;
    alertUntilTick = 0;

    // Configure the MPU6050 as an I2C device.
    i2c_device_config_t deviceConfig = {};
    deviceConfig.dev_addr_length = I2C_ADDR_BIT_LEN_7;
    deviceConfig.device_address = cfg.address;
    deviceConfig.scl_speed_hz = cfg.clockHz;
    esp_err_t result = i2c_master_bus_add_device(bus, &deviceConfig, &mpu);
    if (result != ESP_OK)
    {
        ESP_LOGE(TAG, "Failed to add I2C device: %s", esp_err_to_name(result));
        return result;
    }

    // Check the device identity.
    uint8_t whoAmI = 0;
    result = readRegisters(WHO_AM_I, &whoAmI, 1);
    if (result != ESP_OK)
    {
        ESP_LOGW(TAG, "MPU6050 not found at 0x%02X (%s). Check VCC/GND/SDA/SCL.",
                 cfg.address, esp_err_to_name(result));
        return result;
    }
    ESP_LOGI(TAG, "WHO_AM_I: 0x%02X", whoAmI);
    if (whoAmI != 0x68)
    {
        ESP_LOGW(TAG, "Unexpected device identity (possibly a clone), continuing");
    }

    // Wake the MPU6050 (clock from the X gyro PLL).
    result = writeRegister(PWR_MGMT_1, 0x01);
    if (result != ESP_OK)
    {
        ESP_LOGW(TAG, "Failed to wake MPU6050: %s", esp_err_to_name(result));
        return result;
    }
    vTaskDelay(pdMS_TO_TICKS(50));

    // The remaining settings are not fatal if a write fails.
    // Low-pass filter: about 44 Hz, rejects light desk vibrations
    ESP_ERROR_CHECK_WITHOUT_ABORT(writeRegister(CONFIG, 0x03));
    // Sample rate: 1 kHz / (1 + 9) = 100 Hz
    ESP_ERROR_CHECK_WITHOUT_ABORT(writeRegister(SMPLRT_DIV, 0x09));
    // Gyroscope: +/-250 degrees/second
    ESP_ERROR_CHECK_WITHOUT_ABORT(writeRegister(GYRO_CONFIG, 0x00));
    // Accelerometer: +/-2g
    ESP_ERROR_CHECK_WITHOUT_ABORT(writeRegister(ACCEL_CONFIG, 0x00));

    status.ready = true;
    status.inDeadzone = true;
    ESP_LOGI(TAG, "MPU6050 initialized");
    ESP_LOGI(TAG, "Dead zone: +/-%.2f g, +/-%.1f deg/s | Tamper: %.2f g or %.1f deg/s (%u frames)",
             cfg.accelDeadzoneG, cfg.gyroDeadzoneDps,
             cfg.accelTamperG, cfg.gyroTamperDps, cfg.tamperFrames);

    // On failure the default baseline (1 g on Z) stays in use.
    calibrateImu();
    return ESP_OK;
}

bool imuIsReady()
{
    return status.ready;
}

ImuStatus pollImu()
{
    status.justTriggered = false;
    status.justCleared = false;

    Vec3 accel{};
    Vec3 gyro{};
    if (!status.ready || readImu(accel, gyro) != ESP_OK)
    {
        return status;
    }

    status.accelDeltaG = absDelta(accel, baseAccel);
    status.gyroDeltaDps = absDelta(gyro, baseGyro);
    status.maxAccelDeltaG = maxAxis(status.accelDeltaG);
    status.maxGyroDeltaDps = maxAxis(status.gyroDeltaDps);

    status.inDeadzone = status.maxAccelDeltaG <= cfg.accelDeadzoneG &&
                        status.maxGyroDeltaDps <= cfg.gyroDeadzoneDps;
    const bool overLimit = status.maxAccelDeltaG >= cfg.accelTamperG ||
                           status.maxGyroDeltaDps >= cfg.gyroTamperDps;

    const TickType_t now = xTaskGetTickCount();
    if (overLimit)
    {
        if (overFrames < UINT8_MAX)
        {
            overFrames++;
        }
        if (overFrames >= cfg.tamperFrames)
        {
            if (!status.tamperActive)
            {
                status.tamperActive = true;
                status.justTriggered = true;
                status.tamperCount++;
            }
            // Extend the alert while the movement continues.
            alertUntilTick = now + pdMS_TO_TICKS(cfg.alertHoldMs);
        }
    }
    else
    {
        overFrames = 0;
        // The signed difference stays correct when the tick counter wraps.
        if (status.tamperActive && static_cast<int32_t>(now - alertUntilTick) >= 0)
        {
            status.tamperActive = false;
            status.justCleared = true;
        }
    }
    return status;
}

ImuStatus getImuStatus()
{
    return status;
}
