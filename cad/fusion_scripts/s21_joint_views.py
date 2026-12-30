# renders of the articulated assembly; the live pose is reverted afterwards. Needs cyp_lib, s4_check, s16 (VIEWS=[]), s19
FREE_ = 18.06
try:
    for c_ in des.allComponents:
        c_.isJointsFolderLightBulbOn = False
        c_.isOriginFolderLightBulbOn = False
    vp.visualStyle = VS.ShadedWithVisibleEdgesOnlyVisualStyle
    if 45 in JV:
        show(); drive(lid=45, horn=35); drive(lever=FREE_)
        shot("kt30_joint_lid_open_45.png", (100, 118, 88), (-0.8, -1, 0.42), 425)
    if 180 in JV:
        show(); drive(lid=180, horn=35); drive(lever=FREE_)
        shot("kt30_joint_lid_open_180.png", (105, 205, 35), (-0.75, -0.5, 0.75), 470)
    if 1 in JV:
        show(only=("Servo_Deadbolt_Assembly", "Guide_Collar", "Deadbolt_Pin", "Lid_Catch_Loop"))
        drive(lid=7, horn=35)
        shot("kt30_funnel_closeup.png", (100, 21, 37), (0.12, 1, 0.42), 62)
finally:
    vp.visualStyle = vs0
    show()
    if des.snapshots.hasPendingSnapshot:
        des.snapshots.revertPendingSnapshot()
    print("pose after revert", state())
