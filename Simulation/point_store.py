"""Strict reader/writer for the existing TwinCAT FB_PointManager semicolon CSV."""
from __future__ import annotations
import csv
import io
import math
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

HEADER_V1 = ("id", "name", "pose_kind", "ref_frame", "x", "y", "z", "rx", "ry", "rz", "unit_version")
HEADER_LEGACY = HEADER_V1[:-1]
HEADER_V2 = HEADER_V1 + ('joints_valid', 'j1', 'j2', 'j3', 'j4', 'j5', 'j6')
HEADER = HEADER_V2 + ('joint_mode',)
LIMIT = 10


@dataclass(frozen=True)
class Point:
    id: int
    name: str
    ref_frame: int
    pose: tuple[float, float, float, float, float, float]
    pose_kind: str = "POSE_3D"
    joints: tuple[float, float, float, float, float, float] | None = None

    joint_mode: int = 0

    def validate(self):
        if not 1 <= self.id <= LIMIT:
            raise ValueError(f"Point ID must be 1..{LIMIT}: {self.id}")
        if not self.name or len(self.name) > 80 or any(c in self.name for c in (';', '"', '\r', '\n', ',')):
            raise ValueError(f"Invalid point name: {self.name!r}")
        if self.pose_kind != "POSE_3D":
            raise ValueError(f"Unsupported point kind: {self.pose_kind}")
        if self.ref_frame not in (0, 1, 3):
            raise ValueError(f"Unsupported reference frame number: {self.ref_frame}")
        if len(self.pose) != 6 or not all(math.isfinite(x) for x in self.pose):
            raise ValueError(f"Non-finite/invalid pose for {self.name}")
        if type(self.joint_mode) is not int or self.joint_mode not in (0, 1, 2):
            raise ValueError(f"Unknown joint mode for {self.name}: {self.joint_mode}")
        if self.joint_mode != 0 and self.joints is None:
            raise ValueError(f"Joint mode requires valid joint data for {self.name}")
        if self.joints is not None and (len(self.joints) != 6 or not all(math.isfinite(x) for x in self.joints)):
            raise ValueError(f"Invalid joint reference for {self.name}")


def validate(points):
    if len(points) > LIMIT:
        raise ValueError(f"PointManager limit is {LIMIT} points")
    ids, names = set(), set()
    for point in points:
        point.validate()
        if point.id in ids or point.name in names:
            raise ValueError(f"Duplicate point ID/name: {point.id} {point.name}")
        ids.add(point.id)
        names.add(point.name)


def loads(content: str) -> list[Point]:
    reader = csv.reader(io.StringIO(content, newline=""), delimiter=";", strict=True)
    rows = list(reader)
    if not rows:
        raise ValueError("Empty PointManager file")
    header = tuple("ref_frame" if i == 3 and name == "frame_id" else name
                   for i, name in enumerate(rows[0]))
    if header not in (HEADER_LEGACY, HEADER_V1, HEADER_V2, HEADER):
        raise ValueError("PointManager CSV header mismatch")
    new_format = header in (HEADER_V2, HEADER)
    with_mode = header == HEADER
    legacy = header == HEADER_LEGACY
    points = []
    for line, row in enumerate(rows[1:], 2):
        if len(row) != len(header):
            raise ValueError(f"Line {line}: expected {len(header)} fields")
        try:
            pid, name, kind, frame, *tail = row
            values = list(map(float, tail[:6]))
            version = None if legacy else tail[6]
            if legacy:
                values[:3] = [v * 1000 for v in values[:3]]
            joints = None
            mode = 0
            if new_format:
                if version != ("mm_rad_v3" if with_mode else "mm_rad_v2") or tail[7] not in ("0", "1"):
                    raise ValueError("Invalid joint reference schema")
                parsed = tuple(map(float, tail[8:14]))
                if not all(math.isfinite(x) for x in parsed):
                    raise ValueError("Invalid joint reference")
                if tail[7] == "1":
                    joints = parsed
                if with_mode:
                    if tail[14] not in ("0", "1", "2"):
                        raise ValueError("Unknown joint_mode; expected 0, 1 or 2")
                    mode = int(tail[14])
            elif not legacy and version != "mm_rad_v1":
                raise ValueError(f"unsupported unit_version {version}")
            points.append(Point(int(pid), name, int(frame), tuple(map(float, values)), kind, joints, mode))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Line {line}: {exc}") from exc
    validate(points)
    return points


def dumps(points: list[Point], *, schema: str = "mm_rad_v3") -> str:
    validate(points)
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, delimiter=";", lineterminator="\r\n", quoting=csv.QUOTE_MINIMAL)
    if schema not in ("mm_rad_v1", "mm_rad_v3"):
        raise ValueError(f"Unsupported export schema: {schema}")
    extended = schema == "mm_rad_v3"
    writer.writerow(HEADER if extended else HEADER_V1)
    for p in sorted(points, key=lambda p: p.id):
        if not extended and (p.joints is not None or p.joint_mode != 0):
            raise ValueError("V2 PointManager cannot store taught joint references; explicit migration required")
        row = (p.id, p.name, p.pose_kind, p.ref_frame,
               *(format(x, ".17g") for x in p.pose), schema)
        if extended:
            row += (int(p.joints is not None),
                    *(format(x, ".17g") for x in (p.joints or (0.0,) * 6)), p.joint_mode)
        writer.writerow(row)
    return stream.getvalue()


def read(path: Path) -> list[Point]:
    return loads(Path(path).read_text(encoding="utf-8-sig"))


def atomic_write(path: Path, points: list[Point], *, expected_bytes: bytes | None = None) -> Path | None:
    """Validate, reject unexpected edits, make backup, then os.replace on same volume."""
    path = Path(path)
    data = dumps(points).encode("utf-8")
    current = path.read_bytes() if path.exists() else None
    if expected_bytes is not None and current != expected_bytes:
        raise RuntimeError("PointManager file changed externally; reimport before exporting")
    if current == data:
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    backup = path.with_suffix(path.suffix + ".bak") if current is not None else None
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=path.name + ".", suffix=".tmp",
                                         mode="wb", delete=False) as fh:
            tmp = Path(fh.name)
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        if read(tmp) != loads(data.decode("utf-8")):
            raise RuntimeError("PointManager export validation failed")
        # A second read narrows the external-edit race; coordinate with the PLC
        # so FB_PointManager isn't simultaneously writing this same file.
        if path.exists() and path.read_bytes() != current:
            raise RuntimeError("File changed during export")
        if backup is not None:
            backup.write_bytes(current)
        try:
            os.replace(tmp, path)
        except PermissionError as exc:
            raise PermissionError(
                f"Cannot replace PointManager file {path}. On Windows the PLC "
                "runtime, an editor or another process may have the destination "
                "open without delete sharing, or the file may be read-only. "
                "Stop PointManager file operations (or the PLC runtime), close "
                "editors, check file permissions, then retry. The original "
                "file has not been replaced; do not delete it to bypass the lock."
            ) from exc
        return backup
    finally:
        if tmp is not None and tmp.exists():
            tmp.unlink()
