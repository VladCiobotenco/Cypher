#include "button.h"

#include "esp_err.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "BUTTON";

static ButtonConfig cfg{};
static bool initialized = false;
static bool stablePressed = false;
static bool lastRawPressed = false;
static TickType_t lastChangeTick = 0;
static uint32_t pressCount = 0;

static bool readRawPressed()
{
    const int level = gpio_get_level(cfg.pin);
    return cfg.activeLow ? (level == 0) : (level != 0);
}

void initButton(const ButtonConfig &config)
{
    cfg = config;

    gpio_config_t inputConfig = {};
    inputConfig.pin_bit_mask = (1ULL << cfg.pin);
    inputConfig.mode = GPIO_MODE_INPUT;
    inputConfig.pull_up_en = cfg.activeLow ? GPIO_PULLUP_ENABLE : GPIO_PULLUP_DISABLE;
    inputConfig.pull_down_en = cfg.activeLow ? GPIO_PULLDOWN_DISABLE : GPIO_PULLDOWN_ENABLE;
    inputConfig.intr_type = GPIO_INTR_DISABLE;
    ESP_ERROR_CHECK(gpio_config(&inputConfig));

    stablePressed = readRawPressed();
    lastRawPressed = stablePressed;
    lastChangeTick = xTaskGetTickCount();
    pressCount = stablePressed ? 1 : 0;
    initialized = true;

    ESP_LOGI(TAG, "Button initialized (GPIO%d, active-%s, initial=%s)",
             cfg.pin, cfg.activeLow ? "LOW" : "HIGH",
             stablePressed ? "PRESSED" : "RELEASED");
}

ButtonStatus pollButton()
{
    ButtonStatus status = getButtonStatus();
    if (!initialized)
    {
        return status;
    }

    const bool raw = readRawPressed();
    const TickType_t now = xTaskGetTickCount();

    if (raw != lastRawPressed)
    {
        lastRawPressed = raw;
        lastChangeTick = now;
    }

    if (raw != stablePressed &&
        (now - lastChangeTick) >= pdMS_TO_TICKS(cfg.debounceMs))
    {
        stablePressed = raw;
        if (stablePressed)
        {
            pressCount++;
            status.justPressed = true;
        }
        else
        {
            status.justReleased = true;
        }
    }

    status.pressed = stablePressed;
    status.pressCount = pressCount;
    return status;
}

ButtonStatus getButtonStatus()
{
    ButtonStatus status{};
    status.pressed = stablePressed;
    status.pressCount = pressCount;
    return status;
}
