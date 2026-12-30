#include "endstop.h"

#include "esp_err.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "ENDSTOP";

static EndstopConfig cfg{};
static bool initialized = false;
static bool stableTriggered = false;
static bool lastRawTriggered = false;
static TickType_t lastChangeTick = 0;
static uint32_t triggerCount = 0;

static bool readRawTriggered()
{
    const int level = gpio_get_level(cfg.signalPin);
    return cfg.activeLow ? (level == 0) : (level != 0);
}

void initEndstop(const EndstopConfig &config)
{
    cfg = config;

    gpio_config_t inputConfig = {};
    inputConfig.pin_bit_mask = (1ULL << cfg.signalPin);
    inputConfig.mode = GPIO_MODE_INPUT;
    inputConfig.pull_up_en = cfg.activeLow ? GPIO_PULLUP_ENABLE : GPIO_PULLUP_DISABLE;
    inputConfig.pull_down_en = cfg.activeLow ? GPIO_PULLDOWN_DISABLE : GPIO_PULLDOWN_ENABLE;
    inputConfig.intr_type = GPIO_INTR_DISABLE;
    ESP_ERROR_CHECK(gpio_config(&inputConfig));

    gpio_config_t ledConfig = {};
    ledConfig.pin_bit_mask = (1ULL << cfg.ledPin);
    ledConfig.mode = GPIO_MODE_OUTPUT;
    ledConfig.pull_up_en = GPIO_PULLUP_DISABLE;
    ledConfig.pull_down_en = GPIO_PULLDOWN_DISABLE;
    ledConfig.intr_type = GPIO_INTR_DISABLE;
    ESP_ERROR_CHECK(gpio_config(&ledConfig));

    stableTriggered = readRawTriggered();
    lastRawTriggered = stableTriggered;
    lastChangeTick = xTaskGetTickCount();
    triggerCount = stableTriggered ? 1 : 0;

    ESP_ERROR_CHECK(gpio_set_level(cfg.ledPin, stableTriggered ? 1 : 0));
    initialized = true;

    ESP_LOGI(TAG, "Endstop initialized (SIG=GPIO%d, active-%s, LED=GPIO%d, initial=%s)",
             cfg.signalPin, cfg.activeLow ? "LOW" : "HIGH", cfg.ledPin,
             stableTriggered ? "TRIGGERED" : "IDLE");
}

EndstopStatus pollEndstop()
{
    EndstopStatus status = getEndstopStatus();
    if (!initialized)
    {
        return status;
    }

    const bool raw = readRawTriggered();
    const TickType_t now = xTaskGetTickCount();

    // Restart the debounce window on every raw change.
    if (raw != lastRawTriggered)
    {
        lastRawTriggered = raw;
        lastChangeTick = now;
    }

    if (raw != stableTriggered &&
        (now - lastChangeTick) >= pdMS_TO_TICKS(cfg.debounceMs))
    {
        stableTriggered = raw;
        gpio_set_level(cfg.ledPin, stableTriggered ? 1 : 0);

        if (stableTriggered)
        {
            triggerCount++;
            status.justTriggered = true;
        }
        else
        {
            status.justReleased = true;
        }
    }

    status.triggered = stableTriggered;
    status.triggerCount = triggerCount;
    return status;
}

EndstopStatus getEndstopStatus()
{
    EndstopStatus status{};
    status.triggered = stableTriggered;
    status.triggerCount = triggerCount;
    return status;
}
