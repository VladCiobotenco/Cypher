#include "servo.h"

#include <algorithm>
#include <cmath>

#include "esp_err.h"
#include "esp_log.h"

static const char *TAG = "SERVO";

constexpr uint32_t SERVO_FREQ_HZ = 50;
constexpr uint32_t SERVO_PERIOD_US = 20000; // 1 / 50 Hz
constexpr ledc_timer_bit_t SERVO_DUTY_RES = LEDC_TIMER_14_BIT;
constexpr uint32_t SERVO_MAX_DUTY = (1U << 14) - 1U;
constexpr float SERVO_MIN_DEG = -90.0f;
constexpr float SERVO_MAX_DEG = 90.0f;

static ServoConfig cfg{};
static bool initialized = false;
static float currentAngleDeg = 0.0f;

static uint32_t angleToDuty(float angleDeg)
{
    const float norm = (angleDeg - SERVO_MIN_DEG) / (SERVO_MAX_DEG - SERVO_MIN_DEG);
    const float pulseUs = static_cast<float>(cfg.minPulseUs) +
                          norm * static_cast<float>(cfg.maxPulseUs - cfg.minPulseUs);
    const float duty = (pulseUs / static_cast<float>(SERVO_PERIOD_US)) *
                       static_cast<float>(SERVO_MAX_DUTY);
    return static_cast<uint32_t>(std::lroundf(duty));
}

void initServo(const ServoConfig &config)
{
    cfg = config;

    ledc_timer_config_t timerConfig = {};
    timerConfig.speed_mode = LEDC_LOW_SPEED_MODE;
    timerConfig.duty_resolution = SERVO_DUTY_RES;
    timerConfig.timer_num = cfg.timer;
    timerConfig.freq_hz = SERVO_FREQ_HZ;
    timerConfig.clk_cfg = LEDC_AUTO_CLK;
    ESP_ERROR_CHECK(ledc_timer_config(&timerConfig));

    const float clamped = std::clamp(cfg.initialAngleDeg, SERVO_MIN_DEG, SERVO_MAX_DEG);
    const uint32_t initialDuty = angleToDuty(clamped);

    ledc_channel_config_t channelConfig = {};
    channelConfig.gpio_num = cfg.signalPin;
    channelConfig.speed_mode = LEDC_LOW_SPEED_MODE;
    channelConfig.channel = cfg.channel;
    channelConfig.timer_sel = cfg.timer;
    channelConfig.duty = initialDuty;
    channelConfig.hpoint = 0;
    ESP_ERROR_CHECK(ledc_channel_config(&channelConfig));

    currentAngleDeg = clamped;
    initialized = true;

    ESP_LOGI(TAG, "Servo initialized (PWM=GPIO%d, 50 Hz, pulse=%lu..%lu us, initial=%.1f deg)",
             cfg.signalPin,
             static_cast<unsigned long>(cfg.minPulseUs),
             static_cast<unsigned long>(cfg.maxPulseUs),
             currentAngleDeg);
}

void setServoAngle(float angleDeg)
{
    if (!initialized)
    {
        return;
    }

    const float clamped = std::clamp(angleDeg, SERVO_MIN_DEG, SERVO_MAX_DEG);
    if (std::fabs(clamped - currentAngleDeg) < 0.05f)
    {
        return;
    }

    const uint32_t duty = angleToDuty(clamped);
    ESP_ERROR_CHECK(ledc_set_duty(LEDC_LOW_SPEED_MODE, cfg.channel, duty));
    ESP_ERROR_CHECK(ledc_update_duty(LEDC_LOW_SPEED_MODE, cfg.channel));
    currentAngleDeg = clamped;
}

float getServoAngle()
{
    return currentAngleDeg;
}
