# Cyper — Implementation Plan (Biometric Smart Desk Vault)

**Project name:** **Cyper**  
**Deadline:** January 12, 2027  
**Budget:** **0 RON** (100% covered by your Home Kit + owned OLED + FMI Lab 414 inventory & 3D printers)  
**Schedule:** Home **Dec 22–23**, Away **Dec 24–28**, Home **Dec 29–30**, Away **Dec 31–Jan 2**, Exam Prep **Jan 3–11** (Exams: Jan 12 & Jan 14)

---

## 1. Course 10 Project Pitch (Send to TA / Prof to Lock In Grading)

1. **Q1 — System Boundary:** A single, self-contained 3D-printed biometric desk vault (**Cyper**). Inside: ESP32 Dev Module on a soldered perfboard, flush 0.96" I2C OLED, recessed UART fingerprint sensor (or RFID fallback), MPU6050 IMU tamper detector, mechanical lid-closed endstop, internal servo deadbolt, RGB status indicator, and piezo buzzer. Outside: zero cloud, zero Wi-Fi, zero external app dependencies.
2. **Q2 — Where Does Intelligence Live?** 100% on the **ESP32** using native **ESP-IDF + dual-core FreeRTOS** (Core 0 for sensing/I/O, Core 1 for the vault security state machine and NVS flash logging).
3. **Q3 — One Hard Technical Problem:** Designing a **deterministic, fail-safe security state machine** that fuses three asynchronous inputs — UART biometric authentication, continuous 50 Hz IMU tamper/tilt variance detection, and mechanical lid-position interlock — with persistent **ESP32 NVS Flash** audit logging and jam-free servo deadbolt actuation.
4. **Q4 — Minimum Testable Demo:** Close the lid → Cyper detects lid closure and engages the deadbolt automatically; shake or pick up the locked vault → IMU tamper alarm triggers immediately and logs the event to NVS; scan an unregistered finger → denied + lockout counter increments; scan an enrolled finger → deadbolt retracts cleanly and OLED displays the last tamper audit log.
5. **Q5 — Why Not a Tutorial?** Combines custom dual-core FreeRTOS architecture, shared I2C bus arbitration (OLED + MPU6050), real-time IMU variance filtering with hysteresis, persistent NVS security audit logs, mechanical lid-interlock safety, and a finished 3D-printed product enclosure with zero exposed breadboards.

---

## 2. Bill of Materials (0 RON — Home Kit + Lab 414)

| Component | Qty | Source / Lab 414 Bin | Purpose & Verification Note |
|---|:---:|---|---|
| **ESP32 Dev Module** | 1 | Home Kit | Main brain (native ESP-IDF + FreeRTOS) |
| **0.96" I2C OLED Display** | 1 | **Already Owned** | Flush-mounted front status, menu & audit-log UI (`0x3C`) |
| **Fingerprint Sensor** | 1 | Lab 414 (`G10`) | Biometric unlock over UART2 *(verify exact model in Lab — usually AS608/R307; check if 3.3V or 5V!)* |
| **MPU6050 IMU** | 1 | Home Kit / Lab 414 (`E10`) | Continuous tamper, shake & tilt detection (`0x68`, shared I2C) |
| **Servomotor (SG90 / MG995)** | 1 | Lab 414 (`D14` + `D15`) | Internal linear/rotary deadbolt actuator |
| **Mechanical Endstop** | 1 | Lab 414 (`C6`) | Lid-closed interlock (prevents deadbolt from firing while lid is open!) |
| **RGB LED + Passive Buzzer** | 1 ea | Home Kit / Lab 414 (`D4`, `B19`) | Tactile audio feedback & status halo |
| **Push Button + On/Off Switch** | 1 ea | Home Kit / Lab 414 (`D5/D6`, `C5`) | Internal Admin/Enroll button (only accessible when unlocked!) + power switch |
| **Buck Converter (5V)** | 1 | Lab 414 (`F13` / `G13`) | Clean 5V rail for servo + ESP32 `VIN` (prevents servo brownouts!) |
| **7.4V 2S LiPo Battery** *(or USB-C 5V)* | 1 | Lab 414 (`Batteries`) | Optional cordless operation (or plug-in 5V/2A USB-C power) |
| **Perfboard + Female Pin Headers** | 1 set | Lab 414 | Clean permanent wiring; ESP32 plugs into female headers so it's removable! |
| **Logic Level Converter** *(if needed)* | 1 | Lab 414 (`F12`) | Only needed if `G10` fingerprint TX outputs 5V logic |
| *(Backup Auth)* **RFID Reader/Writer** | 1 | Lab 414 (`F3`) | Instant drop-in backup if `G10` fingerprint sensor is missing/damaged |

> **Lab 414 Checklist (Today, Dec 22):**
> 1. Inspect `G10` Fingerprint Sensor (check label/pinout: `VCC`, `GND`, `TX`, `RX` — AS608 runs cleanly on 3.3V; R307 needs 5V `VCC` + `F12` level shifter on `TX`).
> 2. Borrow `D14` Servo + `D15` horn, `C6` Mechanical Endstop, `F13` Buck Converter, `C5` Switch, and a Perfboard + female headers. Log borrowed extras in the `Borrowed Electronics` tab!

---

## 3. Exact ESP32 GPIO Pinout & Power Architecture

| Subsystem | Signal | ESP32 GPIO | Peripheral / Notes |
|---|---|---:|---|
| **Shared I2C Bus** | `SDA` | `GPIO 21` | `I2C_NUM_0` (400 kHz, internal pull-ups) |
| *(OLED `0x3C` + MPU6050 `0x68`)* | `SCL` | `GPIO 22` | Both devices share 2 pins cleanly! |
| **Fingerprint Sensor (`G10`)** | `RX` (ESP32) ← `TX` (Sensor) | `GPIO 16` | `UART_NUM_2` (`57600 baud`, 8N1) |
| | `TX` (ESP32) → `RX` (Sensor) | `GPIO 17` | `UART_NUM_2` |
| **Servo Deadbolt (`D14`)** | `PWM Signal` | `GPIO 18` | `LEDC` 50 Hz (1.0–2.0 ms pulse); **power servo from 5V Buck, NOT 3.3V!** |
| **Lid-Closed Endstop (`C6`)** | `SW_LID` | `GPIO 33` | `GPIO_PULLUP_ENABLE` (`LOW` = lid physically closed) |
| **Admin / Enroll Button (`D5`)** | `SW_ADMIN` | `GPIO 32` | `GPIO_PULLUP_ENABLE`, mounted **inside** the vault! |
| **RGB Status LED (`D4`)** | `R / G / B` | `GPIO 25 / 26 / 27` | 220 Ω current-limiting resistors |
| **Passive Buzzer (`B19`)** | `BUZZ` | `GPIO 4` | `LEDC` PWM + 220 Ω series resistor |

### Power Stability Rule (Prevents Random Reboots)
- Power the **Servo `VCC`** from the **5V rail** (Lab `F13` Buck Converter or 5V/2A USB supply), **never** from the ESP32 `3.3V` pin.
- Put a **100 µF–470 µF electrolytic capacitor** across the servo `5V` and `GND` pins (absorbs stall current spikes when the deadbolt moves).
- Tie all `GND` rails together cleanly on the perfboard.

---

## 4. Dual-Core FreeRTOS Software Architecture

Reuses the proven dual-core static-queue design from your HW6 & HW7!

```mermaid
flowchart LR
    subgraph Core0["Core 0 (PRO_CPU — Hardware I/O & Sensors)"]
        IMU["imu_tamper_task (50 Hz)\nMPU6050 accel variance + tilt"]
        BIO["auth_task (100 ms)\nUART2 Fingerprint (AS608/R307)\n+ Lid Endstop + Admin Btn"]
        UI["ui_output_task (30 ms)\nOLED SSD1306 + RGB + Buzzer"]
    end

    subgraph Core1["Core 1 (APP_CPU — Security Core)"]
        FSM["vault_fsm_task (20 ms)\nState Machine + Servo Deadbolt\n+ NVS Flash Audit Log"]
    end

    IMU -- "g_event_queue" --> FSM
    BIO -- "g_event_queue" --> FSM
    FSM -- "g_ui_mailbox (xQueueOverwrite)" --> UI
    FSM -- "g_sound_queue" --> UI
```

### Vault Security State Machine

```mermaid
stateDiagram-v2
    [*] --> BOOT_SELF_TEST : Power On (Check OLED, IMU, Bio, NVS)
    BOOT_SELF_TEST --> LOCKED : Lid Closed
    BOOT_SELF_TEST --> OPEN : Lid Open

    LOCKED --> TAMPER_ALARM : IMU Shake/Tilt > Threshold
    TAMPER_ALARM --> LOCKED : Authorized Finger OR 15s Timeout (Logged to NVS)

    LOCKED --> LOCKOUT_COOLDOWN : 3 Consecutive Bad Scans (30s Cooldown)
    LOCKOUT_COOLDOWN --> LOCKED : Cooldown Elapsed

    LOCKED --> UNLOCKING : Valid Fingerprint Match
    UNLOCKING --> OPEN : Retract Deadbolt + Show Audit Summary

    OPEN --> ADMIN_ENROLL : Press Internal Admin Button
    ADMIN_ENROLL --> OPEN : Finger Enrolled / Cancelled

    OPEN --> AUTO_LOCK_WAIT : Lid Closed (Endstop == LOW)
    AUTO_LOCK_WAIT --> LOCKED : Stable 1.5s → Engage Deadbolt + Capture IMU Baseline
```

### Sensor-to-ESP32 Decision Workflow (Mock FSM)

> [!NOTE]
> The state machine below is a **mock/placeholder** showing how sensor data flows into the ESP32 and drives decisions; exact states and transitions will be finalized once all peripherals are integrated.

```mermaid
flowchart TD
    FP["R307 Fingerprint Sensor\n(Captures & searches internal flash)"]
    UART["ESP32 Core 0: auth_task\n(Polls UART2 @ 57600 baud)"]
    Q["g_event_queue\n(EVT_FINGER_OK / EVT_FINGER_FAIL / EVT_TAMPER)"]
    FSM["ESP32 Core 1: Mock FSM\nEvaluates (current_state, event)"]
    ACT_OK["Decision: GRANT ACCESS\nRetract servo, reset fail count,\nGreen LED + OLED Welcome"]
    ACT_DENY["Decision: DENY ACCESS\nIncrement fail count, Red LED + Beep\n(Lockout if fails >= 3)"]
    ACT_ALARM["Decision: TAMPER ALARM\nTrigger buzzer + Log to NVS Flash"]

    FP -- "UART2 ACK: Match(ID, score) or No Match" --> UART
    UART -- "Enqueues typed event" --> Q
    Q --> FSM
    FSM -- "LOCKED + EVT_FINGER_OK" --> ACT_OK
    FSM -- "LOCKED + EVT_FINGER_FAIL" --> ACT_DENY
    FSM -- "LOCKED + EVT_TAMPER" --> ACT_ALARM
```

#### Mock Decision Table

| Current State (Mock) | Sensor Event | ESP32 Decision / Action | Next State |
|---|---|---|---|
| `LOCKED` | `EVT_FINGER_OK` *(Match + confidence OK)* | Retract servo deadbolt, reset `failed_attempts`, green LED, show audit summary | `OPEN` |
| `LOCKED` | `EVT_FINGER_FAIL` *(No match, fails < 3)* | Increment `failed_attempts`, red LED flash, short error beep | `LOCKED` |
| `LOCKED` | `EVT_FINGER_FAIL` *(3rd consecutive fail)* | Start 30 s cooldown timer, log failed attempts to NVS | `LOCKOUT` |
| `LOCKED` | `EVT_TAMPER` *(MPU6050 shake/tilt)* | Sound piezo alarm, red strobe, increment `tamper_count` in NVS | `ALARM` |
| `ALARM` | `EVT_FINGER_OK` *(or 15 s timeout)* | Silence alarm, re-arm vault | `LOCKED` |
| `OPEN` | `EVT_LID_CLOSED` *(Endstop LOW for 1.5 s)* | Engage servo deadbolt, capture resting IMU gravity baseline | `LOCKED` |

### Key Technical Details (Course 10 Grade-Boosters)
1. **Tamper Detection Algorithm (Zero False Positives):**
   - When entering `LOCKED`, sample MPU6050 for 250 ms to record resting gravity vector `(gx0, gy0, gz0)`.
   - Every 20 ms (`50 Hz`), compute:
     - **Tilt deviation:** `delta_g = |ax - gx0| + |ay - gy0| + |az - gz0|`
     - **Shake energy:** rolling 10-sample variance of `|a| - 1g`.
   - Trigger `TAMPER_ALARM` only if `delta_g > 0.25g` **or** sustained shake exceeds threshold for ≥ 3 consecutive frames (`60 ms` hysteresis — ignores light desk typing/taps, catches lifting or prying!).
2. **NVS Flash Persistence (`nvs_flash`):**
   - Persists across power cycles: `tamper_count`, `failed_attempts`, `last_unlock_id`, `servo_lock_angle`, `servo_unlock_angle`.
   - When you unlock Cyper, the OLED briefly shows: `WELCOME #1 | Tamper Alerts: 2` (and long-pressing Admin clears the audit log).
3. **Servo Power-Save / Anti-Buzz:**
   - After moving the deadbolt to `LOCKED` or `OPEN` (takes ~400 ms), **detach / set PWM duty = 0** so the servo never buzzes, heats up, or drains battery while sitting idle!

---

## 5. Finished-Product 3D Enclosure Design (Lab 314)

Design a clean, minimalist **2-part + deadbolt** enclosure in Fusion 360 / Onshape / FreeCAD (~**130 × 95 × 65 mm**, 2.4 mm walls, matte black or grey PLA):

1. **Main Body (Bottom Vault):**
   - **Front face:** Flush recessed cutout for the **0.96" OLED** (viewable window ~25 × 14 mm) + a tiny 5 mm frosted light-pipe hole for the **RGB status LED** + buzzer sound slots.
   - **Top-front bevel or front face:** Recessed cutout for the **Fingerprint Sensor** pad so your thumb rests naturally.
   - **Back face:** Clean cutout for USB-C power cable + flush `C5` On/Off rocker switch.
   - **Interior:** 4× M3 standoffs for the soldered perfboard (positioned in a false-floor compartment or rear electronics bay so the user's storage compartment looks completely clean — no visible wires when you open the lid!), servo mount pocket, and `C6` lid-endstop mount.
2. **Hinged Lid:**
   - Simple print-in-place or M3-bolt rear hinge + a reinforced **internal catch loop** that the servo deadbolt slides straight through when closed (the PLA catch absorbs any pulling force, never the servo horn!).
3. **Hidden Mechanical Fail-Safe:**
   - Include a tiny recessed 2 mm pinhole on the bottom/side to manually push the deadbolt open with a paperclip if the battery ever dies completely.

---

## 6. Day-by-Day Execution Schedule (Dec 22 → Jan 12)

| Date | Location | Concrete Tasks | Deliverable |
|---|---|---|---|
| **Dec 22 (Today)** | Lab 414 → Home | Borrow `G10` Fingerprint, `D14` Servo, `C6` Endstop, `F13` Buck, `C5` Switch, Perfboard + headers. Scaffold ESP-IDF project (`Project/cyper_firmware`). Verify **OLED + MPU6050** on shared I2C (`0x3C` & `0x68`), verify **Fingerprint UART2** read/enroll, verify **Servo** lock/unlock angles. Send 5-bullet Course 10 pitch to TA. | All peripherals verified individually |
| **Dec 23** | Home | Implement dual-core FreeRTOS tasks (`imu_tamper_task`, `auth_task`, `ui_output_task`, `vault_fsm_task`), NVS audit logging, tamper hysteresis, and non-blocking buzzer/OLED UI on breadboard. | **Working Minimum Demo before Christmas!** |
| **Dec 24–28** | Away | Model the 3D-printed **Cyper** vault enclosure (body + hinged lid + deadbolt catch + electronics bay divider) in CAD; draw Fritzing schematic & write README skeleton. | Print-ready `.stl` files + docs |
| **Dec 29–30** | Lab 314 → Home | 3D-print enclosure at Lab 314 (~4–5h print); solder perfboard with female headers (removable ESP32); mount OLED, fingerprint pad, servo deadbolt, endstop, and false floor; calibrate servo angles & tamper threshold inside the real enclosure. | **Finished physical Cyper product** |
| **Dec 31–Jan 2** | Away | Rest (zero hardware work). | — |
| **Jan 3–11** | Home (Exam Prep) | Prioritize **Jan 12 & Jan 14 exams**. Run 2 short 30-min sessions: 20× lock/unlock reliability test, tamper shake test, record backup demo video, finalize GitHub README. | **Demo-ready for Jan 12** |
