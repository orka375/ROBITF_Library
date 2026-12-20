"""Robot-independent PLC Cartesian convention and RoboDK boundary conversion.

PLC ST_Pose: XYZ in mm, roll/pitch/yaw in radians, right-handed axes,
active intrinsic XYZ (equivalently fixed-axis ZYX): R=Rz(yaw)*Ry(pitch)*Rx(roll).
UR axis-angle/rotation vectors are NOT PLC roll/pitch/yaw.
"""
import math


def plc_pose_to_mat(pose):
    """PLC (x,y,z,roll,pitch,yaw) -> RoboDK homogeneous pose."""
    from robodk.robomath import transl, rotx, roty, rotz
    x, y, z, roll, pitch, yaw = pose
    return transl(x, y, z) * rotz(yaw) * roty(pitch) * rotx(roll)


def mat_to_plc_pose(matrix):
    """RoboDK homogeneous pose -> PLC XYZ + ZYX roll/pitch/yaw (radians).

    Euler angles are not unique. At pitch = +/-pi/2 choose roll = 0.
    """
    x, y, z = (float(matrix[i, 3]) for i in range(3))
    sin_pitch = max(-1.0, min(1.0, -float(matrix[2, 0])))
    pitch = math.asin(sin_pitch)
    if abs(math.cos(pitch)) > 1e-9:
        roll = math.atan2(matrix[2, 1], matrix[2, 2])
        yaw = math.atan2(matrix[1, 0], matrix[0, 0])
    else:
        roll = 0.0
        yaw = math.atan2(-matrix[0, 1], matrix[1, 1])
    return (x, y, z, roll, pitch, yaw)
