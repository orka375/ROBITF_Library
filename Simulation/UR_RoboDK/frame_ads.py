"""Read-only PLC geometry mirror. All matrices use mm and rigid rotations."""
import asyncio
import logging
import math

LOG = logging.getLogger("ur_robodk")
FIELDS = tuple(f"r{i}{j}" for i in range(1, 4) for j in range(1, 4)) + ("x", "y", "z")


def matrix(values):
    from robodk.robomath import Mat
    v = [float(x) for x in values]
    if len(v) != 12 or not all(math.isfinite(x) for x in v):
        raise ValueError("Invalid PLC transform")
    rows = [v[i:i+3] for i in (0, 3, 6)]
    for i in range(3):
        for j in range(3):
            if abs(sum(a*b for a,b in zip(rows[i], rows[j])) - (i == j)) > 1e-6:
                raise ValueError("Non-orthonormal PLC transform")
    a,b,c = rows
    if abs(a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0])-1) > 1e-6:
        raise ValueError("Improper PLC rotation")
    return Mat([rows[i]+[v[9+i]] for i in range(3)]+[[0,0,0,1]])


def named_frame(api, name, create=False):
    from robodk.robolink import ITEM_TYPE_FRAME
    hits = [f for f in api.ItemList(ITEM_TYPE_FRAME) if f.Name() == name]
    if len(hits) > 1:
        raise ValueError("Duplicate frame: " + name)
    if hits:
        return hits[0]
    if create:
        return api.AddFrame(name, api.ActiveStation())
    raise ValueError("Missing reference frame: " + name)


def frame_name(robot, ref):
    if ref == 1:
        return "PM_WRF"
    if ref == 3:
        return "PM_" + robot.Name() + "_CRF"
    raise ValueError("Unsupported absolute frame")


def read_geometry(conn, prefix):
    # The V2 motion device owns a private FB_U_FrameManager instance.
    manager = prefix + "._frames"
    names = [manager+"."+field+"."+key
             for field in ("_worldBase", "_baseCustom") for key in FIELDS]
    world_valid, custom_valid = manager+"._worldValid", manager+"._customValid"
    symbols = names + [world_valid, custom_valid]
    first = conn.read_list_by_name(symbols)
    second = conn.read_list_by_name(symbols)
    if first != second:
        raise ValueError("PLC geometry changed during read")
    if not first[world_valid]:
        raise ValueError("V2 WRF is not configured: " + prefix)
    world = matrix([first[n] for n in names[:12]])
    custom = matrix([first[n] for n in names[12:]]) if first[custom_valid] else None
    return world, custom


def poll(api, conn, robots):
    from robodk.robolink import ITEM_TYPE_ROBOT
    from robodk.robomath import invH
    snapshots = []
    for name, prefix in robots.items():
        robot = api.Item(name, ITEM_TYPE_ROBOT)
        if not robot.Valid():
            raise ValueError("Missing robot: "+name)
        world, custom = read_geometry(conn, prefix)
        snapshots.append((robot, robot.PoseAbs()*invH(world), custom))
    if not snapshots:
        return
    anchor = snapshots[0][1]
    for _, candidate, _ in snapshots:
        if any(abs(anchor[i,j]-candidate[i,j]) > (0.1 if j == 3 else 1e-5)
               for i in range(3) for j in range(4)):
            raise ValueError("Robot station bases disagree with shared PLC WRF")
    named_frame(api, "PM_WRF", True).setPoseAbs(anchor)
    for robot, _, custom in snapshots:
        if custom is not None:
            named_frame(api, frame_name(robot, 3), True).setPoseAbs(robot.PoseAbs()*custom)
        else:
            LOG.warning("FRAME | %s CRF unconfigured; existing visual frame is stale", robot.Name())


async def run(cfg):
    import pyads
    from robodk.robolink import Robolink
    while True:
        conn = None
        try:
            conn = pyads.Connection(cfg["ams_net_id"], int(cfg.get("ads_port",851)), cfg.get("plc_ip","127.0.0.1"))
            await asyncio.to_thread(conn.open)
            api = await asyncio.to_thread(Robolink)
            while True:
                await asyncio.to_thread(poll, api, conn, cfg["robots"])
                await asyncio.sleep(max(.05, float(cfg.get("poll_seconds",.1))))
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            LOG.warning("FRAME | mirror stale: %s", exc)
            await asyncio.sleep(2)
        finally:
            if conn is not None:
                await asyncio.to_thread(conn.close)
