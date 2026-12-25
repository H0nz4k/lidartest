"""Read-only, same-origin access to completed HanzScan exports."""
import json
import re
from pathlib import Path

STUDIO = Path(__file__).resolve().parents[1] / "web" / "studio"
ASSETS = {"xray.tpl": "text/plain; charset=utf-8", "index.html": "text/html; charset=utf-8", "studio.css": "text/css",
          "three.js": "text/javascript", "THREE-LICENSE.txt": "text/plain",
          **{name + ".js": "text/javascript" for name in ("studio", "points", "worker", "gallery", "icp", "assembly", "surface", "detail")}}
SCAN_ID = re.compile(r"[0-9]{8}T[0-9]{6}Z-[a-f0-9]{8}")
EXPORTS = ("scan.ply", "color.ply", "filtered.ply", "preview.bin")


def record(root, name):
    if not SCAN_ID.fullmatch(name):
        return None
    folder = root / name
    meta = folder / "metadata.json"
    try:
        if (folder.is_symlink() or meta.is_symlink() or not meta.is_file()
                or meta.stat().st_size > 256 * 1024):
            return None
        obj = json.loads(meta.read_text(encoding="utf-8"))
        if not isinstance(obj, dict) or obj.get("id") != name or obj.get("status") not in ("complete","stopped","error"):
            return None
        files = [f for f in EXPORTS if not (folder/f).is_symlink() and (folder/f).is_file()]
        if "scan.ply" not in files:
            return None
        info = {k: obj.get(k) for k in ("points", "passes", "filter_voxel_mm", "filtered_points")}
        if any(v is not None and (type(v) is not int or v < 0) for v in info.values()):
            return None
        if obj["status"]!="complete":
            if not info["points"]:
                return None
            info["incomplete"]=True
            files=["scan.ply"]
        counts=obj.get("pass_counts")
        if (isinstance(counts,list) and 1<=len(counts)<=100 and len(counts)==obj.get("passes")
            and all(type(n) is int and n>=0 for n in counts) and sum(counts)==obj.get("points")):
            info["pass_counts"]=counts
        info["registration_only"]=obj.get("registration_only") is True
        info["mirror_y"]=obj.get("mirror_y") is True
        info["flip_z"]=obj.get("flip_z") is True
        info["filter_mode"]="outdoor" if obj.get("filter_mode")=="outdoor" else "voxel"
        return dict(info, one_way=obj.get("one_way") is True, id=name, files=files, aligned=bool(obj.get("aligned_count")))
    except (OSError, ValueError, RecursionError):
        return None


def history(root, busy=None):
    names = sorted((p.name for p in root.iterdir() if SCAN_ID.fullmatch(p.name)
                    and p.name != busy), reverse=True)
    return [entry for name in names if (entry := record(root, name))]


def archive_get(request, ctrl):
    path = request.path
    if path == "/studio" or path.startswith("/studio/"):
        name = "index.html" if path in ("/studio", "/studio/") else path[len("/studio/"):]
        if name in ASSETS:
            compressed = name == "three.js"
            data = (STUDIO / (name + ".gz" if compressed else name)).read_bytes()
            request.headers_for(len(data), 200, ASSETS[name], None, compressed)
            request.wfile.write(data)
            return
    elif path == "/api/scans" or path.startswith("/api/scans/"):
        if not request.local_command():
            return
        with ctrl.lock:
            busy = ctrl.scan.path.name if ctrl.scan and ctrl.job else None
            root = ctrl.args.data
        if path == "/api/scans":
            request.send(history(root, busy))
            return
        parts = path.split("/")
        if len(parts) == 5:
            name, export = parts[-2:]
            entry = record(root, name) if name != busy else None
            if entry and export in entry["files"]:
                request.stream_file(root / name / export)
                return
    request.send({"error": "Nenalezeno"}, 404)
