"""Merge data/videos.json + data/shorts.json into data/data.js (loaded by index.html over file://)."""
import json, pathlib, re, collections
d = pathlib.Path(__file__).resolve().parent.parent / "data"
load = lambda n: json.loads((d / n).read_text(encoding="utf-8-sig")) if (d / n).exists() else []
videos = [v for v in load("videos.json") if v.get("id") and v.get("title") and (v.get("views") or 0) >= 70000]
shorts = [s for s in load("shorts.json") if s.get("id") and s.get("title") and (s.get("views") or 0) >= 70000]
vid_ids = {v["id"] for v in videos}
shorts = [s for s in shorts if s["id"] not in vid_ids]

# language per channel: use the collected `lang` when present, otherwise guess from the channel's titles
text = collections.defaultdict(str)
for x in videos + shorts: text[x["channel"]] += x["channel"] + x["title"]
def guess(t):
    kana = len(re.findall(r"[぀-ヿ]", t)); han = len(re.findall(r"[一-鿿]", t)); n = max(1, len(t))
    return "ja" if kana / n > 0.04 else "zh" if han / n > 0.08 else "en"
known = {}
for x in videos + shorts:
    if x.get("lang") in ("zh", "en", "ja"): known.setdefault(x["channel"], x["lang"])
for x in videos + shorts: x["lang"] = known.get(x["channel"]) or guess(text[x["channel"]])

out = "window.YT_DATA=" + json.dumps({"videos": videos, "shorts": shorts}, ensure_ascii=False, separators=(",", ":")) + ";"
(d / "data.js").write_text(out, encoding="utf-8")
cnt = lambda xs: dict(collections.Counter(x["lang"] for x in xs))
print(f"videos={len(videos)} {cnt(videos)} channels={len({v['channel'] for v in videos})} | shorts={len(shorts)} {cnt(shorts)}")
