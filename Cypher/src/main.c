#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/semphr.h"
#include "esp_log.h"
#include "fingerprint.h"
#include "oled.h"
#include "endstop.h"

static const char *TAG = "CYPHER_MAIN";

/* =========================================================================
 * Hardware Pinout (ESP32 DevKit, USB-powered)
 * ========================================================================= */
/* R307 Fingerprint Sensor (UART2 @ 57600 baud, 5V from VIN) */
#define FP_UART_PORT        UART_NUM_2
#define FP_RX_PIN           GPIO_NUM_16  /* ESP32 RX <- R307 Pin 3 (TXD, Yellow) */
#define FP_TX_PIN           GPIO_NUM_17  /* ESP32 TX -> R307 Pin 4 (RXD, White)  */
#define FP_BAUD_RATE        57600

/* 0.96" I2C OLED Display SSD1306 (I2C0 @ 400 kHz, 3.3V) */
#define OLED_I2C_PORT       I2C_NUM_0
#define OLED_SDA_PIN        GPIO_NUM_21  /* ESP32 SDA <-> OLED SDA */
#define OLED_SCL_PIN        GPIO_NUM_22  /* ESP32 SCL <-> OLED SCL */
#define OLED_I2C_ADDR       0x3C
#define OLED_I2C_CLK_HZ     400000

/* MakerBot Mechanical Endstop v1.2 (3.3V, active-LOW) + ESP32 Embedded LED */
#define ENDSTOP_SIG_PIN     GPIO_NUM_33  /* ESP32 Input (pull-up) <- Endstop SIG */
#define EMBEDDED_LED_PIN    GPIO_NUM_2   /* ESP32 DevKit built-in blue LED       */
#define ENDSTOP_DEBOUNCE_MS 30
#define ENDSTOP_POLL_MS     20

/* Fingerprint test configuration */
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

static SemaphoreHandle_t s_ui_mutex = NULL;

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

static const char *state_oled_label(fp_test_state_t st)
{
    switch (st) {
        case STATE_INIT:                      return "INIT";
        case STATE_ENROLL_SCAN_1:             return "ENROLL 1/2";
        case STATE_ENROLL_WAIT_RELEASE_1:     return "ENROLL WAIT";
        case STATE_ENROLL_SCAN_2:             return "ENROLL 2/2";
        case STATE_ENROLL_WAIT_RELEASE_FINAL: return "ENROLL DONE";
        case STATE_VERIFY_WAIT_FINGER:        return "VERIFY";
        case STATE_VERIFY_WAIT_RELEASE:       return "VERIFY WAIT";
        default:                              return "UNKNOWN";
    }
}

/* =========================================================================
 * OLED UI Rendering Helpers
 * ========================================================================= */
static void ui_draw_endstop_section_locked(const endstop_status_t *es)
{
    char line6[22];
    char line7[22];
    snprintf(line6, sizeof(line6), "ENDSTOP: %s", es->is_triggered ? "TRIGGERED" : "IDLE");
    snprintf(line7, sizeof(line7), "Trig:%-4lu LED:%s",
             (unsigned long)es->trigger_count,
             es->is_triggered ? "ON" : "OFF");

    oled_clear_line(6);
    oled_clear_line(7);
    oled_draw_str(0, 6, line6);
    oled_draw_str(0, 7, line7);
}

static void ui_update_fp(fp_test_state_t st, const char *detail1, const char *detail2)
{
    if (!oled_is_ready()) {
        return;
    }
    if (s_ui_mutex != NULL) {
        xSemaphoreTake(s_ui_mutex, portMAX_DELAY);
    }

    char line2[22];
    snprintf(line2, sizeof(line2), "FP: %s", state_oled_label(st));

    oled_clear_line(0);
    oled_draw_str(0, 0, "CYPHER  FP + ENDSTOP");
    oled_draw_hline(1);

    oled_clear_line(2);
    oled_draw_str(0, 2, line2);

    oled_clear_line(3);
    if (detail1 != NULL) {
        oled_draw_str(0, 3, detail1);
    }

    oled_clear_line(4);
    if (detail2 != NULL) {
        oled_draw_str(0, 4, detail2);
    }

    oled_draw_hline(5);
    endstop_status_t es = endstop_get_status();
    ui_draw_endstop_section_locked(&es);

    oled_flush();

    if (s_ui_mutex != NULL) {
        xSemaphoreGive(s_ui_mutex);
    }
}

static void ui_update_endstop(const endstop_status_t *es)
{
    if (!oled_is_ready() || es == NULL) {
        return;
    }
    if (s_ui_mutex != NULL) {
        xSemaphoreTake(s_ui_mutex, portMAX_DELAY);
    }

    ui_draw_endstop_section_locked(es);
    oled_flush();

    if (s_ui_mutex != NULL) {
        xSemaphoreGive(s_ui_mutex);
    }
}

static void transition_to(fp_test_state_t *current, fp_test_state_t next, bool *prompt_shown)
{
    ESP_LOGI(TAG, "State: %s -> %s", state_name(*current), state_name(next));
    *current = next;
    *prompt_shown = false;
}

/* =========================================================================
 * MakerBot Mechanical Endstop Trigger Section (FreeRTOS Task)
 *
 * Polls the MakerBot endstop every 20 ms (independent of UART2 blocking).
 * - When triggered (pressed): turns ON ESP32 embedded LED (GPIO 2),
 *   increments trigger counter, logs event, and refreshes OLED.
 * - When released: turns OFF ESP32 embedded LED (GPIO 2) and refreshes OLED.
 * ========================================================================= */
static void endstop_monitor_task(void *arg)
{
    (void)arg;
    while (1) {
        endstop_status_t es = endstop_poll();

        if (es.just_triggered) {
            ESP_LOGI(TAG, "[ENDSTOP] TRIGGERED! (total triggers: %lu) -> Embedded LED ON (GPIO%d)",
                     (unsigned long)es.trigger_count, EMBEDDED_LED_PIN);
            ui_update_endstop(&es);
        } else if (es.just_released) {
            ESP_LOGI(TAG, "[ENDSTOP] Released -> Embedded LED OFF (GPIO%d)", EMBEDDED_LED_PIN);
            ui_update_endstop(&es);
        }

        vTaskDelay(pdMS_TO_TICKS(ENDSTOP_POLL_MS));
    }
}

void app_main(void)
{
    ESP_LOGI(TAG, "==========================================");
    ESP_LOGI(TAG, "   Cypher — R307 + OLED + MakerBot Endstop");
    ESP_LOGI(TAG, "   UART2  : RX=GPIO%d, TX=GPIO%d @ %d baud",
             FP_RX_PIN, FP_TX_PIN, FP_BAUD_RATE);
    ESP_LOGI(TAG, "   OLED   : SDA=GPIO%d, SCL=GPIO%d @ 0x%02X",
             OLED_SDA_PIN, OLED_SCL_PIN, OLED_I2C_ADDR);
    ESP_LOGI(TAG, "   Endstop: SIG=GPIO%d -> Embedded LED=GPIO%d",
             ENDSTOP_SIG_PIN, EMBEDDED_LED_PIN);
    ESP_LOGI(TAG, "==========================================");

    s_ui_mutex = xSemaphoreCreateMutex();

    /* 1. Initialize MakerBot Mechanical Endstop + ESP32 Embedded LED */
    const endstop_config_t es_cfg = {
        .endstop_pin = ENDSTOP_SIG_PIN,
        .led_pin     = EMBEDDED_LED_PIN,
        .debounce_ms = ENDSTOP_DEBOUNCE_MS,
        .active_low  = true,
    };
    ESP_ERROR_CHECK(endstop_init(&es_cfg));

    /* 2. Initialize 0.96" SSD1306 I2C OLED (non-fatal if unplugged) */
    const oled_config_t oled_cfg = {
        .i2c_port     = OLED_I2C_PORT,
        .sda_pin      = OLED_SDA_PIN,
        .scl_pin      = OLED_SCL_PIN,
        .i2c_addr     = OLED_I2C_ADDR,
        .clk_speed_hz = OLED_I2C_CLK_HZ,
    };
    (void)oled_init(&oled_cfg);

    /* Start background endstop monitoring task for instant LED response */
    xTaskCreate(endstop_monitor_task, "endstop_task", 3072, NULL, 5, NULL);

    /* 3. Initialize R307 Fingerprint Sensor on UART2 */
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
                ui_update_fp(state, "Connecting R307...", NULL);

                fp_status_t st = fp_verify_password();
                if (st != FP_OK) {
                    ESP_LOGE(TAG, "Sensor handshake failed: %s (0x%02X). "
                                  "Check VCC, GND, and TX<->RX crossover. Retrying in 2s...",
                             fp_status_to_str(st), st);
                    ui_update_fp(state, "Handshake FAILED", "Check TX/RX & 5V");
                    vTaskDelay(pdMS_TO_TICKS(2000));
                    break;
                }

                fp_sys_params_t params = {0};
                if (fp_read_sys_params(&params) == FP_OK) {
                    ESP_LOGI(TAG, "Sensor ready! Capacity: %u slots | Security level: %u | Baud: %u",
                             params.capacity, params.security_level,
                             (unsigned)(params.baud_multiplier * 9600));
                    char cap_line[22];
                    snprintf(cap_line, sizeof(cap_line), "Slots:%u Sec:%u",
                             params.capacity, params.security_level);
                    ui_update_fp(state, "R307 Ready!", cap_line);
                } else {
                    ESP_LOGI(TAG, "Sensor ready!");
                    ui_update_fp(state, "R307 Ready!", NULL);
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
                    ui_update_fp(state, "Place finger on", "sensor (scan 1/2)");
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
                    ui_update_fp(state, "Capture failed", "Try again...");
                    vTaskDelay(pdMS_TO_TICKS(500));
                    break;
                }

                st = fp_image_to_tz(1);
                if (st != FP_OK) {
                    ESP_LOGW(TAG, "[ENROLL 1/2] Could not extract features (%s). Lift and try again.",
                             fp_status_to_str(st));
                    ui_update_fp(state, "Feature err", "Lift & try again");
                    vTaskDelay(pdMS_TO_TICKS(500));
                    break;
                }

                ESP_LOGI(TAG, "[ENROLL 1/2] First scan captured!");
                ui_update_fp(state, "Scan 1/2 OK!", "Lift your finger");
                transition_to(&state, STATE_ENROLL_WAIT_RELEASE_1, &prompt_shown);
                break;
            }

            case STATE_ENROLL_WAIT_RELEASE_1: {
                if (!prompt_shown) {
                    ESP_LOGI(TAG, "[ENROLL] Lift your finger off the sensor...");
                    ui_update_fp(state, "Lift finger off", "sensor...");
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
                    ui_update_fp(state, "Place SAME finger", "again (scan 2/2)");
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
                    ui_update_fp(state, "Capture failed", "Try again...");
                    vTaskDelay(pdMS_TO_TICKS(500));
                    break;
                }

                st = fp_image_to_tz(2);
                if (st != FP_OK) {
                    ESP_LOGW(TAG, "[ENROLL 2/2] Could not extract features (%s). Lift and try again.",
                             fp_status_to_str(st));
                    ui_update_fp(state, "Feature err", "Lift & try again");
                    vTaskDelay(pdMS_TO_TICKS(500));
                    break;
                }

                st = fp_create_model();
                if (st == FP_ENROLL_MISMATCH) {
                    ESP_LOGW(TAG, "[ENROLL] The two scans did not match! Restarting enrollment...");
                    ui_update_fp(state, "Scans MISMATCH!", "Lift to restart");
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
                    ui_update_fp(state, "Model err!", "Restarting...");
                    transition_to(&state, STATE_ENROLL_SCAN_1, &prompt_shown);
                    break;
                }

                st = fp_store_model(1, ENROLL_SLOT_ID);
                if (st != FP_OK) {
                    ESP_LOGE(TAG, "[ENROLL] Failed to store model in slot #%d (%s). Restarting...",
                             ENROLL_SLOT_ID, fp_status_to_str(st));
                    ui_update_fp(state, "Flash store err!", "Restarting...");
                    transition_to(&state, STATE_ENROLL_SCAN_1, &prompt_shown);
                    break;
                }

                ESP_LOGI(TAG, "[ENROLL] SUCCESS! Fingerprint stored in slot #%d.", ENROLL_SLOT_ID);
                ui_update_fp(state, "Enrolled slot #1!", "Lift finger...");
                transition_to(&state, STATE_ENROLL_WAIT_RELEASE_FINAL, &prompt_shown);
                break;
            }

            case STATE_ENROLL_WAIT_RELEASE_FINAL: {
                if (!prompt_shown) {
                    ESP_LOGI(TAG, "[ENROLL] Lift your finger to enter VERIFY mode...");
                    ui_update_fp(state, "Enrolled slot #1!", "Lift to verify...");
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
                    ui_update_fp(state, "Place any finger", "to verify...");
                    prompt_shown = true;
                }

                fp_status_t st = fp_get_image();
                if (st == FP_NO_FINGER) {
                    vTaskDelay(pdMS_TO_TICKS(POLL_INTERVAL_MS));
                    break;
                }
                if (st != FP_OK) {
                    ESP_LOGW(TAG, "[VERIFY] Image capture failed (%s).", fp_status_to_str(st));
                    ui_update_fp(state, "Capture failed", "Lift finger...");
                    transition_to(&state, STATE_VERIFY_WAIT_RELEASE, &prompt_shown);
                    break;
                }

                st = fp_image_to_tz(1);
                if (st != FP_OK) {
                    ESP_LOGW(TAG, "[VERIFY] Could not extract features (%s).", fp_status_to_str(st));
                    ui_update_fp(state, "Feature err", "Lift finger...");
                    transition_to(&state, STATE_VERIFY_WAIT_RELEASE, &prompt_shown);
                    break;
                }

                uint16_t matched_id = 0;
                uint16_t confidence = 0;
                st = fp_search(1, ENROLL_SLOT_ID, 1, &matched_id, &confidence);

                if (st == FP_OK) {
                    ESP_LOGI(TAG, ">>> MATCH! Finger matches stored slot #%u (confidence: %u) <<<",
                             matched_id, confidence);
                    char conf_line[22];
                    snprintf(conf_line, sizeof(conf_line), "Slot #%u Conf:%u", matched_id, confidence);
                    ui_update_fp(state, ">>> MATCH! <<<", conf_line);
                } else if (st == FP_NOT_FOUND || st == FP_NO_MATCH) {
                    ESP_LOGW(TAG, ">>> NO MATCH! Finger does NOT match stored slot #%d <<<",
                             ENROLL_SLOT_ID);
                    ui_update_fp(state, ">>> NO MATCH! <<<", "Access denied");
                } else {
                    ESP_LOGE(TAG, "[VERIFY] Search error: %s (0x%02X)", fp_status_to_str(st), st);
                    ui_update_fp(state, "Search error", "Lift finger...");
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
