"""Shared simulated tool item for each robot's PLC-controlled TCP."""


def get_sim_tool(api, robot):
    from robodk.robolink import ITEM_TYPE_TOOL

    tools = [tool for tool in api.ItemList(ITEM_TYPE_TOOL)
             if tool.Name() == "PLC_GenericTool"
             and tool.Parent().item == robot.item]
    if len(tools) > 1:
        raise RuntimeError("Multiple PLC_GenericTool items attached to the same robot")
    return tools[0] if tools else robot.AddTool(robot.PoseTool(), "PLC_GenericTool")


def apply_sim_tcp(robot, tool, pose):
    """Apply a PLC TCP command; an identity TCP is the PLC's tool-off command."""
    at_flange = all(abs(pose[row, col] - (1 if row == col else 0)) < 1e-12
                    for row in range(4) for col in range(4))
    tool.setPoseTool(pose)
    tool.setVisible(not at_flange)
    # A matrix selects a standalone flange TCP instead of the simulated tool item.
    robot.setPoseTool(pose if at_flange else tool)
