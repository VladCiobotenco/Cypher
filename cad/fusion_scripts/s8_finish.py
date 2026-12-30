# wire groove for the button leads, appearances, final locked snapshot
c = find("R307_Side_Pod")
if not c.features.extrudeFeatures.itemByName("Button_Wire_Groove"):
    def PX(x): return f"(box_w + ({x - 180:.4f} mm))"
    poly(c, "Button_Wire_Groove", "X", PX(188.5), PX(193.5), [R(4, -27.5), R(43, -27.5), R(43, -24.8), R(4, -24.8)], CUT, "Pod_Shell")


def colour(name, rgb):
    a = des.appearances.itemByName(name)
    if not a:
        a = des.appearances.addByCopy(des.appearances.itemByName("Cy_COTS_LiPo"), name)
        for p in a.appearanceProperties:
            if p.objectType == adsk.core.ColorProperty.classType() and not p.isReadOnly and p.name == "Color":
                p.value = adsk.core.Color.create(*rgb, 255)
    return a


ap = des.appearances
c1 = find("COTS_Makerbot_Endstop")
for b in c1.bRepBodies:
    b.appearance = colour("Cy_Endstop_PCB", (200, 30, 35)) if b.name == "PCB" else ap.itemByName("Steel - Satin") \
        if b.name.startswith(("Lever", "Terminal")) else colour("Cy_JST_White", (235, 230, 215)) if b.name.startswith("JST") else colour("Cy_Black", (28, 28, 30))
find("Endstop_Cradle").bRepBodies.item(0).appearance = colour("Cy_Cradle", (40, 165, 170))
body(find("R307_Side_Pod"), "Button_Cap").appearance = colour("Cy_Cap", (245, 170, 30))
for cn, k in (("COTS_Active_Buzzer", (90, 60, 200)), ("COTS_Multi_Button", (60, 160, 230))):
    for b in find(cn).bRepBodies:
        b.appearance = ap.itemByName("Steel - Satin") if b.name.startswith(("Pin", "Terminal")) else colour("Cy_" + cn, k)
c1 = ap.itemByName("Cy_KT28")
if c1:
    c1.name = "Cy_KT29"
des.computeAll()
