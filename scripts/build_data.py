"""Merge data/videos.json + data/shorts.json into data/data.js (loaded by index.html over file://)."""
import json, pathlib, re, collections
d = pathlib.Path(__file__).resolve().parent.parent / "data"
load = lambda n: json.loads((d / n).read_text(encoding="utf-8-sig")) if (d / n).exists() else []
videos = [v for v in load("videos.json") + load("videos_add.json") + load("videos_vlog.json") if v.get("id") and v.get("title") and (v.get("views") or 0) >= 70000]
shorts = [s for s in load("shorts.json") + load("shorts_add.json") + load("shorts_vlog.json") if s.get("id") and s.get("title") and (s.get("views") or 0) >= 70000]
dedup = lambda xs: list({x["id"]: x for x in reversed(xs)}.values())[::-1]
videos, shorts = dedup(videos), dedup(shorts)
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

# channel pages: channels with >= 30k subscribers that have a scraped full video list (data/ch/<key>.json -> .js)
channels = {}
for c in load("channels.json") + load("channels_add.json") + load("channels_vlog.json"):
    f = d / "ch" / f"{c.get('key')}.json"
    if (c.get("subs") or 0) < 30000 or not f.exists(): continue
    j = json.loads(f.read_text(encoding="utf-8-sig"))
    vs = [[v["id"], v.get("title", ""), v.get("views") or 0, v.get("duration") or 0, v.get("ts") or 0] for v in j.get("videos", []) if v.get("id")]
    ss = [[x["id"], x.get("title", ""), x.get("views") or 0] for x in j.get("shorts", []) if x.get("id")]
    if not vs and not ss: continue
    (d / "ch" / f"{c['key']}.js").write_text('(window.YT_CH=window.YT_CH||{})[%s]=%s;' % (json.dumps(c["key"]), json.dumps({"videos": vs, "shorts": ss}, ensure_ascii=False, separators=(",", ":"))), encoding="utf-8")
    channels[c["channel"]] = {k: c.get(k) for k in ("key", "handle", "avatar", "banner", "description", "subs") if c.get(k)} | {"videoCount": c.get("videoCount") or len(vs)}
    if channels[c["channel"]].get("description"): channels[c["channel"]]["description"] = channels[c["channel"]]["description"][:160]

out = "window.YT_DATA=" + json.dumps({"videos": videos, "shorts": shorts, "channels": channels}, ensure_ascii=False, separators=(",", ":")) + ";"
(d / "data.js").write_text(out, encoding="utf-8")
cnt = lambda xs: dict(collections.Counter(x.get("cat", "art") + "/" + x["lang"] for x in xs))
print(f"videos={len(videos)} {cnt(videos)} channels={len({v['channel'] for v in videos})} | shorts={len(shorts)} {cnt(shorts)} | channel pages={len(channels)}")
