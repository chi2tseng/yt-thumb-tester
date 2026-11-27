"""Merge data/videos.json + data/shorts.json into data/data.js (loaded by index.html over file://)."""
import json, pathlib
d = pathlib.Path(__file__).resolve().parent.parent / "data"
load = lambda n: json.loads((d / n).read_text(encoding="utf-8-sig")) if (d / n).exists() else []
videos = [v for v in load("videos.json") if v.get("id") and v.get("title") and (v.get("views") or 0) >= 70000]
shorts = [s for s in load("shorts.json") if s.get("id") and s.get("title") and (s.get("views") or 0) >= 70000]
vid_ids = {v["id"] for v in videos}
shorts = [s for s in shorts if s["id"] not in vid_ids]
out = "window.YT_DATA=" + json.dumps({"videos": videos, "shorts": shorts}, ensure_ascii=False, separators=(",", ":")) + ";"
(d / "data.js").write_text(out, encoding="utf-8")
print(f"videos={len(videos)} shorts={len(shorts)} channels={len({v['channel'] for v in videos})}")
