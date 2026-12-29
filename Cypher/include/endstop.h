#pragma once

#include <stdint.h>
#include <stdbool.h>
#include "esp_err.h"
#include "driver/gpio.h"

#ifdef __cplusplus
extern "C" {
#endif

typedef struct {
    gpio_num_t endstop_pin;      /* MakerBot v1.2 SIG pin (active-LOW with pull-up) */
    gpio_num_t led_pin;          /* ESP32 onboard LED pin (typically GPIO_NUM_2) */
    uint32_t   debounce_ms;      /* Debounce time in ms (e.g. 30 ms) */
    bool       active_low;       /* true for MakerBot Mechanical Endstop v1.2 */
} endstop_config_t;

typedef struct {
    bool     is_triggered;       /* Current debounced state (true = pressed/triggered) */
    bool     just_triggered;     /* Rising trigger edge on this poll */
    bool     just_released;      /* Falling release edge on this poll */
    uint32_t trigger_count;      /* Total trigger activations registered since boot */
} endstop_status_t;

/**
 * @brief Initialize the MakerBot mechanical endstop GPIO and ESP32 onboard LED GPIO.
 */
esp_err_t endstop_init(const endstop_config_t *config);

/**
 * @brief Poll & debounce the endstop, update the onboard LED, and return trigger status.
 */
endstop_status_t endstop_poll(void);

/**
 * @brief Get the last debounced endstop status without advancing edge flags.
 */
endstop_status_t endstop_get_status(void);

#ifdef __cplusplus
}
#endif
