#pragma once

#include <cstdint>

#include "driver/gpio.h"
#include "driver/uart.h"

// R307 confirmation codes (TIMEOUT and COMM_ERR are local to the driver)
enum class FpStatus : uint8_t
{
    OK = 0x00,
    PACKET_RECEIVE_ERR = 0x01,
    NO_FINGER = 0x02,
    IMAGE_FAIL = 0x03,
    IMAGE_MESSY = 0x06,
    FEATURE_FAIL = 0x07,
    NO_MATCH = 0x08,
    NOT_FOUND = 0x09,
    ENROLL_MISMATCH = 0x0A,
    BAD_LOCATION = 0x0B,
    DB_RANGE_FAIL = 0x0C,
    DELETE_FAIL = 0x10,
    PASS_FAIL = 0x13,
    INVALID_IMAGE = 0x15,
    FLASH_ERR = 0x18,
    TIMEOUT = 0xFE,
    COMM_ERR = 0xFF
};

struct FpConfig
{
    uart_port_t port;
    gpio_num_t txPin;
    gpio_num_t rxPin;
    int baudRate;
    uint32_t address;
    uint32_t password;
};

struct FpSysParams
{
    uint16_t statusReg;
    uint16_t systemId;
    uint16_t capacity;
    uint16_t securityLevel;
    uint32_t deviceAddress;
    uint16_t packetLengthCode;
    uint16_t baudMultiplier; // Baud rate = 9600 * multiplier
};

// Configure the UART used by the fingerprint sensor.
void initFingerprint(const FpConfig &config);
// Handshake with the sensor.
FpStatus fpVerifyPassword();
FpStatus fpReadSysParams(FpSysParams &params);
// Capture an image. Returns NO_FINGER if the sensor is free.
FpStatus fpGetImage();
// Extract the features of the last image into buffer 1 or 2.
FpStatus fpImageToTemplate(uint8_t bufferId);
// Combine buffers 1 and 2 into one template.
FpStatus fpCreateModel();
// Save the template from a buffer into a flash slot.
FpStatus fpStoreModel(uint8_t bufferId, uint16_t slotId);
// Search slots [startSlot, startSlot + count) for the template in a buffer.
// matchedId and confidence are valid only when the result is OK.
FpStatus fpSearch(uint8_t bufferId, uint16_t startSlot, uint16_t count,
                  uint16_t &matchedId, uint16_t &confidence);
// Delete count templates, starting at slotId.
FpStatus fpDeleteModel(uint16_t slotId, uint16_t count);
const char *fpStatusToStr(FpStatus status);
