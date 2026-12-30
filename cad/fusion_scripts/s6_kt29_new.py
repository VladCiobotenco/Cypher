# KT29 stage B: endstop + cradle, buzzer, push button, cap, new cuts. Numbers are real KT29 mm.
def C(x): return f"(box_w/2 + ({x - 90:.4f} mm))"      # box centre anchored
def PX(x): return f"(box_w + ({x - 180:.4f} mm))"      # pod X, right wall anchored
def quad(u0, u1, v0, v1): return [R(u0, v0), R(u1, v0), R(u1, v1), R(u0, v1)]
def F(d): return f"(pod_y0 - pod_ext + ({d:.4f} mm))"  # depth behind the pod front face
def BX(x): return f"(btn_x + ({x:.4f} mm))"
def BZ(z): return f"(btn_z + ({z:.4f} mm))"


# ------------------------------------------------ Makerbot endstop, PCB flat, lever facing the catch tongue (-Y)
# Board 40x16x1.6 (M3 holes 2.5/13.5 at connector end); SS-5GL class switch 19.8x6.4x10.2, lever 14.5 x 0.3.
# Lever is modelled PRESSED (lid closed): 0.7 mm above the body; OP = 1.5 mm, FP max = 6.3 mm above the body.
c = comp("COTS_Makerbot_Endstop")
box(c, "PCB", C(58), C(98), Y(30.6), Y(46.6), Z(9), Z(10.6))
for k, y in ((1, 33.1), (2, 44.1)):
    cyl(c, f"M3_Hole_{k}", "Z", Z(9), Z(10.6), C(60.5), Y(y), 3.2, CUT, "PCB")
box(c, "Microswitch", C(75.6), C(95.4), Y(30.2), Y(40.4), Z(10.6), Z(17))
for k, x in ((1, 80.85), (2, 90.35)):
    cyl(c, f"Switch_Hole_{k}", "Z", Z(10.6), Z(17), C(x), Y(37.5), 2.35, CUT, "Microswitch")
poly(c, "Lever", "Z", Z(11.8), Z(15.8), [(C(76.1), Y(30.2)), (C(76.1), Y(29.5)), (C(91.6), Y(29.5)),
     (C(91.6), Y(29.8)), (C(77.6), Y(29.8)), (C(77.6), Y(30.2))])
box(c, "Plunger", C(83.2), C(84.8), Y(29.8), Y(30.2), Z(12.8), Z(14.8))
for k, x in ((1, 77.6), (2, 86.4), (3, 93.4)):
    poly(c, f"Terminal_{k}", "X", C(x - 0.25), C(x + 0.25), [(Y(40.4), Z(13.5)), (Y(42.6), Z(13.5)),
         (Y(42.6), Z(10.6)), (Y(43.1), Z(10.6)), (Y(43.1), Z(14)), (Y(40.4), Z(14))])
box(c, "JST_XH_3pin", C(65), C(70.75), Y(33.7), Y(43.5), Z(10.6), Z(17.6))
box(c, "JST_Cavity", C(65.8), C(69.95), Y(34.5), Y(42.7), Z(12.1), Z(17.6), CUT, "JST_XH_3pin")
for k in range(3):
    box(c, f"JST_Pin_{k+1}", C(67.55), C(68.2), Y(35.78 + 2.5 * k), Y(36.42 + 2.5 * k), Z(12.1), Z(16.6), JOIN, "JST_XH_3pin")

# ------------------------------------------------ printed cradle
c = subcomp(find("Servo_Deadbolt_Assembly"), "Endstop_Cradle"); K = "Endstop_Cradle"
box(c, K, C(57), C(98.5), Y(30.6), Y(48.8), Z(4), Z(6.5))
for k, x in ((1, 73), (2, 91)):
    box(c, f"Floor_Ear_{k}", C(x - 5.5), C(x + 5.5), Y(48.8), Y(59), Z(4), Z(6.5), JOIN, K)
    box(c, f"Adjust_Slot_{k}", C(x - 1.7), C(x + 1.7), Y(50.8), Y(56.8), Z(4), Z(6.5), CUT, K)
for k, y in ((1, 33.6), (2, 44.1)):
    box(c, f"PCB_Boss_{k}", C(57), C(63.5), Y(y - 3), Y(y + 3), Z(6.5), Z(9), JOIN, K)
for k, y in ((1, 33.1), (2, 44.1)):
    cyl(c, f"PCB_Pilot_{k}", "Z", Z(4.6), Z(9), C(60.5), Y(y), 2.5, CUT, K)
box(c, "Front_Pad", C(72), C(98.5), Y(30.6), Y(33), Z(6.5), Z(9), JOIN, K)
box(c, "Rear_Pad", C(72), C(98.5), Y(44.8), Y(46.8), Z(6.5), Z(9), JOIN, K)
box(c, "Rear_Wall", C(72), C(98.5), Y(46.8), Y(48.8), Z(6.5), Z(12.6), JOIN, K)   # takes the lever push
box(c, "Retention_Lip", C(79), C(92), Y(45.2), Y(46.8), Z(10.8), Z(12.6), JOIN, K)

# ------------------------------------------------ collar relief for the free lever, catch tip cams
c = find("Guide_Collar")
box(c, "Endstop_Lever_Relief", C(79.5), C(86.5), Y(24.9), Y(30), Z(11), Z(16.6), CUT, "Guide_Collar")
c = find("Lid_Catch_Loop"); Q = body(c, "Lid_Catch_Loop")
chamfer(c, Q, lambda p: near(p[0][2], 9.8) and near(p[1][2], 9.8) and near(p[0][1], 29.5) and near(p[1][1], 29.5), 6, "Endstop_Cam_Chamfer")
chamfer(c, Q, lambda p: near(p[0][2], 9.8) and near(p[1][2], 9.8) and near(p[0][1], 15.5) and near(p[1][1], 15.5), 5, "Swing_Lead_In")

# ------------------------------------------------ side pod: button pocket
pod = find("R307_Side_Pod"); P = "Pod_Shell"; c = pod
box(c, "Button_Dish", BX(-8), BX(8), F(0), F(1.2), BZ(-8), BZ(8), CUT, P)
box(c, "Button_Pocket", BX(-6.15), BX(6.15), F(1.2), F(7.9), BZ(-6.15), BZ(6.15), CUT, P)
box(c, "Button_Leg_Notch", BX(-6.9), BX(6.9), F(1.2), F(7.9), BZ(-3.4), BZ(3.4), CUT, P)
for k, s in ((1, -1), (2, 1)):
    a, b_ = sorted((5.0 * s, 6.9 * s))
    box(c, f"Button_Terminal_Relief_{k}", BX(a), BX(b_), F(7.9), F(12), BZ(-7.6), BZ(3.4), CUT, P)
box(c, "Button_Wire_Duct", BX(-6.9), BX(6.9), F(7.9), F(20), BZ(-7.6), BZ(-4.1), CUT, P)

# ------------------------------------------------ side pod: buzzer cradle + acoustic slots
by, bz = R(47.5, -32.2)
cyl(c, "Buzzer_Cradle_Bore", "X", PX(198), PX(203.6), by, bz, 12.2, CUT, P)
for k in range(4):
    v = -32.2 + 2.6 * (k - 1.5)
    poly(c, f"Acoustic_Slot_{k+1}", "X", PX(203.5), PX(207), quad(43.5, 51.5, v - 0.7, v + 0.7), CUT, P)

# ------------------------------------------------ printed cap (press-fit on the 3.8 mm square stub)
K = "Button_Cap"
box(c, K, BX(-5.85), BX(5.85), F(-1), F(3.1), BZ(-5.85), BZ(5.85))
capb = body(c, K)
fillet(c, capb, lambda p: near(p[0][0], p[1][0]) and near(p[0][2], p[1][2]), 1.5, "Cap_Rounds")
box(c, "Cap_Socket", BX(-1.95), BX(1.95), F(0.6), F(3.1), BZ(-1.95), BZ(1.95), CUT, K)

# ------------------------------------------------ COTS inside the pod
c = subcomp(pod, "COTS_Multi_Button")
S = "Switch_Body"
box(c, S, BX(-6), BX(6), F(4.4), F(7.9), BZ(-6), BZ(6))
cyl(c, "Plunger_Boss", "Y", F(3.6), F(4.4), "btn_x", "btn_z", 7, JOIN, S)
box(c, "Plunger_Stub", BX(-1.9), BX(1.9), F(0.6), F(3.6), BZ(-1.9), BZ(1.9), JOIN, S)
for k, (sx, sz) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
    a, b_ = sorted((6.0 * sx, 6.4 * sx))
    box(c, f"Terminal_{k+1}", BX(a), BX(b_), F(6.9), F(11.4), BZ(2.5 * sz - 0.5), BZ(2.5 * sz + 0.5))

c = subcomp(pod, "COTS_Active_Buzzer")
S = "Buzzer_Body"
cyl(c, S, "X", PX(194.1), PX(203.6), by, bz, 12)
cyl(c, "Sound_Port", "X", PX(202.1), PX(203.6), by, bz, 2, CUT, S)
for k, s in ((1, -1), (2, 1)):
    py, pz = R(47.5, -32.2 + 3.8 * s)
    cyl(c, f"Pin_{k}", "X", PX(189.1), PX(194.1), py, pz, 0.6)
des.computeAll()
report()
