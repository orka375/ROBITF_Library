"""Validated persistent tool TCP records (mm and Euler XYZ radians)."""
import csv
import io
import math
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

HEADER = ("id", "name", "x", "y", "z", "rx", "ry", "rz", "unit_version")
VERSION = "mm_rad_v1"


@dataclass(frozen=True)
class Tool:
    id: int
    name: str
    tcp: tuple[float, float, float, float, float, float]

    def validate(self):
        if not 1 <= self.id <= 99:
            raise ValueError(f"Tool ID must be 1..99: {self.id}")
        if not self.name or len(self.name) > 80 or any(c in self.name for c in ';,"\\\r\n'):
            raise ValueError(f"Invalid tool name: {self.name!r}")
        if len(self.tcp) != 6 or not all(math.isfinite(n) for n in self.tcp):
            raise ValueError(f"Invalid TCP pose for {self.name}")


def validate(tools):
    if len(tools) > 99:
        raise ValueError("Maximum 99 tools")
    ids, names = set(), set()
    for tool in tools:
        tool.validate()
        if tool.id in ids or tool.name in names:
            raise ValueError(f"Duplicate tool ID or name: {tool.id} {tool.name}")
        ids.add(tool.id)
        names.add(tool.name)


def loads(data):
    rows = list(csv.reader(io.StringIO(data, newline=""), delimiter=";", strict=True))
    if not rows or tuple(rows[0]) != HEADER:
        raise ValueError("Tool CSV header mismatch")
    tools = []
    for line, row in enumerate(rows[1:], 2):
        if len(row) != len(HEADER) or row[-1] != VERSION:
            raise ValueError(f"Invalid tool CSV row {line}")
        tools.append(Tool(int(row[0]), row[1], tuple(map(float, row[2:8]))))
    validate(tools)
    return tools


def dumps(tools):
    validate(tools)
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, delimiter=";", lineterminator="\r\n")
    writer.writerow(HEADER)
    for tool in sorted(tools, key=lambda t: t.id):
        writer.writerow((tool.id, tool.name, *(format(n, ".15g") for n in tool.tcp), VERSION))
    return stream.getvalue()


def read(path):
    return loads(Path(path).read_text(encoding="utf-8-sig"))


def atomic_write(path, tools, *, expected_bytes=None):
    path = Path(path)
    raw = dumps(tools).encode("utf-8")
    old = path.read_bytes() if path.exists() else None
    if expected_bytes is not None and old != expected_bytes:
        raise RuntimeError("Tool file changed since preview; aborting")
    if old == raw:
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    backup = path.with_suffix(path.suffix + ".bak") if old is not None else None
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="wb", delete=False, dir=path.parent,
                                         prefix=path.name + ".", suffix=".tmp") as handle:
            tmp = Path(handle.name)
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        if read(tmp) != loads(raw.decode("utf-8")):
            raise RuntimeError("Tool CSV round-trip validation failed")
        if path.exists() and path.read_bytes() != old:
            raise RuntimeError("Tool file changed during export")
        if backup:
            backup.write_bytes(old)
        os.replace(tmp, path)
        return backup
    finally:
        if tmp is not None and tmp.exists():
            tmp.unlink()
