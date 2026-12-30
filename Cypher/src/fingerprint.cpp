#include "fingerprint.h"

#include <algorithm>
#include <cstddef>
#include <cstring>

#include "esp_err.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "FINGERPRINT";

// Packet format: start (2) + address (4) + type (1) + length (2)
//                + payload (N) + checksum (2)
constexpr uint8_t START_HIGH = 0xEF;
constexpr uint8_t START_LOW = 0x01;
constexpr uint8_t PACKET_COMMAND = 0x01;
constexpr uint8_t PACKET_ACK = 0x07;
constexpr size_t HEADER_SIZE = 9;
constexpr size_t CHECKSUM_SIZE = 2;
constexpr size_t MAX_PAYLOAD = 64;

// Instruction codes
constexpr uint8_t CMD_GET_IMAGE = 0x01;
constexpr uint8_t CMD_IMAGE_TO_TEMPLATE = 0x02;
constexpr uint8_t CMD_SEARCH = 0x04;
constexpr uint8_t CMD_CREATE_MODEL = 0x05;
constexpr uint8_t CMD_STORE = 0x06;
constexpr uint8_t CMD_DELETE = 0x0C;
constexpr uint8_t CMD_READ_SYS_PARAMS = 0x0F;
constexpr uint8_t CMD_VERIFY_PASSWORD = 0x13;

constexpr int UART_RX_BUFFER = 256;
constexpr int ACK_TIMEOUT_MS = 1000;

static FpConfig cfg{};
static bool initialized = false;

static uint8_t highByte(uint16_t value)
{
    return static_cast<uint8_t>(value >> 8);
}

static uint8_t lowByte(uint16_t value)
{
    return static_cast<uint8_t>(value & 0xFF);
}

// Combine two 8-bit values into one 16-bit value.
static uint16_t combineBytes(uint8_t high, uint8_t low)
{
    return static_cast<uint16_t>((high << 8) | low);
}

// Write a 32-bit value, most significant byte first.
static void putUint32(uint8_t *data, uint32_t value)
{
    for (int i = 0; i < 4; ++i)
    {
        data[i] = static_cast<uint8_t>(value >> (24 - 8 * i));
    }
}

static uint16_t sumBytes(const uint8_t *data, size_t length)
{
    uint16_t sum = 0;
    for (size_t i = 0; i < length; ++i)
    {
        sum += data[i];
    }
    return sum;
}

void initFingerprint(const FpConfig &config)
{
    cfg = config;

    uart_config_t uartConfig = {};
    uartConfig.baud_rate = cfg.baudRate;
    uartConfig.data_bits = UART_DATA_8_BITS;
    uartConfig.parity = UART_PARITY_DISABLE;
    uartConfig.stop_bits = UART_STOP_BITS_1;
    uartConfig.flow_ctrl = UART_HW_FLOWCTRL_DISABLE;
    uartConfig.source_clk = UART_SCLK_DEFAULT;

    ESP_ERROR_CHECK(uart_driver_install(cfg.port, UART_RX_BUFFER, 0, 0, nullptr, 0));
    ESP_ERROR_CHECK(uart_param_config(cfg.port, &uartConfig));
    ESP_ERROR_CHECK(uart_set_pin(cfg.port, cfg.txPin, cfg.rxPin,
                                 UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE));
    ESP_ERROR_CHECK(uart_flush_input(cfg.port));
    initialized = true;
    ESP_LOGI(TAG, "UART initialized");
}

// Read exactly length bytes, or return false at the deadline.
static bool readExact(uint8_t *data, size_t length, TickType_t deadline)
{
    size_t received = 0;
    while (received < length)
    {
        const TickType_t remaining = deadline - xTaskGetTickCount();
        if (static_cast<int32_t>(remaining) <= 0)
        {
            return false;
        }
        const int count = uart_read_bytes(cfg.port, data + received,
                                          length - received, remaining);
        if (count > 0)
        {
            received += count;
        }
    }
    return true;
}

static bool sendCommand(const uint8_t *command, size_t length)
{
    uint8_t packet[HEADER_SIZE + MAX_PAYLOAD + CHECKSUM_SIZE];
    // The length field also counts the checksum.
    const uint16_t packetLength = static_cast<uint16_t>(length + CHECKSUM_SIZE);

    packet[0] = START_HIGH;
    packet[1] = START_LOW;
    putUint32(&packet[2], cfg.address);
    packet[6] = PACKET_COMMAND;
    packet[7] = highByte(packetLength);
    packet[8] = lowByte(packetLength);
    std::memcpy(&packet[HEADER_SIZE], command, length);

    // The checksum covers the type, length and payload.
    const uint16_t checksum = sumBytes(&packet[6], 3 + length);
    packet[HEADER_SIZE + length] = highByte(checksum);
    packet[HEADER_SIZE + length + 1] = lowByte(checksum);

    const size_t total = HEADER_SIZE + length + CHECKSUM_SIZE;
    uart_flush_input(cfg.port);
    return uart_write_bytes(cfg.port, packet, total) == static_cast<int>(total);
}

// Send a command and wait for the ACK packet.
// Up to maxParams bytes of the reply are copied into params.
static FpStatus transact(const uint8_t *command, size_t length,
                         uint8_t *params = nullptr, size_t maxParams = 0,
                         size_t *paramsLength = nullptr)
{
    if (!initialized || length == 0 || length > MAX_PAYLOAD)
    {
        return FpStatus::COMM_ERR;
    }
    if (!sendCommand(command, length))
    {
        return FpStatus::COMM_ERR;
    }

    // Wait for the start code.
    const TickType_t deadline = xTaskGetTickCount() + pdMS_TO_TICKS(ACK_TIMEOUT_MS);
    uint8_t previous = 0;
    uint8_t current = 0;
    while (previous != START_HIGH || current != START_LOW)
    {
        previous = current;
        if (!readExact(&current, 1, deadline))
        {
            return FpStatus::TIMEOUT;
        }
    }

    // Address (4) + type (1) + length (2)
    uint8_t header[7];
    if (!readExact(header, sizeof(header), deadline))
    {
        return FpStatus::TIMEOUT;
    }
    const uint8_t type = header[4];
    const uint16_t bodyLength = combineBytes(header[5], header[6]);
    if (type != PACKET_ACK || bodyLength < 1 + CHECKSUM_SIZE ||
        bodyLength > MAX_PAYLOAD + CHECKSUM_SIZE)
    {
        ESP_LOGW(TAG, "Unexpected ACK header: type=0x%02X length=%u", type, bodyLength);
        return FpStatus::COMM_ERR;
    }

    // Confirmation code (1) + parameters + checksum (2)
    uint8_t body[MAX_PAYLOAD + CHECKSUM_SIZE];
    if (!readExact(body, bodyLength, deadline))
    {
        return FpStatus::TIMEOUT;
    }
    const size_t payloadLength = bodyLength - CHECKSUM_SIZE;
    const uint16_t expected = static_cast<uint16_t>(
        sumBytes(&header[4], 3) + sumBytes(body, payloadLength));
    const uint16_t received = combineBytes(body[payloadLength], body[payloadLength + 1]);
    if (expected != received)
    {
        ESP_LOGW(TAG, "Checksum mismatch: expected=0x%04X received=0x%04X",
                 expected, received);
        return FpStatus::COMM_ERR;
    }

    const size_t available = payloadLength - 1;
    if (paramsLength != nullptr)
    {
        *paramsLength = available;
    }
    if (params != nullptr)
    {
        std::memcpy(params, &body[1], std::min(available, maxParams));
    }
    return static_cast<FpStatus>(body[0]);
}

FpStatus fpVerifyPassword()
{
    uint8_t command[5] = {CMD_VERIFY_PASSWORD};
    putUint32(&command[1], cfg.password);
    return transact(command, sizeof(command));
}

FpStatus fpReadSysParams(FpSysParams &params)
{
    const uint8_t command[] = {CMD_READ_SYS_PARAMS};
    uint8_t data[16] = {};
    size_t length = 0;
    const FpStatus status = transact(command, sizeof(command), data, sizeof(data), &length);
    if (status != FpStatus::OK)
    {
        return status;
    }
    if (length < sizeof(data))
    {
        return FpStatus::COMM_ERR;
    }

    params.statusReg = combineBytes(data[0], data[1]);
    params.systemId = combineBytes(data[2], data[3]);
    params.capacity = combineBytes(data[4], data[5]);
    params.securityLevel = combineBytes(data[6], data[7]);
    params.deviceAddress =
        (static_cast<uint32_t>(combineBytes(data[8], data[9])) << 16) |
        combineBytes(data[10], data[11]);
    params.packetLengthCode = combineBytes(data[12], data[13]);
    params.baudMultiplier = combineBytes(data[14], data[15]);
    return FpStatus::OK;
}

FpStatus fpGetImage()
{
    const uint8_t command[] = {CMD_GET_IMAGE};
    return transact(command, sizeof(command));
}

FpStatus fpImageToTemplate(uint8_t bufferId)
{
    const uint8_t command[] = {CMD_IMAGE_TO_TEMPLATE, bufferId};
    return transact(command, sizeof(command));
}

FpStatus fpCreateModel()
{
    const uint8_t command[] = {CMD_CREATE_MODEL};
    return transact(command, sizeof(command));
}

FpStatus fpStoreModel(uint8_t bufferId, uint16_t slotId)
{
    const uint8_t command[] = {CMD_STORE, bufferId,
                               highByte(slotId), lowByte(slotId)};
    return transact(command, sizeof(command));
}

FpStatus fpSearch(uint8_t bufferId, uint16_t startSlot, uint16_t count,
                  uint16_t &matchedId, uint16_t &confidence)
{
    const uint8_t command[] = {CMD_SEARCH, bufferId,
                               highByte(startSlot), lowByte(startSlot),
                               highByte(count), lowByte(count)};
    uint8_t data[4] = {};
    size_t length = 0;
    const FpStatus status = transact(command, sizeof(command), data, sizeof(data), &length);
    if (status == FpStatus::OK && length >= sizeof(data))
    {
        matchedId = combineBytes(data[0], data[1]);
        confidence = combineBytes(data[2], data[3]);
    }
    return status;
}

FpStatus fpDeleteModel(uint16_t slotId, uint16_t count)
{
    const uint8_t command[] = {CMD_DELETE,
                               highByte(slotId), lowByte(slotId),
                               highByte(count), lowByte(count)};
    return transact(command, sizeof(command));
}

const char *fpStatusToStr(FpStatus status)
{
    switch (status)
    {
    case FpStatus::OK: return "OK";
    case FpStatus::PACKET_RECEIVE_ERR: return "Packet receive error";
    case FpStatus::NO_FINGER: return "No finger detected";
    case FpStatus::IMAGE_FAIL: return "Failed to capture image";
    case FpStatus::IMAGE_MESSY: return "Image too messy";
    case FpStatus::FEATURE_FAIL: return "Feature extraction failed";
    case FpStatus::NO_MATCH: return "No match";
    case FpStatus::NOT_FOUND: return "Not found in database";
    case FpStatus::ENROLL_MISMATCH: return "Enrollment scans did not match";
    case FpStatus::BAD_LOCATION: return "Invalid slot ID";
    case FpStatus::DB_RANGE_FAIL: return "Database range error";
    case FpStatus::DELETE_FAIL: return "Failed to delete slot";
    case FpStatus::PASS_FAIL: return "Wrong sensor password";
    case FpStatus::INVALID_IMAGE: return "Invalid image buffer";
    case FpStatus::FLASH_ERR: return "Sensor flash write error";
    case FpStatus::TIMEOUT: return "UART timeout (check wiring/power)";
    case FpStatus::COMM_ERR: return "UART communication/checksum error";
    default: return "Unknown error";
    }
}
