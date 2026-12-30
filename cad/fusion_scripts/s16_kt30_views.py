# KT30 renders. VIEWS = list of view numbers to make. Needs cyp_lib + s4_check. Leaves the display as found.
OUT = "F:/Facultate/AnIII/Robotica/Cypher/cad/exports/views/"
vp = app.activeViewport
VIEWS = globals().get("VIEWS", [1, 2, 3, 4])
VS = adsk.core.VisualStyles


def occ_all(): return {o.component.name: o for o in root.allOccurrences}


def show(only=None, hide=()):
    for n, o in occ_all().items():
        o.isLightBulbOn = (only is None or n in only) and n not in hide


def shot(name, tgt, d, ext, w=1600, h=1100, dist=700):
    k = dist / math.sqrt(sum(v * v for v in d))
    cam = vp.camera
    cam.isSmoothTransition = False
    cam.cameraType = adsk.core.CameraTypes.OrthographicCameraType
    cam.eye = P3.create(*[(t + v * k) / 10 for t, v in zip(tgt, d)])
    cam.target = P3.create(*[t / 10 for t in tgt])
    cam.upVector = V3.create(0, 0, 1)
    cam.setExtents(ext / 10, ext / 10 * h / w)
    vp.camera = cam
    vp.refresh()
    adsk.doEvents()
    print(name, vp.saveAsImageFile(OUT + name, w, h))


def ghost(cg, t, rgb):
    cg.addBRepBody(t).color = adsk.fusion.CustomGraphicsSolidColorEffect.create(adsk.core.Color.create(*rgb, 255))


def block(x0, x1, y0, y1, z0, z1):   # cm
    return tb.createBox(adsk.core.OrientedBoundingBox3D.create(P3.create((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2),
                        V3.create(1, 0, 0), V3.create(0, 1, 0), x1 - x0, y1 - y0, z1 - z0))


vs0 = vp.visualStyle
collar = body(find("Guide_Collar"), "Guide_Collar")

try:
    for c_ in des.allComponents:
        c_.isJointsFolderLightBulbOn = False
        c_.isOriginFolderLightBulbOn = False
    vp.visualStyle = VS.ShadedWithVisibleEdgesOnlyVisualStyle
    if 1 in VIEWS:
        show()
        shot("kt30_1_exterior.png", (116, 90, 34), (0.78, -0.72, 0.34), 330)
    if 2 in VIEWS:
        show(hide=("KT30_Lid", "Lid_Catch_Loop", "False_Floor_Platform"))
        L = bodies()
        leg = tb.copy([x for x in L if x[1] == "False_Floor_Platform"][0][2])
        zt = val("mdf_bottom_t + elec_bay_h") - 0.45      # below the ribs: only the legs + centre pillar remain
        tb.booleanOperation(leg, block(-5, 25, -5, 25, -1, zt), BT.IntersectionBooleanType)
        cg = root.customGraphicsGroups.add()
        ghost(cg, leg, (250, 120, 200))
        shot("kt30_2_lower_bay.png", (114, 100, 20), (0.1, -0.42, 1), 345)
        cg.deleteMe()
    if 3 in VIEWS:      # section through flange screw 1, looking rearwards
        L = bodies()
        yc = val("pod_y0 + 20 mm")
        show(only=())
        cg = root.customGraphicsGroups.add()
        for cn, bn, t, _ in L:
            rgb = {"KT30_Base": (150, 105, 60), "Pod_Shell": (45, 52, 66), "R307_Body": (35, 95, 60)}.get(bn)
            rgb = rgb or ((205, 165, 70) if "HeatSet" in cn else (205, 210, 215) if "Screws" in cn else None)
            if rgb:
                u = tb.copy(t)
                tb.booleanOperation(u, block(-5, 30, yc, 30, -5, 15), BT.IntersectionBooleanType)
                if u.faces.count:
                    ghost(cg, u, rgb)
        shot("kt30_3_pod_chamfer_fit.png", (200, yc * 10, 5.5), (-0.10, -1, 0), 52)
        cg.deleteMe()
    if 4 in VIEWS:
        show(only=("Servo_Deadbolt_Assembly", "Guide_Collar", "Deadbolt_Pin", "Endstop_Cradle", "Lid_Catch_Loop", "COTS_Makerbot_Endstop"))
        collar.opacity = 0.12
        shot("kt30_4_endstop_closed.png", (92, 34, 26), (-1, -0.5, 0.2), 58)
finally:
    collar.opacity = 1.0
    vp.visualStyle = vs0
    show()
