# Custom 3D-printed parts
def XC(n): return f"(box_w/2 + ({n - 80:.4f} mm))"
def XK(n): return f"({XC(103.6)} + horn_r*sin(servo_horn_deg) + ({n - 97:.4f} mm))"  # moves with the bolt
def quad(u0, u1, v0, v1): return [R(u0, v0), R(u1, v0), R(u1, v1), R(u0, v1)]

# ---------------------------------------------------------------- R307_Side_Pod
c = comp("R307_Side_Pod"); P = "Pod_Shell"
t = "((pod_z0 + 4 mm + 68 mm*sin(r307_tilt_deg))/cos(r307_tilt_deg))"
rb = (f"(pod_y0 + 68 mm*cos(r307_tilt_deg) + {t}*sin(r307_tilt_deg))", -4)
poly(c, P, "X", XO(160), XO(187), [("pod_y0", -4), ("pod_y0", "pod_z0"), R(68, 0), rb])
fillet(c, body(c, P), lambda p: near(p[0][0], 187) and near(p[1][0], 187) and
       (vertical(p) or (max(p[0][2], p[1][2]) > 40 and min(p[0][2], p[1][2]) > 10)), 3, "Pod_Rounds")
box(c, "Under_Box_Flange", XO(135), XO(160), "(pod_y0 + 4 mm)", "(pod_y0 + 84 mm)", -4, 0, JOIN, P)
fillet(c, body(c, P), lambda p: vertical(p) and near(p[0][0], 135), 4, "Flange_Rounds")
poly(c, "Sensor_Cavity", "X", XO(163.1), XO(183.9), quad(3.5, 70, -25, -2.5), CUT, P)
poly(c, "Lens_Window", "X", XO(165), XO(182), quad(11.5, 36.5, -3, 4), CUT, P)
poly(c, "Cable_Channel", "X", XO(168), XO(179), quad(45, 70, -38, -24.5), CUT, P)
hy, hz = R(52.3, -32)
cyl(c, "Cable_Entry", "X", XO(160), XO(169), hy, hz, 8, CUT, P)
for k, y in ((1, 20), (2, 72)):
    xs, ys = XO(147), f"(pod_y0 + {y} mm)"
    cyl(c, f"Flange_Boss_{k}", "Z", -7, -4, xs, ys, 10, JOIN, P)
    cyl(c, f"Flange_Insert_Hole_{k}", "Z", -7, -1.1, xs, ys, 4, CUT, P)
    cyl(c, f"Flange_Screw_Hole_{k}", "Z", -1.1, 0, xs, ys, 3.4, CUT, P)
for k, x in ((1, 164), (2, 183)):
    rev(c, f"Cover_Insert_Hole_{k}", "X", XO(x), [R(68, -32), R(59.5, -32), R(59.5, -30), R(68, -30)], CUT, P)
K = "Rear_Cover"
poly(c, K, "X", XO(160.2), XO(187), quad(68, 71, -44, 0))
fillet(c, body(c, K), lambda p: near(p[0][0], 187) and near(p[1][0], 187) and min(p[0][2], p[1][2]) > 48, 3, "Cover_Round")
for k, (a, b_) in ((1, (163.4, 167.7)), (2, (179.3, 183.6))):
    poly(c, f"Support_Rail_{k}", "X", XO(a), XO(b_), quad(10, 68, -24.7, -22.05), JOIN, K)
for k, x in ((1, 164), (2, 183)):
    rev(c, f"Cover_Csk_{k}", "X", XO(x), [R(71, -32), R(68, -32), R(68, -30.3), R(69.35, -30.3), R(71, -28.65)], CUT, K)

# ---------------------------------------------------------------- False_Floor_Platform
c = comp("False_Floor_Platform"); D = "False_Floor_Platform"
a0, a1 = "(mdf_wall_t + deck_gap)", "(box_w - mdf_wall_t - deck_gap)"
b0, b1 = "(mdf_wall_t + deck_gap)", "(box_d - mdf_wall_t - deck_gap)"
box(c, D, a0, a1, b0, b1, ZD(34), "(mdf_bottom_t + elec_bay_h + deck_t)")
LEG = "12 mm"
for k, (p, q) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
    xa, xb = (f"({a1} - {LEG})", a1) if p else (a0, f"({a0} + {LEG})")
    ya, yb_ = (f"({b1} - {LEG})", b1) if q else (b0, f"({b0} + {LEG})")
    box(c, f"Leg_{k+1}", xa, xb, ya, yb_, "mdf_bottom_t", ZD(34), JOIN, D)
box(c, "Center_Pillar", X(66), X(73), YR(108), YR(120), "mdf_bottom_t", ZD(34), JOIN, D)
W = 2.4
ribs = {  # all in component-free corridors
    "Rib_Left_Edge": (a0, f"({a0} + 2.4 mm)", Y(18), YR(142)),
    "Rib_Right_Edge": (f"({a1} - 2.4 mm)", a1, Y(18), YR(142)),
    "Rib_Center_Corridor": (X(68.3), X(70.7), Y(34), YR(141)),
    "Rib_Front_Left": (X(8), X(69.5), Y(34), Y(36.4)),
    "Rib_Rear_Left": (X(8), X(69.5), Y(126.5), Y(128.9)),
    "Rib_Servo_Buck_Corridor": (X(69.5), XR(152), Y(59.6), Y(62)),
    "Rib_Buck_Battery_Corridor": (X(69.5), XR(152), Y(93), Y(95.4)),
    "Rib_Rear_Edge_L": (X(18), X(63), f"({b1} - 2.4 mm)", b1),
    "Rib_Rear_Edge_R": (XR(97), XR(142), f"({b1} - 2.4 mm)", b1),
}
for n, (p, q, r, s) in ribs.items():
    box(c, n, p, q, r, s, ZD(30), ZD(34), JOIN, D)
top = "(mdf_bottom_t + elec_bay_h + deck_t)"
box(c, "Deadbolt_Notch", XC(73.5), XC(86.5), b0, Y(32.5), ZD(34), top, CUT, D)
box(c, "Finger_Lift_Slot", XC(65), XC(95), f"({b1} - 12 mm)", b1, ZD(34), top, CUT, D)
fillet(c, body(c, D), lambda p: vertical(p) and p[0][2] > 33 and p[1][2] > 33 and
       ((near(p[0][1], 32.5) and 73 < p[0][0] < 87) or (near(p[0][1], 141.5) and 64 < p[0][0] < 96)), 3, "Cutout_Rounds")

# ---------------------------------------------------------------- Servo_Deadbolt_Assembly
c = comp("Servo_Deadbolt_Assembly"); SX = 109.1
B = "Servo_Bracket"
box(c, B, XC(89), XC(129.2), Y(38.5), Y(59), Z(4), Z(7))
box(c, "Bracket_Plate", XC(89), XC(129.2), Y(41.7), Y(45.7), Z(7), Z(20), JOIN, B)
for k, (p, q) in ((1, (89, 92)), (2, (126.2, 129.2))):
    box(c, f"Bracket_Side_{k}", XC(p), XC(q), Y(45.7), Y(59), Z(7), Z(16), JOIN, B)
box(c, "Servo_Drop_In_Slot", XC(SX - 11.55), XC(SX + 11.55), Y(41.7), Y(45.7), Z(7), Z(20), CUT, B)
for k, x in ((1, SX - 14), (2, SX + 14)):
    cyl(c, f"Servo_Pilot_{k}", "Y", Y(41.7), Y(45.7), XC(x), Z(13), 1.7, CUT, B)
for k, x in ((1, 94.7), (2, 123.5)):
    cyl(c, f"Floor_Hole_{k}", "Z", Z(4), Z(7), XC(x), Y(52), 3.2, CUT, B)

G = "Guide_Collar"
hb = "(bolt_w/2 + bolt_clear)"
box(c, G, XC(69.5), XC(128), Y(6), Y(9), Z(4), ZD(33.5))
box(c, "Cheek_Left", XC(69.5), XC(76.5), Y(9), Y(30), Z(4), ZD(33.5), JOIN, G)
box(c, "Cheek_Right", XC(83.5), XC(92), Y(9), Y(30), Z(4), ZD(33.5), JOIN, G)
box(c, "Tail_Guide", XC(123), XC(128), Y(9), Y(30), Z(4), Z(27), JOIN, G)
box(c, "Bolt_Bore", XC(69.5), XC(92), f"({Y(22.5)} - {hb})", f"({Y(22.5)} + {hb})", f"({Z(23.5)} - {hb})", f"({Z(23.5)} + {hb})", CUT, G)
box(c, "Tail_Slot", XC(123), XC(128), f"({Y(22.5)} - {hb})", f"({Y(22.5)} + {hb})", f"({Z(23.5)} - {hb})", Z(27), CUT, G)
for k, (x, z) in enumerate(((98, 10), (117, 10), (98, 29), (117, 29))):
    cyl(c, f"Wall_Screw_{k+1}", "Y", Y(6), Y(9), XC(x), Z(z), 3.2, CUT, G)
fillet(c, body(c, G), lambda p: vertical(p) and near(p[0][1], 9) and near(p[0][0], 92), 3, "Collar_Root_R")

V = "Deadbolt_Pin"
hw = "bolt_w/2"
box(c, V, XK(71), XK(129), f"({Y(22.5)} - {hw})", f"({Y(22.5)} + {hw})", f"({Z(23.5)} - {hw})", f"({Z(23.5)} + {hw})")
chamfer(c, body(c, V), lambda p: near(p[0][0], p[1][0]) and p[0][0] < 80, 1, "Bolt_Lead_In")
box(c, "Yoke", XK(93), XK(101), Y(20), Y(25), Z(17.5), Z(29.5), JOIN, V)
box(c, "Yoke_Slot", XK(95.75), XK(98.25), Y(19), Y(26), Z(20.9), Z(26), CUT, V)

# ---------------------------------------------------------------- Lid_Catch_Loop
c = comp("Lid_Catch_Loop"); Q = "Lid_Catch_Loop"
box(c, Q, XC(62), XC(98), Y(8), Y(37), ZL(62), ZL(66))
box(c, "Tongue", XC(77), XC(83), Y(15.5), Y(29.5), Z(15), ZL(62), JOIN, Q)
hl = "(bolt_w/2 + 2*bolt_clear)"
box(c, "Catch_Window", XC(77), XC(83), f"({Y(22.5)} - {hl} - 0.2 mm)", f"({Y(22.5)} + {hl} + 0.2 mm)",
    f"({Z(23.5)} - {hl})", f"({Z(23.5)} + {hl})", CUT, Q)
fillet(c, body(c, Q), lambda p: near(p[0][2], 62) and near(p[1][2], 62) and 76 < p[0][0] < 84 and near(p[0][0], p[1][0]), 5, "Root_Gusset")
for k, (x, y) in enumerate(((66.5, 13), (93.5, 13), (66.5, 32), (93.5, 32))):
    cyl(c, f"Lid_Screw_{k+1}", "Z", ZL(62), ZL(66), XC(x), Y(y), 3.2, CUT, Q)

# ---------------------------------------------------------------- OLED_Front_Bezel
c = comp("OLED_Front_Bezel"); F = "Front_Bezel"
box(c, F, X(20), X(54), -2, 0, Z(8.5), Z(31.5))
fillet(c, body(c, F), lambda p: near(p[0][0], p[1][0]) and near(p[0][2], p[1][2]), 3, "Bezel_Rounds")
box(c, "Sleeve", X(24.2), X(49.8), 0, "(mdf_wall_t - 0.2 mm)", Z(12.7), Z(27.3), JOIN, F)
box(c, "Viewing_Window", X(25.3), X(48.7), -2, "(mdf_wall_t - 0.2 mm)", Z(13.8), Z(26.2), CUT, F)
chamfer(c, body(c, F), lambda p: near(p[0][1], -2) and near(p[1][1], -2) and 25 < p[0][0] < 49 and 13 < p[0][2] < 27, 1.2, "Window_Chamfer")
M = "PCB_Cradle"
box(c, M, X(20.65), X(53.35), Y(6), Y(11.5), Z(4), Z(33))
box(c, "PCB_Slot", X(23.05), X(50.95), Y(6), Y(9.2), Z(5.5), Z(33), CUT, M)
box(c, "Header_Opening", X(24.65), X(49.35), Y(9.2), Y(11.5), Z(5.5), Z(33), CUT, M)

# ---------------------------------------------------------------- Lower_Bay_Cradles
c = comp("Lower_Bay_Cradles"); N = "LiPo_Bay"
box(c, N, XR(74), XR(150), YR(99.5), YR(140.5), Z(4), Z(20))
box(c, "Pack_Pocket", XR(76.5), XR(147.5), YR(102), YR(138), Z(7), Z(20), CUT, N)
for k, x in ((1, 88), (2, 120)):
    box(c, f"Strap_Slot_{k}", XR(x), XR(x + 16), YR(99.5), YR(140.5), Z(5.4), Z(8.4), CUT, N)
box(c, "Lead_Exit", XR(74), XR(76.5), YR(113), YR(127), Z(10), Z(20), CUT, N)
U = "MPU6050_Boss"
box(c, U, XR(72.5), XR(93.5), Y(66), Y(82), Z(4), Z(10))
box(c, "Pin_Tail_Relief", XR(72.5), XR(93.5), Y(66), Y(70), Z(6.5), Z(10), CUT, U)
for k, x in ((1, 75.4), (2, 90.6)):
    cyl(c, f"Pilot_{k}", "Z", Z(5), Z(10), XR(x), Y(79.4), 2.5, CUT, U)
A = "Buck_Tray"
box(c, A, XR(94.4), XR(141.6), Y(62.3), Y(86.7), Z(4), Z(9.5))
box(c, "Buck_Pocket", XR(96.2), XR(139.8), Y(63.7), Y(85.3), Z(7), Z(9.5), CUT, A)
box(c, "Solder_Relief", XR(99.5), XR(136.5), Y(66.5), Y(82.5), Z(5.2), Z(7), CUT, A)
report()
