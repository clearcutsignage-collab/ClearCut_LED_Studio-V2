import re
import numpy as np

SKIP = r"(?i)(wire|guide|ref|defpoints)"  # None = keep every layer

class Port:
    def __init__(s, name, paths=None, points=None, count=0, reverse=False, order="RGB"):
        s.name, s.paths, s.points = name, paths or [], points or []
        s.count, s.reverse, s.order = count or len(s.points) or 1, reverse, order
    def coords(s):
        if s.points and len(s.points) == s.count:
            c = np.array(s.points, float)
        else:  # spread exactly `count` LEDs by length, skipping jumps between paths
            paths = s.paths or [s.points]
            seg = [(np.array(a, float), np.array(b, float)) for p in paths for a, b in zip(p, p[1:])]
            if not seg:
                return np.array((s.points or [(0, 0)]) * s.count, float)[:s.count]
            end = np.cumsum([np.linalg.norm(b - a) for a, b in seg])
            out = []
            for k in range(s.count):
                d = (k + .5) * end[-1] / s.count
                i = min(int(np.searchsorted(end, d)), len(seg) - 1)
                a, b = seg[i]; L = np.linalg.norm(b - a)
                out.append(b - (b - a) * ((end[i] - d) / L if L else 0))
            c = np.array(out)
        return c[::-1] if s.reverse else c

def load_dxf(file, pitch):
    """One named DXF group, else one layer, = one port (1 to 8).
    Points and small circles (radius <= pitch/2) are exact LEDs; other geometry is a path."""
    import ezdxf
    from ezdxf.path import make_path
    doc = ezdxf.readfile(file)
    groups = {e.dxf.handle: name for name, g in doc.groups if not name.startswith("*") for e in g}
    found = {}

    def add(e, owner=None, layer=None, depth=0):
        own = e.dxf.layer
        if own == "0" and layer: own = layer
        if own.lower() == "defpoints": return
        if own in doc.layers:
            rec = doc.layers.get(own)
            if rec.is_off() or rec.is_frozen(): return
        name = owner or groups.get(e.dxf.get("handle")) or own
        if SKIP and (re.match(SKIP, own) or re.match(SKIP, name)): return
        t = e.dxftype()
        paths, pts = found.setdefault(name, ([], {}))
        if t == "INSERT":
            parts = list(e.virtual_entities())
            small = [p for p in parts if p.dxftype() == "POINT" or
                     (p.dxftype() == "CIRCLE" and p.dxf.radius <= pitch / 2)]
            if len({(round(v.x, 3), round(v.y, 3)) for p in small
                    for v in [p.dxf.location if p.dxftype() == "POINT" else p.ocs().to_wcs(p.dxf.center)]}) > 1 \
                    or (parts and not small):
                if depth < 8:
                    for p in parts: add(p, owner or groups.get(e.dxf.get("handle")), own, depth + 1)
            else:  # the block is one LED symbol
                v = e.ocs().to_wcs(e.dxf.insert)
                pts[(round(v.x, 3), round(v.y, 3))] = (v.x, v.y)
        elif t == "POINT" or (t == "CIRCLE" and e.dxf.radius <= pitch / 2):
            v = e.dxf.location if t == "POINT" else e.ocs().to_wcs(e.dxf.center)
            pts[(round(v.x, 3), round(v.y, 3))] = (v.x, v.y)  # drops stacked duplicates
        elif t in ("LINE", "LWPOLYLINE", "POLYLINE", "ARC", "CIRCLE", "ELLIPSE", "SPLINE"):
            line = [(v.x, v.y) for v in make_path(e).flattening(pitch / 20)]
            if len(line) > 1: paths.append(line)

    for e in doc.modelspace(): add(e)
    key = lambda n: [(0, int(x), "") if x.isdigit() else (1, 0, x.lower()) for x in re.split(r"(\d+)", n) if x]
    ports = []
    for name in sorted(found, key=key):
        paths, pts = found[name]
        if not (paths or pts): continue
        length = sum(np.linalg.norm(np.subtract(b, a)) for p in paths for a, b in zip(p, p[1:]))
        ports.append(Port(name, paths, list(pts.values()), len(pts) or max(1, round(length / pitch))))
    if not ports: raise ValueError("No usable geometry. Convert text to curves in your CAD tool first.")
    if len(ports) > 8: raise ValueError("More than 8 ports: " + ", ".join(p.name for p in ports))
    return ports
