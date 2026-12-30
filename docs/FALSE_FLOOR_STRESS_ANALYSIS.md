# `False_Floor_Platform`: Stress, Max-Weight & Reliability Analysis

**Date:** 2026-12-29 | **Model:** live `Cypher` document, Fusion 2707.1.38 (read-only, model not changed)
**Method:** closed-form beam, plate and buckling analysis on dimensions read from the live B-Rep. **This is not FEA.**

## 1. Verdict

| | PLA | PETG |
|---|---:|---:|
| **Long-term load, spread over the deck** (calculated limit) | **8.8 kg** | 7.0 kg |
| **Suggested label rating, spread load** (margin for model uncertainty) | **5 kg** | 5 kg |
| **Long-term load concentrated mid rear or side edge** | **1.0 kg** | 0.8 kg |
| Long-term load concentrated in a bay centre | 3.0 kg | 2.4 kg |
| Short-term spread load, before battery contact | ~23 kg | ~15 kg |
| Short-term point load at the rear edge, before contact or yield | **~3 kg** | ~2 kg |

- **#1 weak spot: the middle of the rear edge, at `Finger_Lift_Slot`.** It spans 172 mm between the rear legs with a slot cut into it and no rib across it.
- A wallet, phone, keys and coins (0.5–1 kg spread out) are well within limits.
- A firm palm press (50–100 N) at the middle of the rear edge is **not** safe. It can crack the slot corner or push the deck onto the LiPo.

## 2. Why there is no FEA here

- The licence is Education, and the Simulation workspace and `adsk.sim` API (including Linear Static Stress) are present.
- `adsk.sim.Simulations.get()` returned null for an unsaved scratch document holding a copy of the platform, in both direct and parametric mode. No study could be created, so nothing was meshed or solved.
- The cause is not proven. The scratch document being unsaved is one possibility; it was not saved to the cloud hub without permission. The API was not tried on the Cypher document, because it would add a Simulation product to it.
- CalculiX (`ccx`) and the Gmsh Python module were not found on this PC.

## 3. Geometry from the live B-Rep

| Item | Value |
|---|---|
| Bounding box | X 8–192, Y 8–192, Z 5–40.2 mm (184 × 184 × 35.2) |
| Volume | **138.23 cm³** (deck 105.9, legs + pillar 23.0, ribs 9.3) |
| Mass, 100 % solid | PLA 171 g, PETG 176 g |
| Mass, realistic print\* | **PLA ~132 g, PETG ~135 g** |
| Deck | 3.2 mm (Z 37.0–40.2) |
| Ribs | 2.4 mm wide × **4 mm** deep (Z 33–37) |
| Corner legs | 4 × (12 × 12 × 32 mm), centres at 14 / 186 mm |
| Center pillar | 12 × 12 × 32 mm, X 94–106, Y 96–108 |
| `Deadbolt_Notch` | 13 × 32.5 mm, open at the front, R3 corners |
| `Finger_Lift_Slot` | 30 × 12 mm, open at the rear, R3 corners |

\*4 perimeters, 5 top + 5 bottom layers at 0.2 mm, 35 % infill. The body's Fusion material is currently `Steel`, so Fusion's own mass readout is wrong.

### Clear bays between ribs

| Bay | a × b (mm) | Note |
|---|---|---|
| Rear-right | **88.4 × 92.7** | Largest near-square bay, above the LiPo |
| Left-center | 59.4 × 111.1 | Above the breadboard and ESP32 |
| Front-right | 83.1 × 53.1 | Front edge free, no rib |
| Front-left | 61.8 × 27.5 | Front edge free; continues to the notch at X 93.5 |
| Mid-right | 117.4 × 31.0 | Above the buck converter |
| Rear-left | 59.4 × 38.2 | |
| Rear-center | 26.6 × 81.1 | |
| Behind the notch | 20.6 deep | Notch root to first rib |
| Rear edge between edge ribs | **71 long** | Unribbed, contains the finger slot |

**The bay sizes are not the real spans.** The 4 mm ribs flex with the deck, so they are not rigid supports. The real spans are **172 mm** along each edge (leg to leg) and **121.6 mm** diagonally (leg to pillar).

### Clearance below the deck

| Component | Top Z | Vertical gap to deck (Z 37) |
|---|---:|---:|
| **`Guide_Collar`** (printed part, not electronics) | 36.5 | **0.5 mm** |
| OLED PCB | 34.3 | **2.7 mm** |
| OLED `PCB_Cradle` | 34.0 | 3.0 mm |
| Deadbolt pin | 30.5 | 6.5 mm |
| Endstop lever | 30.7 | 6.3 mm |
| Endstop cradle | 28.5 | 8.5 mm |
| Servo horn (modelled position) | 27.1 | 9.9 mm |
| **2S LiPo** | 26.0 | **11.0 mm** |
| LM2596 capacitors | 22.0 | 15.0 mm |
| ESP32 | 21.9 | 15.1 mm |
| MPU6050 | 14.0 | 23 mm |

- **The Dupont wires are not modelled.** A 14 mm housing plugged into the breadboard (top at Z 14.7) plus its wire bend reaches roughly Z 34–37, leaving about 0–3 mm. Check this on the real build and use low-profile or right-angle jumpers.
- The front of the deck lands on `Guide_Collar` after only 0.5 mm. That protects the OLED and the notch.

## 4. Assumptions

| | PLA | PETG |
|---|---:|---:|
| Effective modulus, XY | 2.4 GPa | 1.6 GPa |
| Short-term yield | 37 MPa | 32 MPa |
| Long-term creep-safe stress | 10 MPa | 8 MPa |
| Creep deflection multiplier | ×2.0 | ×1.8 |
| Z interlayer strength | 18 MPa | 18 MPa |

- These are typical FDM values chosen within the requested ranges, not test data for your filament.
- Poisson's ratio is 0.36 for both. The legs rest on the MDF and cannot pull down.
- **Edges:** treated as a beam strip of width L/4 = 43 mm. Deflections are given as a range. The low end is the Lévy plate solution for a load on a free edge between line supports; the high end is the isolated strip.
- **Bays:** Westergaard plate formula for a Ø20 mm contact patch, plus a more conservative strip of width L/2.
- **Slot and notch corners:** stress concentration factor **1.8**. This is an estimate based on thin-plate bending around holes.
- **Accuracy:** treat loads as good to about ±40 %. The strip width and the factor of 1.8 matter most.

### Why the center pillar does not help the edges

Take moments about the line through the two rear legs. For a load 5 mm from that line, the pillar can carry at most 5/84 = **6 %**, because nothing holds the front of the deck down. The same applies to the other edges. Edge loads are therefore carried almost entirely by the two nearest legs over 172 mm. `Rib_Pillar_Rear` runs front-to-back, so it does not stiffen the rear edge either.

## 5. Load cases

"FoS 2.5" is against short-term yield. "Long-term" is the creep-safe limit, which governs in every case.

### Case 1: Uniform load

| Location | PLA long-term | PLA FoS 2.5 | PLA contact | PETG long-term | PETG FoS 2.5 | PETG contact |
|---|---:|---:|---:|---:|---:|---:|
| **Rear edge at slot (governs)** | **8.8 kg** | 13.0 kg | 23–34 kg | **7.0 kg** | 11.2 kg | 15–23 kg |
| Side edges | 9.9 kg | 14.7 kg | > 60 kg | 7.9 kg | 12.7 kg | > 40 kg |
| Deck over pillar | 18.0 kg | 26.6 kg | n/a | 14.4 kg | 23.0 kg | n/a |

At 5 kg in PLA the rear edge sags about 1.6–2.4 mm, or 3–5 mm after long-term creep. The MDF floor under the pillar also flexes slightly (about 0.012 mm/N if the box stands on corner feet).

### Case 2: Concentrated load (Ø20 mm patch)

| Location | PLA long-term | PLA FoS 2.5 | PLA yield | PLA contact | PETG long-term | PETG contact |
|---|---:|---:|---:|---:|---:|---:|
| Rear-right bay centre | 3.5–5.8 kg | 5.2–8.6 kg | 13–21 kg | 12–34 kg | 2.8–4.6 kg | 8–22 kg |
| Left bay centre | 3.0 kg | 4.4 kg | 11 kg | 23–47 kg | 2.4 kg | 16–31 kg |
| **Side edge middle** | **1.1 kg** | 1.6 kg | 4.0 kg | 8–12 kg | 0.9 kg | 5–8 kg |

The side edges are weak despite their ribs. A 4 mm rib doubles the stiffness, but it puts the peak stress at the rib tip. Section modulus falls from 73 to 46 mm³, so the ribbed strip reaches yield **sooner** than the plain deck.

### Case 3: Notch and slot edges

| Location | PLA long-term | PLA FoS 2.5 | PLA yield | PLA contact | PETG long-term | PETG contact |
|---|---:|---:|---:|---:|---:|---:|
| **Rear edge at `Finger_Lift_Slot`** | **1.0 kg** | 1.5 kg | 3.8 kg | 3.2–4.8 kg (LiPo) | 0.8 kg | 2.1–3.2 kg |
| Front-left, between leg and collar | 2.1 kg | 3.1 kg | 7.7 kg | 14–24 kg (OLED) | 1.7 kg | 10–16 kg |

- Beside `Deadbolt_Notch`, only about **0.13–0.2 kg** closes the 0.5 mm gap. The collar then acts as a front support. The shorter span this creates between the collar and the right leg (32 mm) is stronger still.
- Without the collar, the front edge would be at least as weak as the rear. **Do not increase the 0.5 mm gap** without adding another front support.

### Case 4: Legs and pillar

| Check | PLA | PETG |
|---|---:|---:|
| Euler buckling, fixed-free, printed shell only | 6.3 kN | 4.4 kN |
| Shell compression at 100 N per leg | 1.4 MPa | 1.4 MPa |
| Sideways force at the foot to delaminate the root | ~123 N | ~123 N |
| Same, with FoS 2.5 and a corner factor of 1.5 | **~33 N** | ~33 N |

Buckling and crushing are not a concern. The risk is a **sideways knock**, because the layer lines cross the leg root at a sharp corner. This mostly matters when the platform is handled or dropped outside the box.

### Case 5: Heat, creep and impact

**Heat.** Assuming 1–1.5 W average inside the box, the air warms roughly 4–5 °C above the room, with perhaps 10–15 °C more just above the LM2596. In a 25–30 °C room the deck stays around 45 °C or below, so PLA is acceptable. A hot car or direct sun can exceed 55 °C, where PLA is **not** acceptable. The power figure is assumed, not measured.

**500 g dropped from 15 cm** (energy method, all energy absorbed by the deck, so conservative):

| Location | Peak force | Deflection | Nominal stress | Result (PLA) |
|---|---:|---:|---:|---|
| Rear edge | 70–85 N | 20–25 mm (11 mm available) | 38–47 MPa before corner factor | **Fails:** likely crack and LiPo contact |
| Rear-right bay | 130–215 N | 7–12 mm (11 mm available) | ~38 MPa | **Marginal:** about at yield |

At the rear edge, the drop height that just reaches the LiPo is only about **2.5–4 cm**. PETG deflects about 25 % more but is tougher, so it is less likely to crack and more likely to touch.

## 6. Recommended improvements, ranked

None of these have been applied. The leg positions and the rear rib were checked against the modelled bodies with no interference; wiring is not modelled.

| # | Change | Estimated effect | Cost |
|---|---|---|---|
| **1** | **Rear mid-leg**, 12 × 12 mm at X 94–106, Y 166–178 | Rear-edge point deflection **÷4**; removes the slot-corner stress peak, so the point limit rises from 1.0 to **~1.9 kg** | ~4 g |
| **2** | **Side mid-legs**: left 3 × 20 mm at X 8–11, Y 90–110; right 10 × 12 mm at X 182–192, Y 104–116 | With #1, spread limit roughly **doubles to ~17 kg**; side-edge deflection ÷4 | ~5 g |
| **3** | **Deck 3.2 → 4.0 mm** | Strength **×1.56**, stiffness **×1.95** everywhere | up to 33 g; 0.8 mm less storage height if added upward |
| **4** | **Continuous rear rib**, 2.4 × 8 mm at Y 177.6–180, X 20–180 | Rear stiffness **×6.4**, strength only **×1.14** | ~4 g |
| **5** | **Deepen side ribs from 4 to 8 mm** (clearance not checked) | Stiffness **×3.0**, strength **×1.8** | ~3 g |
| **6** | 2–3 mm fillets at leg roots; slot corners R3 → R6 | Removes most of the 1.5 leg-root factor; modest gain at the slot | ~1 g |

**Best value: #1 and #2.** Adding #3 brings the rear-edge point limit to about 3 kg.

**Print settings:** 4–5 perimeters, 5–6 solid top and bottom layers, 35–40 % gyroid infill, legs 100 % solid. Print top face down. Solid layers and perimeters matter more than infill.

**PLA or PETG:** with the current geometry PLA is stiffer and carries more. Choose PETG if the box may get hot, and add #1 and #2 with it, because PETG sags about 50 % more.

## 7. Before relying on these numbers

1. Load the middle of the rear edge with 1 kg, with the electronics removed. Expect about **2.3–3.5 mm** of immediate sag in PLA. More than that means this analysis is optimistic for your print.
2. Leave 5 kg spread over the deck for 24 h and check that the sag stabilises.
3. Check wire clearance above the breadboard and LiPo with the deck fitted.
