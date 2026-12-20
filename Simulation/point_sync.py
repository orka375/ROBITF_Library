"""RoboDK Cartesian target synchronizer for TwinCAT FB_PointManager.

BRF, WRF and CRF are supported. Refuses to overwrite unsupported frames,
foreign station targets or externally edited PLC files.
"""
from __future__ import annotations

import argparse
import hashlib
import logging
import re
from pathlib import Path
from dataclasses import replace

from point_store import Point, atomic_write, read, validate
from plc_pose import plc_pose_to_mat, mat_to_plc_pose
from frame_ads import named_frame, frame_name

LOG = logging.getLogger("point_sync")
PREFIX = "PM_"
TARGET_RE = re.compile(r"^PM_(\d{2})_(.+)$")


def target_name(point: Point) -> str:
    return f"{PREFIX}{point.id:02d}_{point.name}"


def parse_target_name(name: str):
    match = TARGET_RE.fullmatch(name)
    if match is None:
        return None
    return int(match.group(1)), match.group(2)


class PointSync:
    def __init__(self, api, robot, point_file: Path, *, managed_frame=None):
        from robodk.robolink import ITEM_TYPE_FRAME
        self.api = api
        self.robot = robot
        self.point_file = Path(point_file)
        self.managed_frame = managed_frame
        self.item_type_frame = ITEM_TYPE_FRAME
        self.snapshot = None  # exact source bytes, used for optimistic concurrency

    def frame(self, create=False):
        """Parent managed targets at station level; no PM_BRF is created."""
        return self.robot.Parent()

    def parent_for(self, ref):
        if ref == 0:
            return self.frame()
        return named_frame(self.api, frame_name(self.robot, ref))

    def target_ref(self, item):
        if item.Parent().item == self.frame().item:
            return 0
        for ref in (1, 3):
            if item.Parent().Name() == frame_name(self.robot, ref):
                if item.Parent().item == self.parent_for(ref).item:
                    return ref
        raise ValueError("Managed target has unsupported parent: " + item.Name())

    def _target_prefix(self):
        # Avoid collisions when UR and Meca share the same station.
        return f"PM_{self.robot.Name()}_"

    def targets(self):
        from robodk.robolink import ITEM_TYPE_TARGET
        parent = self.frame()
        found = {}
        for item in self.api.ItemList(ITEM_TYPE_TARGET):
            prefix = self._target_prefix()
            if not item.Name().startswith(prefix):
                continue
            parsed = parse_target_name(item.Name()[len(prefix):])
            if parsed is None:
                LOG.warning("Ignoring unmanaged target %s", item.Name())
                continue
            self.target_ref(item)
            pid, name = parsed
            if pid in found:
                raise ValueError(f"Duplicate managed RoboDK target ID {pid}")
            found[pid] = (name, item)
        return found

    def import_file(self):
        """Upsert file targets; reject destructive import if station has extras."""
        from robodk.robolink import ITEM_TYPE_TARGET
        points = read(self.point_file)
        if any(p.ref_frame not in (0, 1, 3) for p in points):
            raise ValueError("TRF is not supported for absolute targets")
        for p in points:
            self.parent_for(p.ref_frame)
        frame = self.frame(create=True)
        existing = self.targets()
        extra = sorted(set(existing) - {p.id for p in points})
        if extra:
            raise RuntimeError(f"RoboDK has extra managed point IDs {extra}; export or delete explicitly")
        # Managed station-level targets are scoped by robot name; no PM_BRF.
        from robodk.robolink import ITEM_TYPE_TARGET
        frame_items = [item for item in self.api.ItemList(ITEM_TYPE_TARGET)
                       if item.Parent().item == frame.item]
        claimed = {item.item for _, item in existing.values()}
        for point in points:
            frame = self.parent_for(point.ref_frame)
            hit = existing.get(point.id)
            if hit is not None:
                item = hit[1]
            else:
                matching = [item for item in frame_items
                            if item.Name() == self._target_prefix() + target_name(point)
                            and item.item not in claimed]
                if len(matching) > 1:
                    raise ValueError(f"Ambiguous RoboDK targets for {point.name!r}")
                item = matching[0] if matching else self.api.AddTarget(
                    self._target_prefix() + target_name(point), frame, self.robot)
                claimed.add(item.item)
            item.setName(self._target_prefix() + target_name(point))
            item.setAsCartesianTarget()
            item.setParentStatic(frame)
            origin = self.robot.PoseAbs() if point.ref_frame == 0 else frame.PoseAbs()
            item.setPoseAbs(origin * plc_pose_to_mat(point.pose))
            LOG.info("Imported [%02d] %s", point.id, point.name)
        self.snapshot = self.point_file.read_bytes()
        return points

    def scan(self) -> list[Point]:
        # Preserve PLC-taught IK references for existing point identities.
        original = {p.id: p for p in read(self.point_file)} if self.point_file.exists() else {}
        points = []
        for pid, (name, target) in self.targets().items():
            if not target.isJointTarget():
                from robodk.robomath import invH
                ref = self.target_ref(target)
                origin = self.robot.PoseAbs() if ref == 0 else target.Parent().PoseAbs()
                pose = tuple(float(v) for v in mat_to_plc_pose(
                    invH(origin) * target.PoseAbs()))
            else:
                raise ValueError(f"Target {target.Name()} is a joint target; Cartesian export required")
            old = original.get(pid)
            # Coordinate conversion may introduce tiny roundoff. Preserve measured
            # pairs only for the same identity/frame and unchanged Cartesian pose.
            same_pair = (old is not None and old.name == name and old.ref_frame == ref
                         and all(abs(a - b) <= 1e-9 for a, b in zip(old.pose, pose)))
            joints = old.joints if same_pair else None
            mode = old.joint_mode if same_pair else 0
            points.append(Point(pid, name, ref, pose, joints=joints, joint_mode=mode))
        validate(points)
        return sorted(points, key=lambda p: p.id)

    def preview(self):
        actual = {p.id: p for p in self.scan()}
        original = {p.id: p for p in read(self.point_file)} if self.point_file.exists() else {}
        for pid in sorted(set(actual) | set(original)):
            old, new = original.get(pid), actual.get(pid)
            if old is None:
                status = "ADDED"
            elif new is None:
                status = "DELETED"
            elif old.name != new.name or old.ref_frame != new.ref_frame or any(
                abs(a - b) > 1e-5 for a, b in zip(old.pose, new.pose)
            ):
                status = "MODIFIED"
            else:
                status = "UNCHANGED"
            LOG.info("%-10s id=%02d %s", status, pid, new.name if new else old.name)
        return actual, original

    def export(self, *, confirm=False, drop_joint_references=False):
        """Export ONLY with explicit confirmation and unchanged source file."""
        if not confirm:
            raise PermissionError("Export requires explicit --confirm; use preview first")
        points = self.scan()
        if not points:
            raise RuntimeError("Refusing to overwrite PointManager with an empty station")
        if self.point_file.exists():
            if self.snapshot is None:
                raise RuntimeError("Import from the current PointManager file first")
            if self.point_file.read_bytes() != self.snapshot:
                raise RuntimeError("PointManager file changed since import; refusing overwrite")
        original = read(self.point_file) if self.point_file.exists() else []
        if drop_joint_references:
            points = [replace(p, joints=None, joint_mode=0) for p in points]
        backup = atomic_write(self.point_file, points, expected_bytes=self.snapshot)
        self.snapshot = self.point_file.read_bytes()
        LOG.info("Exported %d points to %s (backup=%s)", len(points), self.point_file, backup)
        return backup


def main():
    parser = argparse.ArgumentParser(description="RoboDK / TwinCAT PointManager manual sync")
    parser.add_argument("action", choices=("import", "preview", "export"))
    parser.add_argument("--file", required=True, type=Path, help="PLC saved points .txt")
    parser.add_argument("--robot", default="UR5e")
    parser.add_argument("--frame", default=None,
                        help="Deprecated; robot's native base is always used")
    parser.add_argument("--confirm", action="store_true", help="Required for export")
    parser.add_argument("--drop-joint-references", action="store_true",
                        help="Explicitly migrate V1 joint-reference CSV to V2; original backed up")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-7s | %(message)s")
    from robodk.robolink import Robolink, ITEM_TYPE_ROBOT
    api = Robolink()
    robot = api.Item(args.robot, ITEM_TYPE_ROBOT)
    if not robot.Valid():
        parser.error(f"RoboDK robot {args.robot!r} not found")
    sync = PointSync(api, robot, args.file, managed_frame=args.frame)
    if args.action == "import":
        sync.import_file()
    elif args.action == "preview":
        sync.preview()
    else:
        # Export in a standalone process has no snapshot; load current file
        # for conflict detection only, without modifying RoboDK targets.
        if args.file.exists():
            sync.snapshot = args.file.read_bytes()
        sync.preview()
        sync.export(confirm=args.confirm, drop_joint_references=args.drop_joint_references)


if __name__ == "__main__":
    main()
