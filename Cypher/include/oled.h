#pragma once

#include <cstdint>

#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "esp_err.h"

constexpr int OLED_WIDTH = 128;
constexpr int OLED_HEIGHT = 64;
constexpr int OLED_PAGES = OLED_HEIGHT / 8;

struct OledConfig
{
    i2c_port_num_t port;
    gpio_num_t sdaPin;
    gpio_num_t sclPin;
    uint8_t address;
    uint32_t clockHz;
};

// Create the I2C bus and initialize the SSD1306 128x64 display.
esp_err_t initOled(const OledConfig &config);
bool oledIsReady();
// Bus created by initOled(), shared with the other I2C devices.
i2c_master_bus_handle_t oledGetBus();

// The functions below only change the framebuffer.
// Call oledFlush() to send it to the display.
void oledClear();
void oledClearLine(uint8_t page);
// column: 0..20 (6 px per character), page: 0..7
void oledPrint(uint8_t column, uint8_t page, const char *text);
void oledDrawDivider(uint8_t page);
esp_err_t oledFlush();
