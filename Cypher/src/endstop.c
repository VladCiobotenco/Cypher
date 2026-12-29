#include "endstop.h"

#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "ENDSTOP";

static endstop_config_t s_cfg;
static bool             s_initialized = false;
static bool             s_stable_triggered = false;
static bool             s_last_raw_triggered = false;
static TickType_t       s_last_change_tick = 0;
static uint32_t         s_trigger_count = 0;

static bool read_raw_triggered(void)
{
    int level = gpio_get_level(s_cfg.endstop_pin);
    return s_cfg.active_low ? (level == 0) : (level != 0);
}

esp_err_t endstop_init(const endstop_config_t *config)
{
    if (config == NULL) {
        return ESP_ERR_INVALID_ARG;
    }
    s_cfg = *config;

    const gpio_config_t in_cfg = {
        .pin_bit_mask = (1ULL << s_cfg.endstop_pin),
        .mode = GPIO_MODE_INPUT,
        .pull_up_en = s_cfg.active_low ? GPIO_PULLUP_ENABLE : GPIO_PULLUP_DISABLE,
        .pull_down_en = s_cfg.active_low ? GPIO_PULLDOWN_DISABLE : GPIO_PULLDOWN_ENABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    esp_err_t err = gpio_config(&in_cfg);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "Failed to configure endstop GPIO%d: %s", s_cfg.endstop_pin, esp_err_to_name(err));
        return err;
    }

    const gpio_config_t led_cfg = {
        .pin_bit_mask = (1ULL << s_cfg.led_pin),
        .mode = GPIO_MODE_OUTPUT,
        .pull_up_en = GPIO_PULLUP_DISABLE,
        .pull_down_en = GPIO_PULLDOWN_DISABLE,
        .intr_type = GPIO_INTR_DISABLE,
    };
    err = gpio_config(&led_cfg);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "Failed to configure LED GPIO%d: %s", s_cfg.led_pin, esp_err_to_name(err));
        return err;
    }

    s_stable_triggered = read_raw_triggered();
    s_last_raw_triggered = s_stable_triggered;
    s_last_change_tick = xTaskGetTickCount();
    s_trigger_count = s_stable_triggered ? 1U : 0U;

    gpio_set_level(s_cfg.led_pin, s_stable_triggered ? 1 : 0);
    s_initialized = true;

    ESP_LOGI(TAG, "MakerBot endstop ready (SIG=GPIO%d, active-%s, LED=GPIO%d, initial=%s)",
             s_cfg.endstop_pin,
             s_cfg.active_low ? "LOW" : "HIGH",
             s_cfg.led_pin,
             s_stable_triggered ? "TRIGGERED" : "IDLE");
    return ESP_OK;
}

endstop_status_t endstop_poll(void)
{
    endstop_status_t st = {
        .is_triggered = s_stable_triggered,
        .just_triggered = false,
        .just_released = false,
        .trigger_count = s_trigger_count,
    };

    if (!s_initialized) {
        return st;
    }

    bool raw = read_raw_triggered();
    TickType_t now = xTaskGetTickCount();

    if (raw != s_last_raw_triggered) {
        s_last_raw_triggered = raw;
        s_last_change_tick = now;
    }

    if ((now - s_last_change_tick) >= pdMS_TO_TICKS(s_cfg.debounce_ms)) {
        if (raw != s_stable_triggered) {
            s_stable_triggered = raw;
            gpio_set_level(s_cfg.led_pin, s_stable_triggered ? 1 : 0);

            if (s_stable_triggered) {
                s_trigger_count++;
                st.just_triggered = true;
            } else {
                st.just_released = true;
            }
        }
    }

    st.is_triggered = s_stable_triggered;
    st.trigger_count = s_trigger_count;
    return st;
}

endstop_status_t endstop_get_status(void)
{
    endstop_status_t st = {
        .is_triggered = s_stable_triggered,
        .just_triggered = false,
        .just_released = false,
        .trigger_count = s_trigger_count,
    };
    return st;
}
