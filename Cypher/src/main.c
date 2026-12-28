#include <stdio.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "esp_log.h"
#include "fingerprint.h"

static const char *TAG = "CYPHER_FP_TEST";

/* Hardware wiring (from Cypher implementation plan) */
#define FP_UART_PORT        UART_NUM_2
#define FP_RX_PIN           GPIO_NUM_16  /* ESP32 RX <- Sensor TX */
#define FP_TX_PIN           GPIO_NUM_17  /* ESP32 TX -> Sensor RX */
#define FP_BAUD_RATE        57600

/* Test configuration */
#define ENROLL_SLOT_ID      1
#define POLL_INTERVAL_MS    100
#define RELEASE_DEBOUNCE_MS 300

typedef enum {
    STATE_INIT = 0,
    STATE_ENROLL_SCAN_1,
    STATE_ENROLL_WAIT_RELEASE_1,
    STATE_ENROLL_SCAN_2,
    STATE_ENROLL_WAIT_RELEASE_FINAL,
    STATE_VERIFY_WAIT_FINGER,
    STATE_VERIFY_WAIT_RELEASE,
} fp_test_state_t;

static const char *state_name(fp_test_state_t st)
{
    switch (st) {
        case STATE_INIT:                      return "INIT";
        case STATE_ENROLL_SCAN_1:             return "ENROLL_SCAN_1";
        case STATE_ENROLL_WAIT_RELEASE_1:     return "ENROLL_WAIT_RELEASE_1";
        case STATE_ENROLL_SCAN_2:             return "ENROLL_SCAN_2";
        case STATE_ENROLL_WAIT_RELEASE_FINAL: return "ENROLL_WAIT_RELEASE_FINAL";
        case STATE_VERIFY_WAIT_FINGER:        return "VERIFY_WAIT_FINGER";
        case STATE_VERIFY_WAIT_RELEASE:       return "VERIFY_WAIT_RELEASE";
        default:                              return "UNKNOWN";
    }
}

static void transition_to(fp_test_state_t *current, fp_test_state_t next, bool *prompt_shown)
{
    ESP_LOGI(TAG, "State: %s -> %s", state_name(*current), state_name(next));
    *current = next;
    *prompt_shown = false;
}

void app_main(void)
{
    ESP_LOGI(TAG, "==========================================");
    ESP_LOGI(TAG, "   Cypher — Fingerprint FSM Test");
    ESP_LOGI(TAG, "   UART2: RX=GPIO%d, TX=GPIO%d @ %d baud",
             FP_RX_PIN, FP_TX_PIN, FP_BAUD_RATE);
    ESP_LOGI(TAG, "==========================================");

    const fp_config_t cfg = {
        .uart_port = FP_UART_PORT,
        .tx_pin    = FP_TX_PIN,
        .rx_pin    = FP_RX_PIN,
        .baud_rate = FP_BAUD_RATE,
        .address   = 0xFFFFFFFF,
        .password  = 0x00000000,
    };

    ESP_ERROR_CHECK(fp_init(&cfg));

    fp_test_state_t state = STATE_INIT;
    bool prompt_shown = false;

    while (1) {
        switch (state) {
            case STATE_INIT: {
                ESP_LOGI(TAG, "Connecting to fingerprint sensor...");
                fp_status_t st = fp_verify_password();
                if (st != FP_OK) {
                    ESP_LOGE(TAG, "Sensor handshake failed: %s (0x%02X). "
                                  "Check VCC, GND, and TX<->RX crossover. Retrying in 2s...",
                             fp_status_to_str(st), st);
                    vTaskDelay(pdMS_TO_TICKS(2000));
                    break;
                }

                fp_sys_params_t params = {0};
                if (fp_read_sys_params(&params) == FP_OK) {
                    ESP_LOGI(TAG, "Sensor ready! Capacity: %u slots | Security level: %u | Baud: %u",
                             params.capacity, params.security_level,
                             (unsigned)(params.baud_multiplier * 9600));
                } else {
                    ESP_LOGI(TAG, "Sensor ready!");
                }

                /* Clear slot #1 on boot so every test starts fresh */
                st = fp_delete_model(ENROLL_SLOT_ID, 1);
                if (st == FP_OK) {
                    ESP_LOGI(TAG, "Cleared slot #%d for fresh enrollment.", ENROLL_SLOT_ID);
                } else {
                    ESP_LOGW(TAG, "Could not clear slot #%d (%s) — continuing anyway.",
                             ENROLL_SLOT_ID, fp_status_to_str(st));
                }

                transition_to(&state, STATE_ENROLL_SCAN_1, &prompt_shown);
                break;
            }

            case STATE_ENROLL_SCAN_1: {
                if (!prompt_shown) {
                    ESP_LOGI(TAG, "[ENROLL 1/2] Place your finger on the sensor...");
                    prompt_shown = true;
                }

                fp_status_t st = fp_get_image();
                if (st == FP_NO_FINGER) {
                    vTaskDelay(pdMS_TO_TICKS(POLL_INTERVAL_MS));
                    break;
                }
                if (st != FP_OK) {
                    ESP_LOGW(TAG, "[ENROLL 1/2] Image capture failed (%s). Try again.",
                             fp_status_to_str(st));
                    vTaskDelay(pdMS_TO_TICKS(500));
                    break;
                }

                st = fp_image_to_tz(1);
                if (st != FP_OK) {
                    ESP_LOGW(TAG, "[ENROLL 1/2] Could not extract features (%s). Lift and try again.",
                             fp_status_to_str(st));
                    vTaskDelay(pdMS_TO_TICKS(500));
                    break;
                }

                ESP_LOGI(TAG, "[ENROLL 1/2] First scan captured!");
                transition_to(&state, STATE_ENROLL_WAIT_RELEASE_1, &prompt_shown);
                break;
            }

            case STATE_ENROLL_WAIT_RELEASE_1: {
                if (!prompt_shown) {
                    ESP_LOGI(TAG, "[ENROLL] Lift your finger off the sensor...");
                    prompt_shown = true;
                }

                if (fp_get_image() == FP_NO_FINGER) {
                    vTaskDelay(pdMS_TO_TICKS(RELEASE_DEBOUNCE_MS));
                    transition_to(&state, STATE_ENROLL_SCAN_2, &prompt_shown);
                } else {
                    vTaskDelay(pdMS_TO_TICKS(POLL_INTERVAL_MS));
                }
                break;
            }

            case STATE_ENROLL_SCAN_2: {
                if (!prompt_shown) {
                    ESP_LOGI(TAG, "[ENROLL 2/2] Place the SAME finger on the sensor again...");
                    prompt_shown = true;
                }

                fp_status_t st = fp_get_image();
                if (st == FP_NO_FINGER) {
                    vTaskDelay(pdMS_TO_TICKS(POLL_INTERVAL_MS));
                    break;
                }
                if (st != FP_OK) {
                    ESP_LOGW(TAG, "[ENROLL 2/2] Image capture failed (%s). Try again.",
                             fp_status_to_str(st));
                    vTaskDelay(pdMS_TO_TICKS(500));
                    break;
                }

                st = fp_image_to_tz(2);
                if (st != FP_OK) {
                    ESP_LOGW(TAG, "[ENROLL 2/2] Could not extract features (%s). Lift and try again.",
                             fp_status_to_str(st));
                    vTaskDelay(pdMS_TO_TICKS(500));
                    break;
                }

                st = fp_create_model();
                if (st == FP_ENROLL_MISMATCH) {
                    ESP_LOGW(TAG, "[ENROLL] The two scans did not match! Restarting enrollment...");
                    /* Wait for finger removal before restarting scan 1 */
                    while (fp_get_image() != FP_NO_FINGER) {
                        vTaskDelay(pdMS_TO_TICKS(POLL_INTERVAL_MS));
                    }
                    vTaskDelay(pdMS_TO_TICKS(RELEASE_DEBOUNCE_MS));
                    transition_to(&state, STATE_ENROLL_SCAN_1, &prompt_shown);
                    break;
                } else if (st != FP_OK) {
                    ESP_LOGE(TAG, "[ENROLL] Failed to create model (%s). Restarting...",
                             fp_status_to_str(st));
                    transition_to(&state, STATE_ENROLL_SCAN_1, &prompt_shown);
                    break;
                }

                st = fp_store_model(1, ENROLL_SLOT_ID);
                if (st != FP_OK) {
                    ESP_LOGE(TAG, "[ENROLL] Failed to store model in slot #%d (%s). Restarting...",
                             ENROLL_SLOT_ID, fp_status_to_str(st));
                    transition_to(&state, STATE_ENROLL_SCAN_1, &prompt_shown);
                    break;
                }

                ESP_LOGI(TAG, "[ENROLL] SUCCESS! Fingerprint stored in slot #%d.", ENROLL_SLOT_ID);
                transition_to(&state, STATE_ENROLL_WAIT_RELEASE_FINAL, &prompt_shown);
                break;
            }

            case STATE_ENROLL_WAIT_RELEASE_FINAL: {
                if (!prompt_shown) {
                    ESP_LOGI(TAG, "[ENROLL] Lift your finger to enter VERIFY mode...");
                    prompt_shown = true;
                }

                if (fp_get_image() == FP_NO_FINGER) {
                    vTaskDelay(pdMS_TO_TICKS(RELEASE_DEBOUNCE_MS));
                    transition_to(&state, STATE_VERIFY_WAIT_FINGER, &prompt_shown);
                } else {
                    vTaskDelay(pdMS_TO_TICKS(POLL_INTERVAL_MS));
                }
                break;
            }

            case STATE_VERIFY_WAIT_FINGER: {
                if (!prompt_shown) {
                    ESP_LOGI(TAG, "[VERIFY] Place any finger to check against slot #%d (reset ESP32 to re-enroll)...",
                             ENROLL_SLOT_ID);
                    prompt_shown = true;
                }

                fp_status_t st = fp_get_image();
                if (st == FP_NO_FINGER) {
                    vTaskDelay(pdMS_TO_TICKS(POLL_INTERVAL_MS));
                    break;
                }
                if (st != FP_OK) {
                    ESP_LOGW(TAG, "[VERIFY] Image capture failed (%s).", fp_status_to_str(st));
                    transition_to(&state, STATE_VERIFY_WAIT_RELEASE, &prompt_shown);
                    break;
                }

                st = fp_image_to_tz(1);
                if (st != FP_OK) {
                    ESP_LOGW(TAG, "[VERIFY] Could not extract features (%s).", fp_status_to_str(st));
                    transition_to(&state, STATE_VERIFY_WAIT_RELEASE, &prompt_shown);
                    break;
                }

                uint16_t matched_id = 0;
                uint16_t confidence = 0;
                st = fp_search(1, ENROLL_SLOT_ID, 1, &matched_id, &confidence);

                if (st == FP_OK) {
                    ESP_LOGI(TAG, ">>> MATCH! Finger matches stored slot #%u (confidence: %u) <<<",
                             matched_id, confidence);
                } else if (st == FP_NOT_FOUND || st == FP_NO_MATCH) {
                    ESP_LOGW(TAG, ">>> NO MATCH! Finger does NOT match stored slot #%d <<<",
                             ENROLL_SLOT_ID);
                } else {
                    ESP_LOGE(TAG, "[VERIFY] Search error: %s (0x%02X)", fp_status_to_str(st), st);
                }

                transition_to(&state, STATE_VERIFY_WAIT_RELEASE, &prompt_shown);
                break;
            }

            case STATE_VERIFY_WAIT_RELEASE: {
                if (fp_get_image() == FP_NO_FINGER) {
                    vTaskDelay(pdMS_TO_TICKS(RELEASE_DEBOUNCE_MS));
                    transition_to(&state, STATE_VERIFY_WAIT_FINGER, &prompt_shown);
                } else {
                    vTaskDelay(pdMS_TO_TICKS(POLL_INTERVAL_MS));
                }
                break;
            }
        }
    }
}
