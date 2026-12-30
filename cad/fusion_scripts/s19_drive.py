# drive helpers for all five joints (values in deg / mm)
import math
J = {j.name: j for c_ in des.allComponents for j in c_.asBuiltJoints}


def drive(lid=None, horn=None, btn=None, lever=None):
    for n, v in (("Lid_Hinge_Revolute", lid), ("Servo_Horn_Revolute", horn), ("Endstop_Lever_Revolute", lever)):
        if v is not None:
            J[n].jointMotion.rotationValue = math.radians(v)
    if btn is not None:
        J["Button_Cap_Slider"].jointMotion.slideValue = btn / 10


def state():
    d = {n: round(math.degrees(J[n].jointMotion.rotationValue), 3) for n in ("Lid_Hinge_Revolute", "Servo_Horn_Revolute", "Endstop_Lever_Revolute")}
    d.update({n: round(J[n].jointMotion.slideValue * 10, 3) for n in ("Deadbolt_Slider", "Button_Cap_Slider")})
    return d
