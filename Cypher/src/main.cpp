#include <cstdint>
#include <cstdio>

#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "driver/uart.h"
#include "esp_err.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"

#include "button.h"
#include "endstop.h"
#include "fingerprint.h"
#include "imu.h"
#include "oled.h"
#include "servo.h"

static const char *TAG = "CYPHER";

// ---------------------------- Hardware pinout ------------------------------
// R307 fingerprint sensor on UART2 (5V from VIN)
constexpr FpConfig FINGERPRINT{
    UART_NUM_2,
    GPIO_NUM_17, // ESP32 TX -> R307 pin 4 (RXD, white)
    GPIO_NUM_16, // ESP32 RX <- R307 pin 3 (TXD, yellow)
    57600,       // Baud rate
    0xFFFFFFFF,  // Default address
    0x00000000}; // Default password

// 0.96" SSD1306 OLED and GY-521 (MPU6050) share I2C0 (3.3V)
constexpr uint32_t I2C_CLOCK_HZ = 400000;
constexpr OledConfig OLED{
    I2C_NUM_0,
    GPIO_NUM_21, // SDA
    GPIO_NUM_22, // SCL
    0x3C,
    I2C_CLOCK_HZ};
constexpr ImuConfig IMU{
    0x68, // AD0 = GND/floating
    I2C_CLOCK_HZ,
    0.15f, // Dead zone: +/-0.15 g
    15.0f, // Dead zone: +/-15 deg/s
    0.35f, // Tamper: 0.35 g (moving/tilting)
    45.0f, // Tamper: 45 deg/s (rotating/lifting)
    3,     // Consecutive frames over the limit (60 ms)
    4000}; // Alert hold time in ms

// MakerBot Mechanical Endstop v1.2 (3.3V) and the onboard LED
constexpr EndstopConfig ENDSTOP{
    GPIO_NUM_33, // Endstop SIG
    GPIO_NUM_2,  // Onboard blue LED
    30,          // Debounce time in ms
    true};       // Active-LOW

// Push button with pull-up resistor (active-LOW when pressed)
constexpr ButtonConfig BUTTON{
    GPIO_NUM_32, // Button pin (wired to GND when pressed)
    30,          // Debounce time in ms
    true};       // Active-LOW (pull-up)

// Servo motor (LEDC 50 Hz PWM; power VCC from 5V rail, not 3.3V)
constexpr float SERVO_ACTIVE_DEG = 35.0f; // Endstop triggered AND button pressed
constexpr float SERVO_IDLE_DEG = -35.0f;  // Default / idle position
constexpr ServoConfig SERVO{
    GPIO_NUM_18,    // PWM signal pin
    LEDC_TIMER_0,   // LEDC timer
    LEDC_CHANNEL_0, // LEDC channel
    500,            // -90 deg pulse width (us)
    2500,           // +90 deg pulse width (us)
    SERVO_IDLE_DEG};

// --------------------------------- Timing ----------------------------------
constexpr int ENDSTOP_POLL_MS = 20;
constexpr int IMU_POLL_MS = 20; // 50 Hz
constexpr int ALERT_REFRESH_MS = 250;
constexpr int FP_POLL_MS = 100;
constexpr int FP_RELEASE_MS = 300;
constexpr int FP_RETRY_MS = 500;
constexpr int FP_RECONNECT_MS = 2000;

constexpr uint16_t ENROLL_SLOT = 1;

enum class FpState : uint8_t
{
    INIT,
    ENROLL_SCAN_1,
    ENROLL_WAIT_RELEASE_1,
    ENROLL_SCAN_2,
    ENROLL_WAIT_RELEASE_FINAL,
    VERIFY_WAIT_FINGER,
    VERIFY_WAIT_RELEASE
};

// Used only by app_main.
static FpState currentState = FpState::INIT;
static bool promptShown = false;

// Last fingerprint text, needed to restore the screen after a tamper alert.
// Protected by uiMutex.
struct FpScreen
{
    FpState state = FpState::INIT;
    char line1[32] = "";
    char line2[32] = "";
};
static SemaphoreHandle_t uiMutex = nullptr;
static FpScreen fpScreen;
static bool tamperScreenActive = false;

void pauseMs(int ms)
{
    vTaskDelay(pdMS_TO_TICKS(ms));
}

const char *stateName(FpState state)
{
    switch (state)
    {
    case FpState::INIT: return "INIT";
    case FpState::ENROLL_SCAN_1: return "ENROLL_SCAN_1";
    case FpState::ENROLL_WAIT_RELEASE_1: return "ENROLL_WAIT_RELEASE_1";
    case FpState::ENROLL_SCAN_2: return "ENROLL_SCAN_2";
    case FpState::ENROLL_WAIT_RELEASE_FINAL: return "ENROLL_WAIT_RELEASE_FINAL";
    case FpState::VERIFY_WAIT_FINGER: return "VERIFY_WAIT_FINGER";
    case FpState::VERIFY_WAIT_RELEASE: return "VERIFY_WAIT_RELEASE";
    default: return "UNKNOWN";
    }
}

const char *stateLabel(FpState state)
{
    switch (state)
    {
    case FpState::INIT: return "INIT";
    case FpState::ENROLL_SCAN_1: return "ENROLL 1/2";
    case FpState::ENROLL_WAIT_RELEASE_1: return "ENROLL WAIT";
    case FpState::ENROLL_SCAN_2: return "ENROLL 2/2";
    case FpState::ENROLL_WAIT_RELEASE_FINAL: return "ENROLL DONE";
    case FpState::VERIFY_WAIT_FINGER: return "VERIFY";
    case FpState::VERIFY_WAIT_RELEASE: return "VERIFY WAIT";
    default: return "UNKNOWN";
    }
}

// ------------------------------- OLED screens ------------------------------
// The draw functions must be called with uiMutex taken.
void drawEndstop(const EndstopStatus &endstop)
{
    const ButtonStatus button = getButtonStatus();
    char line[32];
    oledClearLine(6);
    std::snprintf(line, sizeof(line), "ES:%s BTN:%s",
                  endstop.triggered ? "TRIG" : "IDLE",
                  button.pressed ? "ON" : "OFF");
    oledPrint(0, 6, line);

    oledClearLine(7);
    std::snprintf(line, sizeof(line), "SRV:%+3.0fd IMU:%s",
                  getServoAngle(),
                  imuIsReady() ? "OK" : "ERR");
    oledPrint(0, 7, line);
}

void drawNormalScreen()
{
    char line[32];
    std::snprintf(line, sizeof(line), "FP: %s", stateLabel(fpScreen.state));

    oledClear();
    oledPrint(0, 0, "CYPHER  FP+ES+IMU");
    oledDrawDivider(1);
    oledPrint(0, 2, line);
    oledPrint(0, 3, fpScreen.line1);
    oledPrint(0, 4, fpScreen.line2);
    oledDrawDivider(5);
    drawEndstop(getEndstopStatus());
}

void drawTamperScreen(const ImuStatus &imu)
{
    char line[32];
    oledClear();
    oledPrint(0, 0, "!! TAMPER ALERT !!");
    oledDrawDivider(1);
    oledPrint(0, 2, "SOMEBODY IS TRYING");
    oledPrint(0, 3, "TO MOVE THE SAFE!");
    oledPrint(0, 4, "Hands off!");
    oledDrawDivider(5);
    std::snprintf(line, sizeof(line), "dA:%.2fg dG:%.0fd/s",
                  imu.maxAccelDeltaG, imu.maxGyroDeltaDps);
    oledPrint(0, 6, line);
    std::snprintf(line, sizeof(line), "Alerts:%lu (Buzzer)",
                  static_cast<unsigned long>(imu.tamperCount));
    oledPrint(0, 7, line);
}

void showFingerprint(const char *line1, const char *line2 = "")
{
    if (!oledIsReady())
        return;
    xSemaphoreTake(uiMutex, portMAX_DELAY);
    fpScreen.state = currentState;
    std::snprintf(fpScreen.line1, sizeof(fpScreen.line1), "%s", line1);
    std::snprintf(fpScreen.line2, sizeof(fpScreen.line2), "%s", line2);
    if (!tamperScreenActive)
    {
        drawNormalScreen();
        oledFlush();
    }
    xSemaphoreGive(uiMutex);
}

void showEndstop(const EndstopStatus &endstop)
{
    if (!oledIsReady())
        return;
    xSemaphoreTake(uiMutex, portMAX_DELAY);
    if (!tamperScreenActive)
    {
        drawEndstop(endstop);
        oledFlush();
    }
    xSemaphoreGive(uiMutex);
}

void showTamper(const ImuStatus &imu)
{
    if (!oledIsReady())
        return;
    xSemaphoreTake(uiMutex, portMAX_DELAY);
    tamperScreenActive = imu.tamperActive;
    if (tamperScreenActive)
        drawTamperScreen(imu);
    else
        drawNormalScreen();
    oledFlush();
    xSemaphoreGive(uiMutex);
}

// ----------------------------------- Tasks ---------------------------------
// Polls the endstop and push button every 20 ms (independent of UART2 blocking)
// and drives the servo: +35 deg when endstop is triggered AND button is pressed,
// otherwise -35 deg.
void endstopTask(void *)
{
    while (true)
    {
        const EndstopStatus endstop = pollEndstop();
        const ButtonStatus button = pollButton();
        bool uiDirty = false;

        if (endstop.justTriggered)
        {
            ESP_LOGI(TAG, "[ENDSTOP] Triggered (total: %lu), LED ON",
                     static_cast<unsigned long>(endstop.triggerCount));
            uiDirty = true;
        }
        else if (endstop.justReleased)
        {
            ESP_LOGI(TAG, "[ENDSTOP] Released, LED OFF");
            uiDirty = true;
        }

        if (button.justPressed)
        {
            ESP_LOGI(TAG, "[BUTTON] Pressed (total: %lu)",
                     static_cast<unsigned long>(button.pressCount));
            uiDirty = true;
        }
        else if (button.justReleased)
        {
            ESP_LOGI(TAG, "[BUTTON] Released");
            uiDirty = true;
        }

        const float targetDeg = (endstop.triggered && button.pressed)
                                    ? SERVO_ACTIVE_DEG
                                    : SERVO_IDLE_DEG;
        if (targetDeg != getServoAngle())
        {
            setServoAngle(targetDeg);
            ESP_LOGI(TAG, "[SERVO] Moved to %+.0f deg (endstop=%s, button=%s)",
                     targetDeg,
                     endstop.triggered ? "TRIGGERED" : "IDLE",
                     button.pressed ? "PRESSED" : "RELEASED");
            uiDirty = true;
        }

        if (uiDirty)
        {
            showEndstop(endstop);
        }
        pauseMs(ENDSTOP_POLL_MS);
    }
}

void imuTask(void *)
{
    TickType_t lastRefresh = 0;
    while (true)
    {
        const ImuStatus imu = pollImu();
        const TickType_t now = xTaskGetTickCount();
        if (imu.justTriggered)
        {
            ESP_LOGW(TAG, "[IMU] TAMPER ALERT #%lu! Somebody is trying to move the safe! "
                          "(dA=%.2f g, dG=%.1f deg/s)",
                     static_cast<unsigned long>(imu.tamperCount),
                     imu.maxAccelDeltaG, imu.maxGyroDeltaDps);
            // TODO: turn the piezo buzzer ON here.
            showTamper(imu);
            lastRefresh = now;
        }
        else if (imu.justCleared)
        {
            ESP_LOGI(TAG, "[IMU] Movement stopped, tamper alert cleared");
            // TODO: turn the piezo buzzer OFF here.
            showTamper(imu);
        }
        else if (imu.tamperActive &&
                 now - lastRefresh >= pdMS_TO_TICKS(ALERT_REFRESH_MS))
        {
            // Refresh the live values during the alert.
            showTamper(imu);
            lastRefresh = now;
        }
        pauseMs(IMU_POLL_MS);
    }
}

// ------------------------- Fingerprint state machine -----------------------
void setState(FpState next)
{
    ESP_LOGI(TAG, "State: %s -> %s", stateName(currentState), stateName(next));
    currentState = next;
    promptShown = false;
}

// Show the instructions once per state.
void showPrompt(const char *message, const char *line1, const char *line2)
{
    if (promptShown)
        return;
    ESP_LOGI(TAG, "%s", message);
    showFingerprint(line1, line2);
    promptShown = true;
}

void waitRelease(FpState next)
{
    if (fpGetImage() == FpStatus::NO_FINGER)
    {
        pauseMs(FP_RELEASE_MS);
        setState(next);
    }
    else
    {
        pauseMs(FP_POLL_MS);
    }
}

void connectSensor()
{
    ESP_LOGI(TAG, "Connecting to fingerprint sensor...");
    showFingerprint("Connecting R307...");

    FpStatus status = fpVerifyPassword();
    if (status != FpStatus::OK)
    {
        ESP_LOGE(TAG, "Sensor handshake failed: %s (0x%02X). "
                      "Check VCC, GND and TX/RX. Retrying in 2 s.",
                 fpStatusToStr(status), static_cast<unsigned>(status));
        showFingerprint("Handshake FAILED", "Check TX/RX & 5V");
        pauseMs(FP_RECONNECT_MS);
        return;
    }

    FpSysParams params{};
    if (fpReadSysParams(params) == FpStatus::OK)
    {
        ESP_LOGI(TAG, "Sensor ready: capacity=%u security=%u baud=%u",
                 params.capacity, params.securityLevel,
                 static_cast<unsigned>(params.baudMultiplier * 9600));
        char line[32];
        std::snprintf(line, sizeof(line), "Slots:%u Sec:%u",
                      params.capacity, params.securityLevel);
        showFingerprint("R307 Ready!", line);
    }
    else
    {
        ESP_LOGI(TAG, "Sensor ready");
        showFingerprint("R307 Ready!");
    }

    // Clear the slot on boot, so every run starts with a new enrollment.
    status = fpDeleteModel(ENROLL_SLOT, 1);
    if (status == FpStatus::OK)
    {
        ESP_LOGI(TAG, "Cleared slot #%u", ENROLL_SLOT);
    }
    else
    {
        ESP_LOGW(TAG, "Could not clear slot #%u (%s), continuing",
                 ENROLL_SLOT, fpStatusToStr(status));
    }

    setState(FpState::ENROLL_SCAN_1);
}

// Capture one enrollment scan into buffer 1 or 2.
// Returns false if there is no usable scan yet.
bool captureEnrollScan(uint8_t scan)
{
    FpStatus status = fpGetImage();
    if (status == FpStatus::NO_FINGER)
    {
        pauseMs(FP_POLL_MS);
        return false;
    }
    if (status != FpStatus::OK)
    {
        ESP_LOGW(TAG, "[ENROLL %u/2] Image capture failed (%s). Try again.",
                 scan, fpStatusToStr(status));
        showFingerprint("Capture failed", "Try again...");
        pauseMs(FP_RETRY_MS);
        return false;
    }

    status = fpImageToTemplate(scan);
    if (status != FpStatus::OK)
    {
        ESP_LOGW(TAG, "[ENROLL %u/2] Feature extraction failed (%s). Lift and try again.",
                 scan, fpStatusToStr(status));
        showFingerprint("Feature err", "Lift & try again");
        pauseMs(FP_RETRY_MS);
        return false;
    }
    return true;
}

void enrollFirstScan()
{
    showPrompt("[ENROLL 1/2] Place your finger on the sensor...",
               "Place finger on", "sensor (scan 1/2)");
    if (!captureEnrollScan(1))
        return;

    ESP_LOGI(TAG, "[ENROLL 1/2] First scan captured");
    showFingerprint("Scan 1/2 OK!", "Lift your finger");
    setState(FpState::ENROLL_WAIT_RELEASE_1);
}

void enrollSecondScan()
{
    showPrompt("[ENROLL 2/2] Place the SAME finger on the sensor again...",
               "Place SAME finger", "again (scan 2/2)");
    if (!captureEnrollScan(2))
        return;

    FpStatus status = fpCreateModel();
    if (status == FpStatus::ENROLL_MISMATCH)
    {
        ESP_LOGW(TAG, "[ENROLL] The two scans did not match. Restarting.");
        showFingerprint("Scans MISMATCH!", "Lift to restart");
        while (fpGetImage() != FpStatus::NO_FINGER)
        {
            pauseMs(FP_POLL_MS);
        }
        pauseMs(FP_RELEASE_MS);
        setState(FpState::ENROLL_SCAN_1);
        return;
    }
    if (status != FpStatus::OK)
    {
        ESP_LOGE(TAG, "[ENROLL] Failed to create model (%s). Restarting.",
                 fpStatusToStr(status));
        showFingerprint("Model err!", "Restarting...");
        setState(FpState::ENROLL_SCAN_1);
        return;
    }

    status = fpStoreModel(1, ENROLL_SLOT);
    if (status != FpStatus::OK)
    {
        ESP_LOGE(TAG, "[ENROLL] Failed to store model in slot #%u (%s). Restarting.",
                 ENROLL_SLOT, fpStatusToStr(status));
        showFingerprint("Flash store err!", "Restarting...");
        setState(FpState::ENROLL_SCAN_1);
        return;
    }

    ESP_LOGI(TAG, "[ENROLL] Fingerprint stored in slot #%u", ENROLL_SLOT);
    showFingerprint("Enrolled slot #1!", "Lift finger...");
    setState(FpState::ENROLL_WAIT_RELEASE_FINAL);
}

void verifyFinger()
{
    showPrompt("[VERIFY] Place any finger on the sensor (reset to enroll again)...",
               "Place any finger", "to verify...");

    FpStatus status = fpGetImage();
    if (status == FpStatus::NO_FINGER)
    {
        pauseMs(FP_POLL_MS);
        return;
    }
    if (status != FpStatus::OK)
    {
        ESP_LOGW(TAG, "[VERIFY] Image capture failed (%s)", fpStatusToStr(status));
        showFingerprint("Capture failed", "Lift finger...");
        setState(FpState::VERIFY_WAIT_RELEASE);
        return;
    }

    status = fpImageToTemplate(1);
    if (status != FpStatus::OK)
    {
        ESP_LOGW(TAG, "[VERIFY] Feature extraction failed (%s)", fpStatusToStr(status));
        showFingerprint("Feature err", "Lift finger...");
        setState(FpState::VERIFY_WAIT_RELEASE);
        return;
    }

    uint16_t matchedId = 0;
    uint16_t confidence = 0;
    status = fpSearch(1, ENROLL_SLOT, 1, matchedId, confidence);
    if (status == FpStatus::OK)
    {
        ESP_LOGI(TAG, "[VERIFY] MATCH: slot #%u (confidence: %u)", matchedId, confidence);
        char line[32];
        std::snprintf(line, sizeof(line), "Slot #%u Conf:%u", matchedId, confidence);
        showFingerprint(">>> MATCH! <<<", line);
    }
    else if (status == FpStatus::NOT_FOUND || status == FpStatus::NO_MATCH)
    {
        ESP_LOGW(TAG, "[VERIFY] NO MATCH with slot #%u", ENROLL_SLOT);
        showFingerprint(">>> NO MATCH! <<<", "Access denied");
    }
    else
    {
        ESP_LOGE(TAG, "[VERIFY] Search error: %s (0x%02X)",
                 fpStatusToStr(status), static_cast<unsigned>(status));
        showFingerprint("Search error", "Lift finger...");
    }
    setState(FpState::VERIFY_WAIT_RELEASE);
}

void updateFingerprint()
{
    switch (currentState)
    {
    case FpState::INIT:
        connectSensor();
        break;
    case FpState::ENROLL_SCAN_1:
        enrollFirstScan();
        break;
    case FpState::ENROLL_WAIT_RELEASE_1:
        showPrompt("[ENROLL] Lift your finger off the sensor...",
                   "Lift finger off", "sensor...");
        waitRelease(FpState::ENROLL_SCAN_2);
        break;
    case FpState::ENROLL_SCAN_2:
        enrollSecondScan();
        break;
    case FpState::ENROLL_WAIT_RELEASE_FINAL:
        showPrompt("[ENROLL] Lift your finger to enter VERIFY mode...",
                   "Enrolled slot #1!", "Lift to verify...");
        waitRelease(FpState::VERIFY_WAIT_FINGER);
        break;
    case FpState::VERIFY_WAIT_FINGER:
        verifyFinger();
        break;
    case FpState::VERIFY_WAIT_RELEASE:
        // No prompt here: the verify result stays on the display.
        waitRelease(FpState::VERIFY_WAIT_FINGER);
        break;
    }
}

extern "C" void app_main(void)
{
    ESP_LOGI(TAG, "Cypher: R307 + OLED + Endstop + Button + Servo + GY-521");
    ESP_LOGI(TAG, "UART2: RX=GPIO%d TX=GPIO%d @ %d baud",
             FINGERPRINT.rxPin, FINGERPRINT.txPin, FINGERPRINT.baudRate);
    ESP_LOGI(TAG, "I2C0: SDA=GPIO%d SCL=GPIO%d (OLED=0x%02X, IMU=0x%02X)",
             OLED.sdaPin, OLED.sclPin, OLED.address, IMU.address);
    ESP_LOGI(TAG, "IO: Endstop=GPIO%d Button=GPIO%d Servo=GPIO%d",
             ENDSTOP.signalPin, BUTTON.pin, SERVO.signalPin);

    uiMutex = xSemaphoreCreateMutex();
    ESP_ERROR_CHECK(uiMutex != nullptr ? ESP_OK : ESP_ERR_NO_MEM);

    // 1. Endstop, push button, and servo
    initEndstop(ENDSTOP);
    initButton(BUTTON);
    initServo(SERVO);

    // 2. OLED (also creates the shared I2C bus)
    // The OLED and the IMU are optional: a missing module is only logged.
    initOled(OLED);

    // 3. IMU on the same I2C bus
    initImu(oledGetBus(), IMU);

    // 4. Background tasks
    xTaskCreate(endstopTask, "endstop_task", 3072, nullptr, 5, nullptr);
    if (imuIsReady())
    {
        xTaskCreate(imuTask, "imu_task", 4096, nullptr, 5, nullptr);
    }

    // 5. Fingerprint sensor
    initFingerprint(FINGERPRINT);
    while (true)
    {
        updateFingerprint();
    }
}
