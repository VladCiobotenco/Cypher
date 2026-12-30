# Cypher — Physical & Mechanical Implementation Plan (Ilyas KT30 + 3D-Printed Hybrid)

**Base Enclosure:** Ilyas Cutie MDF Pătrată cu Balamale — **KT30 (`200 × 200 × 80 mm`)**  
**CAD Target:** Autodesk Fusion 360 (Live MCP Bridge on `http://127.0.0.1:27182/mcp`)  
**Scope:** Physical integration of the KT30 MDF vault shell, right-side 3D-printed pod (housing the angled **R307 fingerprint sensor**, **bare `Ø12 × 9.5 mm` active buzzer** with sound slots, and **multipurpose push button**), side-mounted **SG90/MG90S deadbolt** with an upright **BigTreeTech/MakerBot v1.2 mechanical endstop** behind `Guide_Collar`, lower electronics bay (`32 mm` tall: ESP32, 400-pt breadboard, MPU6050, LM2596 5 V buck regulator, 2S LiPo bay), front-mounted 0.96" OLED, and a load-bearing 3D-printed false-floor platform (`~187 × 187 × 3.2 mm`, fits Prusa MK3 bed, with 4 corner legs + center support pillar).

---

## 1. Parametric Enclosure Baseline (Ilyas KT30 — Physically Measured)

Confirmed from physical box measurements & photos (**hollow skirted lid + chamfered base**, mortised rear brass hinges `20 mm` from left/right edges, no front clasp):

| Fusion Parameter | Measured Value | Description |
|---|---:|---|
| `box_w` | `200.0 mm` | KT30 outer width (X) |
| `box_d` | `200.0 mm` | KT30 outer depth (Y) |
| `box_h` | `80.0 mm` | KT30 total outer height (Z) (`base_h 57 + lid_h 23`) |
| `inner_w` | `185.0 mm` | Measured inner cavity width (X) |
| `inner_d` | `185.0 mm` | Measured inner cavity depth (Y) |
| `mdf_wall_t` | `7.5 mm` *(10 mm max rim)* | Effective side-wall thickness `(200 - 185)/2 = 7.5 mm`; `10 mm` at outer bevel rim |
| `mdf_bottom_t` | `5.0 mm` | Measured MDF bottom panel thickness |
| `mdf_top_t` | `5.0 mm` | Measured MDF lid top panel thickness |
| `base_h` | `57.0 mm` | `4 mm` bottom chamfer + `50 mm` flat wall + `3 mm` top rim chamfer (inner base depth `~53–54 mm`) |
| `lid_h` | `23.0 mm` | `3 mm` lower chamfer + `10 mm` flat skirt + `10 mm` 3-step top chamfer (hollow interior `~18 mm` deep) |
| `base_bot_chamfer` | `4.0 mm` | Bottom exterior bevel — `R307_Side_Pod` inner corner must clear this `4 mm` chamfer! |
| `hinge_edge_offset` | `20.0 mm` | Both rear brass hinges sit `20 mm` from left/right edges, flush inside (zero inner protrusion) |
| `elec_bay_h` | `32.0 mm` | Lower electronics bay height (under false-floor deck) |
| `deck_t` | `3.2 mm` | 3D-printed false-floor platform thickness (`184.0 × 184.0 mm` with `0.5 mm`/side drop-in clearance) |
| `r307_tilt_deg` | `25.0 deg` | Ergonomic upward tilt angle of external R307 sensor face |
| `bolt_clear` | `0.4 mm` | Radial clearance for sliding 6 mm square PLA deadbolt pin |
| `endstop_free_tip` | `5.0 mm` | Measured MakerBot v1.2 metal lever height above red PCB edge (`19.0 mm` M3 hole spacing) |

### Vertical Stackup (`80 mm` Total Outer Height, `70 mm` Total Inner Height)
* `0 – 5.0 mm`: MDF bottom panel (`mdf_bottom_t = 5 mm`; `4 mm` exterior bottom chamfer; add `≥ 8 mm` stick-on rubber feet underneath to clear the pod's under-box insert bosses).
* `5.0 – 37.0 mm` (**`32.0 mm`**): **Lower Electronics Bay** — houses ESP32 (`13 mm` H), 400-pt half-size breadboard (`85 × 55 × 9.7 mm`) + Dupont jumper clearance, 2S LiPo (`~18–20 mm` H), LM2596 5 V buck converter (`14 mm` H), MPU6050 (`5 mm` H), **side-mounted SG90/MG90S servo** (`~12–18 mm` H), and the upright **MakerBot v1.2 endstop** behind `Guide_Collar`.
* `37.0 – 40.2 mm` (**`3.2 mm`**): **3D-Printed False-Floor Separator Deck** (`184.0 × 184.0 × 3.2 mm`, underside `4 mm` stiffening ribs routed strictly in clear corridors + 4 corner legs + **center support pillar**; fits Prusa MK3 `250 × 210 mm` bed with `13 mm` Y-margin on each side).
* `40.2 – 75.0 mm` (**`~34.8 mm`**): **Upper Storage Compartment** (`185 × 185 × 34.8 mm` spanning the upper `~17 mm` of the base + `~18 mm` hollow lid cavity).
* `75.0 – 80.0 mm`: MDF lid top panel (`mdf_top_t = 5 mm`).

---

## 2. Servo Deadbolt & Hybrid Closing System (Makerbot Endstop + Side-Pod Button)

### 2.1 Side-Mounted SG90 / MG90S Deadbolt
* **Actuation:** Side-mounted SG90 (or drop-in metal-gear **MG90S**, identical `22.2 × 11.8 × 31 mm` footprint) drives a horizontal **6 mm square PLA deadbolt pin** via a Scotch-yoke pin-in-slot linkage (`±35°` sweep, `13.19 mm` total travel; `−35°` locked, `+35°` unlocked).
* **Double-Shear Load Protection:** When locked, the deadbolt passes through the fixed double-walled **Guide Collar** and through **`Lid_Catch_Loop`** (mounted to the lid underside with epoxy + short wood screws). All upward prying force shears into the collar and MDF wall—zero load reaches the servo gears.
* **Electrical Rules:** Powered from the **5 V Buck Converter** + `100–470 µF` capacitor; PWM detached (`duty = 0`) ~400 ms after actuation.

### 2.2 Makerbot Endstop Behind `Guide_Collar` (`GPIO 33`)
* **Module:** **BigTreeTech / MakerBot v1.2 mechanical endstop PCB** (`40 × 16 × 1.6 mm`, sub-miniature `1A 125V` microswitch with curved spring-steel lever along the top edge, horizontal 4-pin JST-XH connector on the left, 2× M3 holes `19 mm` apart).
* **Placement:** Mounted **upright** on a braced 3D-printed `Endstop_Cradle` (with captive M3 nuts and `±1 mm` vertical adjustment slots) directly behind `Guide_Collar`. A full-height rear striker rib on `Lid_Catch_Loop` terminates in a flat `6 × 7 mm` foot that presses straight down **`3.0 mm`** onto the curved metallic lever at `0°` closed (`1.35 mm` safety margin before switch body; lever completely free at `≥ 1.25°` open).
* **Why This Placement Is Ideal:** Leaves `Guide_Collar` at full solid shear strength, keeps the deadbolt path 100% clear, lets the MDF lid rim take the hard stop (switch can never be crushed), and physically confirms **`Lid_Catch_Loop` is fully seated** before `AUTO_LOCK_WAIT` fires the SG90.

### 2.3 External Multipurpose Push Button on the Side Pod (`GPIO 32`)
* **Placement:** Mounted cleanly on the **3D-printed right-side pod** (accessible next to the R307 sensor; tactile `6×6` / `12×12 mm` with 3D-printed button cap or compact panel-mount switch).
* **Security & Extensibility:** Supports short-press, double-press, and long-press gestures for current and future features (e.g., hold-open / stay-unlocked toggle, OLED page cycling, long-press fingerprint enrollment, clear NVS audit log, buzzer mute). All privileged actions (enroll, clear log) are strictly **firmware-gated behind the authenticated `OPEN` state**.

---

## 3. Integrated Right-Side 3D-Printed Pod (`R307_Side_Pod`)

Consolidating all three external user-interface elements into the right-side pod eliminates extra MDF drilling:
1. **R307 Optical Fingerprint Sensor (`56 × 20 × 21.5 mm`):** Angled **`25°` toward the user** for natural thumb scanning.
2. **Bare Active (Non-Passive) Buzzer (`Ø 12 × 9.5 mm`, 2-pin):** Press-fit / cradled inside the pod cavity directly behind **3–4 acoustic vent slots** printed into the pod wall (loud, unmuffled alerts with zero extra holes in the MDF). Driven via an NPN transistor (`2N2222`/`BC547` + `1 kΩ` base resistor) on the breadboard from the 5 V rail (`GPIO 4` digital ON/OFF).
3. **Multipurpose Push Button (`D5`):** Mounted on the pod's accessible side/front-lower face (`GPIO 32`).
4. **Under-Box Screw Mounting & Cable Routing:**
   * Integrated **under-box L-flange** with 2× M3 heat-set insert bosses (`7 mm` below MDF bottom, cleared by `≥ 8 mm` box feet); 2× M3 countersunk screws fasten **downward from inside the MDF base** (tamper-proof from outside).
   * Single concealed **`Ø 10 mm` wire pass-through hole** through the right MDF wall (enlarged from `Ø 8 mm` to comfortably pass 4× R307 + 2× active buzzer + 2× button = 8 wires) plus removable rear service cover.

---

## 4. Front OLED Integration & Exterior Cutouts

* **0.96" I2C OLED (`SSD1306`, `27.3 × 27.8 mm` PCB):** Front (`-Y`) MDF cutout (`~26 × 15 mm`) finished with `OLED_Front_Bezel` (cosmetic front trim + rear PCB cradle).
* **Mechanical Fail-Safe Pinhole:** Concealed `Ø 2 mm` hole on the **left (`-X`) MDF wall** aligned with the sideways-sliding 6 mm square deadbolt pin so a straight wire can push the bolt unlocked if the battery dies.

---

## 5. Internal Floorplan (`185 × 185 × 32 mm` Lower Bay) & 3D-Printed False Floor

* **Front Zone (`Y ≈ 0..50 mm`):** Side-mounted SG90/MG90S servo bracket + double-walled `Guide_Collar` + `Deadbolt_Pin` + **upright MakerBot v1.2 endstop cradle behind `Guide_Collar`** (front-center) & `OLED_PCB_Cradle` (front-left).
* **Left-Center:** **400-pt Half-Size Breadboard (`85 × 55 × 9.7 mm`)** + **ESP32 DevKit V1** (also holds the NPN buzzer driver transistor + `1 kΩ` resistor + servo decoupling capacitor).
* **Rear-Right:** **2S 7.4 V LiPo Battery Bay (`76 × 41 × 16 mm`)** with strap slots so the pack cannot shift and trigger false IMU alarms.
* **Mid-Right:** **LM2596 5 V Buck Converter Tray (`47.2 × 24.4 mm`)** near the battery bay and the concealed `Ø 10 mm` right-wall cable entry.
* **Center:** **MPU6050 GY-521 Rigid Boss** screwed to the MDF base floor + **Center Support Pillar** for the `184.0 × 184.0 × 3.2 mm` false-floor platform.
* **False-Floor Platform (`False_Floor_Platform`):** `184.0 × 184.0 × 3.2 mm` deck (fits Prusa MK3 `250 × 210 mm` bed with `13 mm` Y-margin/side), 4× corner support legs + center pillar (`32 mm` tall), underside stiffening ribs routed strictly in clear zones, deepened front notch for `Lid_Catch_Loop` + striker rib, and rear finger-lift slot.

---

## 6. COTS Component Checklist (Fusion 360 Assembly)

| # | Component | Envelope | Source in Fusion 360 |
|---|---|---|---|
| 1 | **400-Pt Half-Size Breadboard** | `85 × 55 × 9.7 mm` | Imported `cad/cots/cots_adafruit_64_halfsize_breadboard_b5.step` |
| 2 | **R307 Optical Fingerprint Sensor** | `56 × 20 × 21.5 mm` | Datasheet-exact parametric Fusion component |
| 3 | **SG90 / MG90S Micro Servo** | `22.2 × 11.8 × 31 mm` | Datasheet-exact parametric Fusion component (`Servo_Horn_Revolute`) |
| 4 | **ESP32 DevKit V1** | `54.5 × 28 × 13 mm` | Datasheet-exact parametric Fusion component |
| 5 | **0.96" I2C OLED SSD1306 (4-pin)** | `27.3 × 27.8 × 4.5 mm` | Datasheet-exact parametric Fusion component |
| 6 | **MPU6050 GY-521 IMU** | `21 × 16 × 3 mm` | Datasheet-exact parametric Fusion component |
| 7 | **LM2596 5 V Buck Converter** | `43 × 21 × 14 mm` | Datasheet-exact parametric Fusion component |
| 8 | **2S 7.4 V LiPo Battery Pack** | `~70 × 35 × 18 mm` | Datasheet-exact parametric Fusion component |
| 9 | **Makerbot Mechanical Endstop PCB** | `~40 × 16 × 10 mm` + lever | Datasheet-exact parametric Fusion component (at base of `Lid_Catch_Loop`) |
| 10 | **Bare Active Buzzer (2-pin)** | `Ø 12 × 9.5 mm` | Datasheet-exact parametric Fusion component (inside `R307_Side_Pod`) |
| 11 | **Multipurpose Push Button (`D5`)** | `12 × 12 × 7.3 mm` tactile + cap | Datasheet-exact parametric Fusion component (on `R307_Side_Pod`) |
| 12 | **M3×10 Countersunk Screws & M3 Heat-Set Inserts** | ISO 10642 / `Ø 4.0 × 5.7 mm` | Datasheet-exact parametric Fusion components |

---

## 7. Fusion 360 Update & Verification Checklist (KT30)
1. Measure the physical **Ilyas KT30 (`200 × 200 × 80 mm`)** box and update User Parameters (`box_w`, `box_d`, `box_h`, `mdf_wall_t`, `mdf_bottom_t`, `mdf_top_t`, `lid_h`, `elec_bay_h=32`, `deck_t=3.2`).
2. Verify `False_Floor_Platform` (`~187 × 187 × 3.2 mm`, Prusa MK3 compatible) with 4 corner legs + center support pillar clears all lower-bay modules and rear hinge hardware.
3. Verify `Lid_Catch_Loop` length matches the measured `lid_h` and `mdf_top_t`, and confirm its rear striker foot depresses the upright **MakerBot v1.2 endstop** lever cleanly at `0°` closed.
4. Re-verify linked kinematic joints (`Servo_Horn_Revolute`, `Deadbolt_Slider`, `Horn_To_Bolt_Link`), lid swing (`1°–90°`), and re-export `Cypher_Vault.f3d`, `Cypher_Vault_Assembly.step`, and all 14 watertight `.stl` files to `cad/exports/`.
