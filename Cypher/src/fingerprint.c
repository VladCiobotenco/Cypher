#include "fingerprint.h"

#include <string.h>
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

static const char *TAG = "FP_DRV";

/* Protocol constants */
#define FP_START_CODE_HI   0xEF
#define FP_START_CODE_LO   0x01

#define FP_PKT_COMMAND     0x01
#define FP_PKT_DATA        0x02
#define FP_PKT_ACK         0x07
#define FP_PKT_END_DATA    0x08

/* Instruction codes */
#define FP_CMD_GEN_IMG     0x01
#define FP_CMD_IMG_2_TZ    0x02
#define FP_CMD_MATCH       0x03
#define FP_CMD_SEARCH      0x04
#define FP_CMD_REG_MODEL   0x05
#define FP_CMD_STORE       0x06
#define FP_CMD_DELETE_CHAR 0x0C
#define FP_CMD_READ_SYSP   0x0F
#define FP_CMD_VFY_PWD     0x13

#define FP_UART_RX_BUF_SZ  256
#define FP_MAX_PAYLOAD_SZ  64
#define FP_ACK_TIMEOUT_MS  1000

static fp_config_t s_cfg = {
    .uart_port = UART_NUM_2,
    .tx_pin    = GPIO_NUM_17,
    .rx_pin    = GPIO_NUM_16,
    .baud_rate = 57600,
    .address   = 0xFFFFFFFF,
    .password  = 0x00000000,
};

static bool s_initialized = false;

esp_err_t fp_init(const fp_config_t *config)
{
    if (config != NULL) {
        s_cfg = *config;
    }

    const uart_config_t uart_cfg = {
        .baud_rate  = s_cfg.baud_rate,
        .data_bits  = UART_DATA_8_BITS,
        .parity     = UART_PARITY_DISABLE,
        .stop_bits  = UART_STOP_BITS_1,
        .flow_ctrl  = UART_HW_FLOWCTRL_DISABLE,
        .source_clk = UART_SCLK_DEFAULT,
    };

    esp_err_t err = uart_driver_install(s_cfg.uart_port, FP_UART_RX_BUF_SZ, 0, 0, NULL, 0);
    if (err != ESP_OK && err != ESP_ERR_INVALID_STATE) {
        ESP_LOGE(TAG, "uart_driver_install failed: %s", esp_err_to_name(err));
        return err;
    }

    err = uart_param_config(s_cfg.uart_port, &uart_cfg);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "uart_param_config failed: %s", esp_err_to_name(err));
        return err;
    }

    err = uart_set_pin(s_cfg.uart_port, s_cfg.tx_pin, s_cfg.rx_pin,
                       UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE);
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "uart_set_pin failed: %s", esp_err_to_name(err));
        return err;
    }

    uart_flush_input(s_cfg.uart_port);
    s_initialized = true;
    return ESP_OK;
}

static bool uart_read_exact(uint8_t *buf, size_t len, TickType_t deadline)
{
    size_t got = 0;
    while (got < len) {
        TickType_t now = xTaskGetTickCount();
        if ((int32_t)(deadline - now) <= 0) {
            return false;
        }
        TickType_t rem = deadline - now;
        int n = uart_read_bytes(s_cfg.uart_port, buf + got, len - got, rem);
        if (n > 0) {
            got += (size_t)n;
        }
    }
    return true;
}

static fp_status_t fp_transact(const uint8_t *cmd_payload, uint16_t cmd_len,
                               uint8_t *ack_params, uint16_t max_ack_params,
                               uint16_t *out_ack_params_len)
{
    if (!s_initialized || cmd_payload == NULL || cmd_len == 0 || cmd_len > FP_MAX_PAYLOAD_SZ) {
        return FP_COMM_ERR;
    }

    /* Build command packet */
    uint8_t tx_buf[9 + FP_MAX_PAYLOAD_SZ + 2];
    uint16_t pkt_len = (uint16_t)(cmd_len + 2); /* payload + 2-byte checksum */

    tx_buf[0] = FP_START_CODE_HI;
    tx_buf[1] = FP_START_CODE_LO;
    tx_buf[2] = (uint8_t)((s_cfg.address >> 24) & 0xFF);
    tx_buf[3] = (uint8_t)((s_cfg.address >> 16) & 0xFF);
    tx_buf[4] = (uint8_t)((s_cfg.address >> 8) & 0xFF);
    tx_buf[5] = (uint8_t)(s_cfg.address & 0xFF);
    tx_buf[6] = FP_PKT_COMMAND;
    tx_buf[7] = (uint8_t)((pkt_len >> 8) & 0xFF);
    tx_buf[8] = (uint8_t)(pkt_len & 0xFF);

    memcpy(&tx_buf[9], cmd_payload, cmd_len);

    uint16_t checksum = (uint16_t)(tx_buf[6] + tx_buf[7] + tx_buf[8]);
    for (uint16_t i = 0; i < cmd_len; i++) {
        checksum = (uint16_t)(checksum + cmd_payload[i]);
    }
    tx_buf[9 + cmd_len]     = (uint8_t)((checksum >> 8) & 0xFF);
    tx_buf[9 + cmd_len + 1] = (uint8_t)(checksum & 0xFF);

    uart_flush_input(s_cfg.uart_port);
    int written = uart_write_bytes(s_cfg.uart_port, tx_buf, (size_t)(9 + cmd_len + 2));
    if (written != (int)(9 + cmd_len + 2)) {
        return FP_COMM_ERR;
    }

    /* Wait for ACK header 0xEF 0x01 */
    TickType_t deadline = xTaskGetTickCount() + pdMS_TO_TICKS(FP_ACK_TIMEOUT_MS);
    uint8_t prev = 0;
    uint8_t cur = 0;
    bool synced = false;

    while (!synced) {
        if (!uart_read_exact(&cur, 1, deadline)) {
            return FP_TIMEOUT;
        }
        if (prev == FP_START_CODE_HI && cur == FP_START_CODE_LO) {
            synced = true;
        }
        prev = cur;
    }

    /* Read address (4) + pid (1) + length (2) */
    uint8_t hdr[7];
    if (!uart_read_exact(hdr, sizeof(hdr), deadline)) {
        return FP_TIMEOUT;
    }

    uint8_t  pid    = hdr[4];
    uint16_t rx_len = (uint16_t)(((uint16_t)hdr[5] << 8) | hdr[6]);
    if (pid != FP_PKT_ACK || rx_len < 3 || rx_len > (FP_MAX_PAYLOAD_SZ + 2)) {
        ESP_LOGW(TAG, "Unexpected ACK header: pid=0x%02X len=%u", pid, rx_len);
        return FP_COMM_ERR;
    }

    uint8_t body[FP_MAX_PAYLOAD_SZ + 2];
    if (!uart_read_exact(body, rx_len, deadline)) {
        return FP_TIMEOUT;
    }

    uint16_t payload_len = (uint16_t)(rx_len - 2);
    uint16_t calc_ck = (uint16_t)(pid + hdr[5] + hdr[6]);
    for (uint16_t i = 0; i < payload_len; i++) {
        calc_ck = (uint16_t)(calc_ck + body[i]);
    }
    uint16_t rx_ck = (uint16_t)(((uint16_t)body[payload_len] << 8) | body[payload_len + 1]);
    if (calc_ck != rx_ck) {
        ESP_LOGW(TAG, "Checksum mismatch: calc=0x%04X rx=0x%04X", calc_ck, rx_ck);
        return FP_COMM_ERR;
    }

    fp_status_t status = (fp_status_t)body[0];
    uint16_t param_len = (uint16_t)(payload_len - 1);

    if (out_ack_params_len != NULL) {
        *out_ack_params_len = param_len;
    }
    if (ack_params != NULL && param_len > 0) {
        uint16_t copy_len = (param_len < max_ack_params) ? param_len : max_ack_params;
        memcpy(ack_params, &body[1], copy_len);
    }

    return status;
}

fp_status_t fp_verify_password(void)
{
    uint8_t cmd[5] = {
        FP_CMD_VFY_PWD,
        (uint8_t)((s_cfg.password >> 24) & 0xFF),
        (uint8_t)((s_cfg.password >> 16) & 0xFF),
        (uint8_t)((s_cfg.password >> 8) & 0xFF),
        (uint8_t)(s_cfg.password & 0xFF),
    };
    return fp_transact(cmd, sizeof(cmd), NULL, 0, NULL);
}

fp_status_t fp_read_sys_params(fp_sys_params_t *out_params)
{
    if (out_params == NULL) {
        return FP_COMM_ERR;
    }
    uint8_t cmd[1] = { FP_CMD_READ_SYSP };
    uint8_t resp[16] = {0};
    uint16_t resp_len = 0;

    fp_status_t st = fp_transact(cmd, sizeof(cmd), resp, sizeof(resp), &resp_len);
    if (st != FP_OK || resp_len < 16) {
        return (st == FP_OK) ? FP_COMM_ERR : st;
    }

    out_params->status_reg      = (uint16_t)(((uint16_t)resp[0] << 8) | resp[1]);
    out_params->system_id       = (uint16_t)(((uint16_t)resp[2] << 8) | resp[3]);
    out_params->capacity        = (uint16_t)(((uint16_t)resp[4] << 8) | resp[5]);
    out_params->security_level  = (uint16_t)(((uint16_t)resp[6] << 8) | resp[7]);
    out_params->device_addr     = ((uint32_t)resp[8] << 24) | ((uint32_t)resp[9] << 16) |
                                  ((uint32_t)resp[10] << 8) | resp[11];
    out_params->packet_len_code = (uint16_t)(((uint16_t)resp[12] << 8) | resp[13]);
    out_params->baud_multiplier = (uint16_t)(((uint16_t)resp[14] << 8) | resp[15]);
    return FP_OK;
}

fp_status_t fp_get_image(void)
{
    uint8_t cmd[1] = { FP_CMD_GEN_IMG };
    return fp_transact(cmd, sizeof(cmd), NULL, 0, NULL);
}

fp_status_t fp_image_to_tz(uint8_t buffer_id)
{
    uint8_t cmd[2] = { FP_CMD_IMG_2_TZ, buffer_id };
    return fp_transact(cmd, sizeof(cmd), NULL, 0, NULL);
}

fp_status_t fp_create_model(void)
{
    uint8_t cmd[1] = { FP_CMD_REG_MODEL };
    return fp_transact(cmd, sizeof(cmd), NULL, 0, NULL);
}

fp_status_t fp_store_model(uint8_t buffer_id, uint16_t page_id)
{
    uint8_t cmd[4] = {
        FP_CMD_STORE,
        buffer_id,
        (uint8_t)((page_id >> 8) & 0xFF),
        (uint8_t)(page_id & 0xFF),
    };
    return fp_transact(cmd, sizeof(cmd), NULL, 0, NULL);
}

fp_status_t fp_search(uint8_t buffer_id, uint16_t start_page, uint16_t page_count,
                      uint16_t *out_page_id, uint16_t *out_confidence)
{
    uint8_t cmd[6] = {
        FP_CMD_SEARCH,
        buffer_id,
        (uint8_t)((start_page >> 8) & 0xFF),
        (uint8_t)(start_page & 0xFF),
        (uint8_t)((page_count >> 8) & 0xFF),
        (uint8_t)(page_count & 0xFF),
    };
    uint8_t resp[4] = {0};
    uint16_t resp_len = 0;

    fp_status_t st = fp_transact(cmd, sizeof(cmd), resp, sizeof(resp), &resp_len);
    if (st == FP_OK && resp_len >= 4) {
        if (out_page_id != NULL) {
            *out_page_id = (uint16_t)(((uint16_t)resp[0] << 8) | resp[1]);
        }
        if (out_confidence != NULL) {
            *out_confidence = (uint16_t)(((uint16_t)resp[2] << 8) | resp[3]);
        }
    }
    return st;
}

fp_status_t fp_delete_model(uint16_t page_id, uint16_t count)
{
    uint8_t cmd[5] = {
        FP_CMD_DELETE_CHAR,
        (uint8_t)((page_id >> 8) & 0xFF),
        (uint8_t)(page_id & 0xFF),
        (uint8_t)((count >> 8) & 0xFF),
        (uint8_t)(count & 0xFF),
    };
    return fp_transact(cmd, sizeof(cmd), NULL, 0, NULL);
}

const char *fp_status_to_str(fp_status_t status)
{
    switch (status) {
        case FP_OK:                 return "OK";
        case FP_PACKET_RECEIVE_ERR: return "Packet receive error";
        case FP_NO_FINGER:          return "No finger detected";
        case FP_IMAGE_FAIL:         return "Failed to capture image";
        case FP_IMAGE_MESSY:        return "Image too messy";
        case FP_FEATURE_FAIL:       return "Feature extraction failed";
        case FP_NO_MATCH:           return "No match";
        case FP_NOT_FOUND:          return "Not found in database";
        case FP_ENROLL_MISMATCH:    return "Enrollment scans did not match";
        case FP_BAD_LOCATION:       return "Invalid slot ID";
        case FP_DB_RANGE_FAIL:      return "Database range error";
        case FP_DELETE_FAIL:        return "Failed to delete slot";
        case FP_PASS_FAIL:          return "Wrong sensor password";
        case FP_INVALID_IMAGE:      return "Invalid image buffer";
        case FP_FLASH_ERR:          return "Sensor flash write error";
        case FP_TIMEOUT:            return "UART timeout (check wiring/power)";
        case FP_COMM_ERR:           return "UART communication/checksum error";
        default:                    return "Unknown error";
    }
}
