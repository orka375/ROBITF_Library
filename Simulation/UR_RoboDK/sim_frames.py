"""RoboDK simulation uses each robot's intrinsic base reference frame.

No PM_BRF, UR_SIM or MECA_SIM frame items are required. The robot item
itself defines the base coordinate system for PLC BRF targets.
"""
import logging

LOG = logging.getLogger("ur_robodk")


def configure_robot_frame(rdk, robot, frame_name=None):
    """Select the robot's native base and remove obsolete empty PM_BRF frames.

    A named RoboDK reference object is NOT the robot base. The 4x4 identity
    passed to setPoseFrame is robot-base-relative; it works even when the robot
    is installed at an offset in the RoboDK station.
    """
    from robodk.robomath import eye
    from robodk.robolink import ITEM_TYPE_FRAME

    robot.setPoseFrame(eye(4))
    for frame in rdk.ItemList(ITEM_TYPE_FRAME):
        name = frame.Name()
        if name not in ("PM_BRF", "UR_SIM", "MECA_SIM"):
            continue
        # Keep frames containing any station objects to avoid deleting data.
        if frame.Childs():
            LOG.warning("FRAME | Keeping %s: contains child items", name)
            continue
        frame.Delete()
        LOG.info("FRAME | Removed obsolete empty frame %s", name)
    LOG.info("FRAME | %s uses native robot base (identity)", robot.Name())
    return robot
