OUT = "F:/Facultate/AnIII/Robotica/Cypher/cad/exports/views/"
vp = app.activeViewport
P3, V3 = adsk.core.Point3D, adsk.core.Vector3D


def occ_all(): return {o.component.name: o for o in root.allOccurrences}


def show(only=None, hide=()):
    for n, o in occ_all().items():
        o.isLightBulbOn = (only is None or n in only) and n not in hide


def opac(cn, bn, v): body(find(cn), bn).opacity = v


def shot(name, eye, tgt, ext, w=1600, h=1100):
    cam = vp.camera
    cam.isSmoothTransition = False
    cam.cameraType = adsk.core.CameraTypes.OrthographicCameraType
    cam.eye = P3.create(*[v / 10 for v in eye])
    cam.target = P3.create(*[v / 10 for v in tgt])
    cam.upVector = V3.create(0, 0, 1)
    cam.setExtents(ext / 10, ext / 10 * h / w) if ext else None
    vp.camera = cam
    vp.refresh()
    adsk.doEvents()
    print(name, vp.saveAsImageFile(OUT + name, w, h))


ASM = ("Servo_Deadbolt_Assembly", "COTS_SG90_MG90S_Servo")
PODV = ("R307_Side_Pod", "COTS_R307_Fingerprint", "COTS_Active_Buzzer", "COTS_Multi_Button", "COTS_M3_HeatSet_Inserts", "COTS_M3x10_CSK_Screws")
light, steel = des.appearances.itemByName("Cy_JST_White"), des.appearances.itemByName("Steel - Satin")
sh, rc, r3 = body(find("R307_Side_Pod"), "Pod_Shell"), body(find("R307_Side_Pod"), "Rear_Cover"), body(find("COTS_R307_Fingerprint"), "R307_Body")
keep = [(b, b.appearance) for b in (sh, rc, r3)]
grid = app.userInterface.commandDefinitions.itemById("ViewLayoutGridCommand")
try:
    for c_ in des.allComponents:
        c_.isJointsFolderLightBulbOn = False
        c_.isOriginFolderLightBulbOn = False
    show()
    shot("kt29_1_exterior.png", (620, -380, 240), (112, 72, 34), 350)
    show(hide=("KT29_Lid", "Lid_Catch_Loop"))
    # deck plate hidden; its real pillar + legs (cut from the deck body below the ribs) stay visible
    tb = adsk.fusion.TemporaryBRepManager.get()
    leg = tb.copy(body(find("False_Floor_Platform"), "False_Floor_Platform"))
    zt = val("mdf_bottom_t + elec_bay_h") - 0.45
    blk = tb.createBox(adsk.core.OrientedBoundingBox3D.create(P3.create(9, 9, zt / 2), V3.create(1, 0, 0), V3.create(0, 1, 0), 40, 40, zt))
    tb.booleanOperation(leg, blk, adsk.fusion.BooleanTypes.IntersectionBooleanType)
    find("False_Floor_Platform")
    occ_all()["False_Floor_Platform"].isLightBulbOn = False
    cg = root.customGraphicsGroups.add()
    cg.addBRepBody(leg).color = adsk.fusion.CustomGraphicsSolidColorEffect.create(adsk.core.Color.create(250, 120, 200, 255))
    shot("kt29_2_lower_bay.png", (150, -190, 640), (100, 84, 20), 290)
    cg.deleteMe()
    show(only=ASM + ("Guide_Collar", "Deadbolt_Pin", "Endstop_Cradle", "Lid_Catch_Loop", "COTS_Makerbot_Endstop", "SG90_Body", "Servo_Horn"))
    opac("Guide_Collar", "Guide_Collar", 0.25)
    shot("kt29_3_catch_endstop.png", (-150, -90, 90), (84, 30, 22), 90)
    opac("Guide_Collar", "Guide_Collar", 1.0)
    show(only=PODV)
    sh.appearance = rc.appearance = light
    r3.appearance = steel
    sh.opacity = 0.3
    rc.isLightBulbOn = False
    shot("kt29_4_side_pod_internals.png", (520, 210, 60), (188, 54, 20), 125)
finally:
    rc.isLightBulbOn = True
    for b, a in keep:
        b.appearance = a
    for cn, bn in (("R307_Side_Pod", "Pod_Shell"), ("Guide_Collar", "Guide_Collar"), ("False_Floor_Platform", "False_Floor_Platform")):
        opac(cn, bn, 1.0)
    show()
