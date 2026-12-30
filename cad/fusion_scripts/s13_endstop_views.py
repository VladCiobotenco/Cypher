# close-ups of the endstop: lid closed (model state) and lid open 10 deg (lid parts, lever, bolt as posed graphics)
# needs cyp_lib, s4_check (lid_matrix, lever_at) and the helpers of s9_views (show, shot, opac)
OPEN = 10
LOCAL = ("Servo_Deadbolt_Assembly", "Guide_Collar", "Deadbolt_Pin", "Endstop_Cradle", "Lid_Catch_Loop", "COTS_Makerbot_Endstop")


def ghost(cg, t, rgb):
    cg.addBRepBody(t).color = adsk.fusion.CustomGraphicsSolidColorEffect.create(adsk.core.Color.create(*rgb, 255))


def aim(tgt, d, dist=200):
    k = dist / math.sqrt(sum(v * v for v in d))
    return tuple(t + v * k for t, v in zip(tgt, d)), tgt


def closeups(closed=((86, 33, 25), (-1, -0.42, 0.16), 36), opened=((84, 27, 37), (-1, -0.42, 0.16), 76), tag=""):
    base = root.occurrences.itemByName("KT29_Base:1")
    base_vis = base.isLightBulbOn
    lever = body(find("COTS_Makerbot_Endstop"), "Lever")
    try:
        show(only=LOCAL)
        opac("Guide_Collar", "Guide_Collar", 0.12)
        shot(f"kt29_endstop_closed{tag}.png", *aim(*closed[:2]), closed[2])
        L = bodies()
        for n in ("Lid_Catch_Loop", "Deadbolt_Pin"):
            occ_all()[n].isLightBulbOn = False
        lever.isLightBulbOn = False
        cg = root.customGraphicsGroups.add()
        try:
            q = tb.copy([x for x in L if x[1] == "Lid_Catch_Loop"][0][2])
            tb.transform(q, lid_matrix(OPEN))
            ghost(cg, q, (48, 6, 18))
            ghost(cg, lever_at(L, FREE), (95, 98, 102))
            p = tb.copy([x for x in L if x[1] == "Deadbolt_Pin"][0][2])   # unlocked position (+35 deg)
            m = adsk.core.Matrix3D.create()
            m.translation = V3.create(0.6596 - item("Deadbolt_Slider").jointMotion.slideValue, 0, 0)
            tb.transform(p, m)
            ghost(cg, p, (120, 88, 8))
            shot(f"kt29_endstop_open{tag}.png", *aim(*opened[:2]), opened[2])
        finally:
            cg.deleteMe()
    finally:
        lever.isLightBulbOn = True
        opac("Guide_Collar", "Guide_Collar", 1.0)
        show()
        base.isLightBulbOn = base_vis
