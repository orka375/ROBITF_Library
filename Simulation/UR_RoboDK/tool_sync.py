"""Manual CSV <-> RoboDK tool name/TCP synchronization.

Only managed tool items directly under the requested robot are written.
TCP is XYZ millimetres and ZYX RPY radians, matching PLC ST_Pose.
Station tool geometry is not replaced or recreated when a match exists.
"""
import argparse
import logging
import re
from pathlib import Path

from tool_store import Tool, read, atomic_write, validate
from plc_pose import plc_pose_to_mat, mat_to_plc_pose

LOG = logging.getLogger("tool_sync")
MANAGED = re.compile(r"^TM_(\d{2})_(.+)$")


def managed_name(tool):
    return f"TM_{tool.id:02d}_{tool.name}"


def parse_name(name):
    m = MANAGED.fullmatch(name)
    return (int(m.group(1)), m.group(2)) if m else None


class ToolSync:
    def __init__(self, api, robot, file):
        self.api, self.robot, self.file = api, robot, Path(file)

    def items(self):
        from robodk.robolink import ITEM_TYPE_TOOL
        return [item for item in self.api.ItemList(ITEM_TYPE_TOOL)
                if item.Parent().item == self.robot.item]

    def scan(self):
        items = {}
        for item in self.items():
            parsed = parse_name(item.Name())
            if parsed:
                tid, name = parsed
                if tid in items:
                    raise ValueError(f"Duplicate RoboDK tool ID {tid}")
                # RoboDK Euler angles are degrees; PLC ST_Pose angles are radians.
                items[tid] = Tool(tid, name, mat_to_plc_pose(item.PoseTool()))
        values = sorted(items.values(), key=lambda t: t.id)
        validate(values)
        return values

    def preview(self):
        current = {tool.id: tool for tool in self.scan()}
        saved = {tool.id: tool for tool in read(self.file)} if self.file.exists() else {}
        for tid in sorted(current.keys() | saved.keys()):
            a, b = saved.get(tid), current.get(tid)
            if a is None:
                status = "ADDED"
            elif b is None:
                status = "DELETED"
            elif a.name != b.name or any(abs(x-y) > 1e-7 for x, y in zip(a.tcp, b.tcp)):
                status = "MODIFIED"
            else:
                status = "UNCHANGED"
            LOG.info("%-9s id=%02d %s", status, tid, b.name if b else a.name)
        return current, saved

    def import_file(self):
        wanted = read(self.file)
        managed = {}
        plain = {}
        for item in self.items():
            parsed = parse_name(item.Name())
            if parsed:
                tid, _ = parsed
                if tid in managed:
                    raise ValueError(f"Duplicate managed tool ID {tid}")
                managed[tid] = item
            else:
                plain.setdefault(item.Name(), []).append(item)
        extras = sorted(set(managed) - {t.id for t in wanted})
        if extras:
            raise RuntimeError(f"RoboDK has extra managed tool IDs {extras}; not deleting tools")
        # Preflight: never arbitrarily select from ambiguous existing tools.
        for tool in wanted:
            if tool.id not in managed and len(plain.get(tool.name, [])) > 1:
                raise ValueError(f"Multiple existing RoboDK tools named {tool.name!r}")
        used = {item.item for item in managed.values()}
        for tool in wanted:
            item = managed.get(tool.id)
            if item is None:
                matches = [i for i in plain.get(tool.name, []) if i.item not in used]
                item = matches[0] if matches else self.robot.AddTool(
                    plc_pose_to_mat(tool.tcp),
                    managed_name(tool))
            used.add(item.item)
            item.setName(managed_name(tool))
            item.setPoseTool(plc_pose_to_mat(tool.tcp))
            LOG.info("Updated tool [%02d] %s TCP=%s", tool.id, tool.name, tool.tcp)

    def export(self, confirm=False):
        if not confirm:
            raise PermissionError("Export requires --confirm")
        current, old = self.preview()
        if not current:
            raise RuntimeError("Refusing to overwrite tool file with empty RoboDK tool set")
        snapshot = self.file.read_bytes() if self.file.exists() else None
        if self.file.exists() and set(old) - set(current):
            raise RuntimeError("RoboDK is missing managed tools; refusing destructive export")
        backup = atomic_write(self.file, list(current.values()), expected_bytes=snapshot)
        LOG.info("Exported %d tool records to %s (backup=%s)",
                 len(current), self.file, backup)


def main():
    p = argparse.ArgumentParser(description="RoboDK tool TCP/name sync (manual file workflow)")
    p.add_argument("action", choices=["import", "preview", "export"])
    p.add_argument("--file", required=True, type=Path)
    p.add_argument("--robot", default="UR5e")
    p.add_argument("--confirm", action="store_true")
    args = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)-7s | %(message)s")
    from robodk.robolink import Robolink, ITEM_TYPE_ROBOT
    api = Robolink()
    robot = api.Item(args.robot, ITEM_TYPE_ROBOT)
    if not robot.Valid():
        p.error(f"Robot {args.robot!r} not found")
    sync = ToolSync(api, robot, args.file)
    if args.action == "import":
        sync.import_file()
    elif args.action == "preview":
        sync.preview()
    else:
        sync.export(confirm=args.confirm)


if __name__ == "__main__":
    main()
