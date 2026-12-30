# COTS components (native, datasheet envelopes). Breadboard STEP is imported first.
def XC(n): return f"(box_w/2 + ({n - 80:.4f} mm))"
XS, ZS = XC(103.6), Z(13)                     # servo shaft axis (parallel to Y)
YB = Y(57.5)                                  # servo bottom face
def YSV(s): return f"({YB} - ({s:.4f} mm))"   # servo datasheet Z -> world Y
def H(r, w):                                  # horn frame: r along arm, w across
    r, w = E(r), E(w)
    return (f"({XS} + {r}*sin(servo_horn_deg) + {w}*cos(servo_horn_deg))",
            f"({ZS} + {r}*cos(servo_horn_deg) - {w}*sin(servo_horn_deg))")

# 1 breadboard: rotate long side to +Y, place parametrically
for o in root.occurrences:
    if o.component.name.startswith("Halfsize"):
        o.component.name = "COTS_Breadboard_400pt"
c = comp("COTS_Breadboard_400pt")
b = c.bRepBodies.item(0); b.name = "Breadboard"
mv = c.features.moveFeatures
col = adsk.core.ObjectCollection.create(); col.add(b)
m4 = adsk.core.Matrix3D.create()
m4.setToRotation(1.5707963267948966, adsk.core.Vector3D.create(0, 0, 1), adsk.core.Point3D.create(0, 0, 0))
i = mv.createInput2(col); i.defineAsFreeMove(m4); mv.add(i)
i = mv.createInput2(col); i.defineAsTranslateXYZ(*[VI.createByString(e) for e in (X(65), Y(40), Z(4))], True); mv.add(i)

# 2 ESP32 DevKit V1 (54.5 x 28), straddling the breadboard; seated pin length not modelled
c = comp("COTS_ESP32_DevKit_V1")
T = 13.7
for k, x in ((1, 24.8), (2, 50.2)):
    box(c, f"Header_{k}", X(x - 1.27), X(x + 1.27), Y(53.2), Y(91.3), Z(T), Z(T + 2.5))
box(c, "PCB", X(23.5), X(51.5), Y(45), Y(99.5), Z(T + 2.5), Z(T + 4.1))
box(c, "WROOM_Shield", X(28.5), X(46.5), Y(74), Y(99.5), Z(T + 4.1), Z(T + 7.2))
box(c, "MicroUSB", X(33.5), X(41.5), Y(44), Y(49.6), Z(T + 4.1), Z(T + 6.9))

# 3 OLED 0.96in SSD1306, header at the bottom edge
c = comp("COTS_OLED_096_SSD1306")
box(c, "PCB", X(23.35), X(50.65), Y(7.7), Y(8.9), Z(5.5), Z(33.3))
box(c, "Glass", X(23.65), X(50.35), Y(6.2), Y(7.7), Z(10.35), Z(29.65))
box(c, "Header", X(31.92), X(42.08), Y(8.9), Y(10.7), Z(5.9), Z(8.4))
for k in range(4):
    cyl(c, f"Pin_{k+1}", "Y", Y(10.7), Y(16.9), X(33.19 + 2.54 * k), Z(7.15), 0.64)

# 4 MPU6050 GY-521
c = comp("COTS_MPU6050_GY521")
box(c, "PCB", XR(72.5), XR(93.5), Y(66), Y(82), Z(10), Z(11.6))
box(c, "Sensor_QFN", XR(81), XR(85), Y(72), Y(76), Z(11.6), Z(12.5))
box(c, "Regulator", XR(75), XR(78), Y(74), Y(75.6), Z(11.6), Z(13))
for k, x in ((1, 75.4), (2, 90.6)):
    cyl(c, f"Mount_Hole_{k}", "Z", Z(10), Z(11.6), XR(x), Y(79.4), 3, CUT, "PCB")

# 5 LM2596 buck module (43 x 21 x 14)
c = comp("COTS_LM2596_Buck")
box(c, "PCB", XR(96.5), XR(139.5), Y(64), Y(85), Z(7), Z(8.6))
box(c, "LM2596_IC", XR(110), XR(120), Y(65), Y(74), Z(8.6), Z(13.1))
box(c, "Inductor", XR(121), XR(133), Y(71.5), Y(83.5), Z(8.6), Z(15.6))
box(c, "Trimpot", XR(110), XR(119.5), Y(79), Y(83.5), Z(8.6), Z(18.6))
cyl(c, "Cap_In", "Z", Z(8.6), Z(21), XR(103), Y(74.5), 8)
cyl(c, "Cap_Out", "Z", Z(8.6), Z(21), XR(135), Y(66.5 + 1.8), 5)

# 6 2S LiPo 70 x 35 x 18
c = comp("COTS_LiPo_2S_7V4")
box(c, "LiPo_Pack", XR(77), XR(147), YR(102.5), YR(137.5), Z(7), Z(25))
fillet(c, body(c, "LiPo_Pack"), lambda p: near(p[0][1], p[1][1]) and near(p[0][2], p[1][2]), 2, "Pack_Rounds")

# 7 SG90 / MG90S on its side, shaft toward the front wall
c = comp("COTS_SG90_MG90S_Servo")
S = "Servo_Body"
SX = 109.1
box(c, S, XC(SX - 11.25), XC(SX + 11.25), YSV(22.7), YSV(0), Z(7), Z(19))
box(c, "Flange", XC(SX - 16.1), XC(SX + 16.1), YSV(18.3), YSV(15.8), Z(7), Z(19), JOIN, S)
cyl(c, "Gear_Boss", "Y", YSV(26.7), YSV(22.7), XS, ZS, 11.8, JOIN, S)
cyl(c, "Spline", "Y", YSV(29), YSV(26.7), XS, ZS, 4.6, JOIN, S)
for k, x in ((1, SX - 14), (2, SX + 14)):
    cyl(c, f"Ear_Hole_{k}", "Y", YSV(18.3), YSV(15.8), XC(x), ZS, 2.1, CUT, S)
cyl(c, "Horn", "Y", YSV(31.5), YSV(27), XS, ZS, 7)
cyl(c, "Horn_Bore", "Y", YSV(29), YSV(27), XS, ZS, 4.6, CUT, "Horn")
poly(c, "Horn_Arm", "Y", YSV(31.5), YSV(29.5), [H(0, -2.5), H(0, 2.5), H(13.5, 2.5), H(13.5, -2.5)], JOIN, "Horn")
px, pz = H("horn_r", 0)
cyl(c, "Horn_Drive_Pin", "Y", Y(20.5), YSV(31.5), px, pz, 2)

# 8 R307 (56 x 20 x 21.5), tilted; lens platform recessed 0.5 below the pod face
c = comp("COTS_R307_Fingerprint")
def quad(u0, u1, v0, v1): return [R(u0, v0), R(u1, v0), R(u1, v1), R(u0, v1)]
poly(c, "R307_Body", "X", XO(163.5), XO(183.5), quad(3.9, 59.9, -22, -2.5))
poly(c, "Lens_Platform", "X", XO(165.5), XO(181.5), quad(12, 36, -2.5, -0.5), JOIN, "R307_Body")
poly(c, "JST_Socket", "X", XO(167.5), XO(179.5), quad(54.9, 59.9, -21, -16), CUT, "R307_Body")

# 9 fasteners
c = comp("COTS_M3x10_CSK_Screws")
i_ = comp("COTS_M3_HeatSet_Inserts")
bt = "mdf_bottom_t"
for k, y in ((1, 20), (2, 72)):
    xs, ys = XO(147), f"(pod_y0 + {y} mm)"
    rev(c, f"Flange_Screw_{k}", "Y", ys, [(xs, f"({bt} - 0.6 mm)"), (xs, f"({bt} - 10.6 mm)"),
        (f"({xs}+1.5 mm)", f"({bt} - 10.6 mm)"), (f"({xs}+1.5 mm)", f"({bt} - 1.85 mm)"), (f"({xs}+2.75 mm)", f"({bt} - 0.6 mm)")])
    cyl(i_, f"Flange_Insert_{k}", "Z", -6.9, -1.2, xs, ys, 4.6)
    cyl(i_, f"Flange_Insert_Bore_{k}", "Z", -6.9, -1.2, xs, ys, 3, CUT, f"Flange_Insert_{k}")
for k, x in ((1, 164), (2, 183)):
    v = -32
    rev(c, f"Cover_Screw_{k}", "X", XO(x), [R(70.4, v), R(60.4, v), R(60.4, v + 1.5), R(69.15, v + 1.5), R(70.4, v + 2.75)])
    rev(i_, f"Cover_Insert_{k}", "X", XO(x), [R(68, v), R(62.3, v), R(62.3, v + 2.3), R(68, v + 2.3)])
    rev(i_, f"Cover_Insert_Bore_{k}", "X", XO(x), [R(68, v), R(62.3, v), R(62.3, v + 1.5), R(68, v + 1.5)], CUT, f"Cover_Insert_{k}")
report()
