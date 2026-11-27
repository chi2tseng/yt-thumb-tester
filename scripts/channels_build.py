# Usage: py -I scripts/channels_build.py <data_dir> [tag out_file min_subs]
#   defaults: "" channels.json 30001 (inclusive). Add batch: add_ channels_add.json 30000.
#   For the add batch, keys already used by channels.json for a different handle are avoided,
#   and channels whose videos+shorts are both empty are reported as failed.
# Reads <data_dir>/channels_raw/channels_all.json and raw tab JSON in channels_raw/full/
# (<safe>__<videos|shorts>__<hl>.json / .none / .err) produced by channels_scan.py, writes
#   <data_dir>/channels.json and <data_dir>/ch/<key>.json   (UTF-8, no BOM)
# Titles: native-language pass (hl=ja / zh-TW) preferred, else en pass.
# views / ts: from the en pass (YouTube's rounded counts; ts is yt-dlp's approximate_date from
# "N days ago"), null when absent. Channels with subs <= 30000 are skipped.
import sys, os, json, re
sys.stdout.reconfigure(encoding="utf-8")
d = sys.argv[1]
raw = os.path.join(d, "channels_raw"); full = os.path.join(raw, "full")
HL = {"zh": "zh-TW", "ja": "ja", "en": "en"}
TAG, OUTF, MIN = (sys.argv[2:5] + ["", "channels.json", "30001"][len(sys.argv[2:5]):])
MIN = int(MIN)
def safe(h): return re.sub(r"[^\w.@-]", "_", h)

def load(handle, tab, hl):
    b = os.path.join(full, f"{safe(handle)}__{tab}__{hl}")
    if os.path.exists(b + ".json"): return json.load(open(b + ".json", encoding="utf-8"))
    if os.path.exists(b + ".none"): return "none"
    return None

def banner_of(thumbs):
    named = [t for t in thumbs if "banner" in str(t.get("id", "")) and t.get("width")]
    if named: return max(named, key=lambda t: t["width"])["url"]
    wide = [t for t in thumbs if t.get("width") and t.get("height") and t["width"] / t["height"] > 2]
    if wide: return max(wide, key=lambda t: t["width"])["url"]
    unc = [t for t in thumbs if "banner" in str(t.get("id", ""))]
    return unc[0]["url"] if unc else None

def avatar_of(thumbs):
    a = [t for t in thumbs if t.get("id") == "avatar_uncropped"]
    if a: return a[0]["url"]
    sq = [t for t in thumbs if t.get("width") and t.get("width") == t.get("height")]
    return max(sq, key=lambda t: t["width"])["url"] if sq else None

allc = json.load(open(os.path.join(raw, TAG + "channels_all.json"), encoding="utf-8"))
os.makedirs(os.path.join(d, "ch"), exist_ok=True)
out, failed, used = [], [], set()
other = {}  # key -> handle from the main channels.json (only when building another batch)
if OUTF != "channels.json" and os.path.exists(os.path.join(d, "channels.json")):
    other = {x["key"]: x["handle"] for x in json.load(open(os.path.join(d, "channels.json"), encoding="utf-8"))}
for c in allc:
    if c["subs"] is None or c["subs"] < MIN: continue
    h, hl = c["handle"], HL.get(c["lang"], "en")
    tabs = {}
    for tab in ("videos", "shorts"):
        en = load(h, tab, "en"); nat = load(h, tab, hl) if hl != "en" else None
        tabs[tab] = (en, nat)
    # success needs each tab resolved (json or none) from at least one language
    if any(en is None and nat is None for en, nat in tabs.values()):
        failed.append(h); continue
    metas = [x for pair in tabs.values() for x in pair if isinstance(x, dict)]
    if not metas:  # both tabs absent
        failed.append(h); continue
    nat_meta = [x for pair in tabs.values() for x in pair[1:] if isinstance(x, dict)]
    en_meta = [x for pair in tabs.values() for x in pair[:1] if isinstance(x, dict)]
    m0 = metas[0]
    cid = m0.get("channel_id")
    thumbs = m0.get("thumbnails") or []
    desc_src = (nat_meta or en_meta)[0]
    desc = (desc_src.get("description") or "")[:200]
    res = {}
    for tab, (en, nat) in tabs.items():
        en_e = en.get("entries", []) if isinstance(en, dict) else []
        nat_e = nat.get("entries", []) if isinstance(nat, dict) else []
        en_by = {e["id"]: e for e in en_e if e.get("id")}
        nat_by = {e["id"]: e for e in nat_e if e.get("id")}
        order = [e["id"] for e in (en_e if len(en_e) >= len(nat_e) else nat_e) if e.get("id")]
        order += [i for i in (list(en_by) + list(nat_by)) if i not in set(order)]
        seen, lst = set(), []
        for i in order:
            if i in seen: continue
            seen.add(i)
            a, b = en_by.get(i, {}), nat_by.get(i, {})
            title = b.get("title") or a.get("title")
            item = {"id": i, "title": title, "views": a.get("view_count", b.get("view_count"))}
            if tab == "videos":
                item["duration"] = a.get("duration") if a.get("duration") is not None else b.get("duration")
                item["ts"] = a.get("timestamp") if a.get("timestamp") is not None else b.get("timestamp")
            lst.append(item)
        res[tab] = lst
    key = re.sub(r"[^A-Za-z0-9_-]", "", h.lstrip("@"))
    if not res["videos"] and not res["shorts"]:
        failed.append(h + "(empty)"); continue
    if not key or key in used or (key in other and other[key] != h): key = cid
    used.add(key)
    with open(os.path.join(d, "ch", key + ".json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, separators=(",", ":"))
    out.append({"key": key, "channel": c["channel"], "handle": h, "channelId": cid,
                "avatar": c.get("avatar") or avatar_of(thumbs), "banner": banner_of(thumbs),
                "description": desc, "subs": c["subs"], "lang": c["lang"],
                "videoCount": len(res["videos"]), "shortCount": len(res["shorts"])})
with open(os.path.join(d, OUTF), "w", encoding="utf-8") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
print(f"ok={len(out)} failed={len(failed)} {failed}")
print(f"videos={sum(x['videoCount'] for x in out)} shorts={sum(x['shortCount'] for x in out)} banner={sum(1 for x in out if x['banner'])}/{len(out)}")
