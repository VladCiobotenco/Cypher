#pragma once

#include <stdint.h>
#include <stdbool.h>
#include "driver/uart.h"
#include "driver/gpio.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Standard AS608 / R307 / R503 / FPM10A confirmation codes */
typedef enum {
    FP_OK                  = 0x00,
    FP_PACKET_RECEIVE_ERR  = 0x01,
    FP_NO_FINGER           = 0x02,
    FP_IMAGE_FAIL          = 0x03,
    FP_IMAGE_MESSY         = 0x06,
    FP_FEATURE_FAIL        = 0x07,
    FP_NO_MATCH            = 0x08,
    FP_NOT_FOUND           = 0x09,
    FP_ENROLL_MISMATCH     = 0x0A,
    FP_BAD_LOCATION        = 0x0B,
    FP_DB_RANGE_FAIL       = 0x0C,
    FP_DELETE_FAIL         = 0x10,
    FP_PASS_FAIL           = 0x13,
    FP_INVALID_IMAGE       = 0x15,
    FP_FLASH_ERR           = 0x18,
    FP_TIMEOUT             = 0xFE,
    FP_COMM_ERR            = 0xFF,
} fp_status_t;

typedef struct {
    uart_port_t uart_port;
    gpio_num_t  tx_pin;
    gpio_num_t  rx_pin;
    int         baud_rate;
    uint32_t    address;
    uint32_t    password;
} fp_config_t;

typedef struct {
    uint16_t status_reg;
    uint16_t system_id;
    uint16_t capacity;
    uint16_t security_level;
    uint32_t device_addr;
    uint16_t packet_len_code;
    uint16_t baud_multiplier;
} fp_sys_params_t;

/**
 * @brief Initialize UART peripheral for the fingerprint sensor.
 */
esp_err_t fp_init(const fp_config_t *config);

/**
 * @brief Verify sensor handshake password (default 0x00000000).
 */
fp_status_t fp_verify_password(void);

/**
 * @brief Read sensor system parameters (capacity, security level, baud, etc.).
 */
fp_status_t fp_read_sys_params(fp_sys_params_t *out_params);

/**
 * @brief Capture a fingerprint image into the sensor's ImageBuffer.
 * @return FP_OK if finger detected & captured, FP_NO_FINGER if no finger on sensor.
 */
fp_status_t fp_get_image(void);

/**
 * @brief Convert the captured ImageBuffer into a feature template in CharBuffer1 or CharBuffer2.
 * @param buffer_id 1 or 2.
 */
fp_status_t fp_image_to_tz(uint8_t buffer_id);

/**
 * @brief Combine CharBuffer1 and CharBuffer2 into a single enrollment template.
 */
fp_status_t fp_create_model(void);

/**
 * @brief Store the template from CharBuffer into flash slot page_id.
 * @param buffer_id 1 or 2 (typically 1).
 * @param page_id   Slot ID (e.g., 1..capacity).
 */
fp_status_t fp_store_model(uint8_t buffer_id, uint16_t page_id);

/**
 * @brief Search flash slots [start_page, start_page + count) against CharBuffer.
 * @param buffer_id      1 or 2 (typically 1).
 * @param start_page     First slot ID to search.
 * @param page_count     Number of slots to search.
 * @param out_page_id    Matched slot ID (valid when returning FP_OK).
 * @param out_confidence Match confidence score (valid when returning FP_OK).
 */
fp_status_t fp_search(uint8_t buffer_id, uint16_t start_page, uint16_t page_count,
                      uint16_t *out_page_id, uint16_t *out_confidence);

/**
 * @brief Delete `count` stored templates starting at `page_id`.
 */
fp_status_t fp_delete_model(uint16_t page_id, uint16_t count);

/**
 * @brief Human-readable description of an fp_status_t code.
 */
const char *fp_status_to_str(fp_status_t status);

#ifdef __cplusplus
}
#endif
