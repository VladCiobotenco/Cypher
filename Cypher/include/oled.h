#pragma once

#include <stdint.h>
#include <stdbool.h>
#include "esp_err.h"
#include "driver/gpio.h"
#include "driver/i2c_master.h"

#ifdef __cplusplus
extern "C" {
#endif

#define OLED_WIDTH          128
#define OLED_HEIGHT         64
#define OLED_PAGES          (OLED_HEIGHT / 8)
#define OLED_MAX_COLS       (OLED_WIDTH / 6) /* 21 chars/line with 5x7 + 1px spacing */

typedef struct {
    i2c_port_num_t i2c_port;
    gpio_num_t     sda_pin;
    gpio_num_t     scl_pin;
    uint8_t        i2c_addr;     /* Typically 0x3C (or 0x3D) */
    uint32_t       clk_speed_hz; /* Typically 400000 (400 kHz) */
} oled_config_t;

/**
 * @brief Initialize I2C master bus and SSD1306 128x64 OLED display.
 */
esp_err_t oled_init(const oled_config_t *config);

/**
 * @brief Returns true if the OLED initialized and is ready to accept draw calls.
 */
bool oled_is_ready(void);

/**
 * @brief Clear the internal framebuffer (call oled_flush() to push to display).
 */
void oled_clear(void);

/**
 * @brief Clear a single text row (page 0..7).
 */
void oled_clear_line(uint8_t page);

/**
 * @brief Draw a null-terminated ASCII string at text column (0..20) and page (0..7).
 */
void oled_draw_str(uint8_t col, uint8_t page, const char *str);

/**
 * @brief Draw a 1-pixel horizontal divider line across a page (0..7).
 */
void oled_draw_hline(uint8_t page);

/**
 * @brief Flush the internal framebuffer to the SSD1306 over I2C.
 */
esp_err_t oled_flush(void);

#ifdef __cplusplus
}
#endif
