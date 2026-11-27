# Usage: py -I scripts/channels_list.py <data_dir> [videos_file shorts_file tag min_subs]
#   defaults: videos.json shorts.json "" 30001  (tag prefixes output names, e.g. "add_";
#   min_subs is inclusive: batch 1 uses >30000 -> 30001, add batch uses >=30000 -> 30000)
# Builds the channel list from videos.json + shorts.json (dedupe by handle) and writes:
#   <data_dir>/channels_raw/channels_all.json   [{channel, handle, subs, lang}]
#   <data_dir>/channels_raw/list_nosubs_en.tsv   handles whose subs is unknown (for a metadata pass)
#   after the meta pass, subs are filled from channel_follower_count in channels_raw/meta/*.json and
#   <data_dir>/channels_raw/list_ok_<hl>.tsv (subs > 30000) are written for native hl and en.
import sys, os, json, re
sys.stdout.reconfigure(encoding="utf-8")
d = sys.argv[1]
raw = os.path.join(d, "channels_raw"); os.makedirs(raw, exist_ok=True)
VF, SF, TAG, MIN = (sys.argv[2:6] + ["videos.json", "shorts.json", "", "30001"][len(sys.argv[2:6]):])
MIN = int(MIN)
HL = {"zh": "zh-TW", "ja": "ja", "en": "en"}

def safe(h): return re.sub(r"[^\w.@-]", "_", h)

chs = {}
for fn in (VF, SF):
    for x in json.load(open(os.path.join(d, fn), encoding="utf-8")):
        c = chs.setdefault(x["handle"], {"channel": x["channel"], "handle": x["handle"], "subs": None,
                                         "lang": x.get("lang"), "avatar": None})
        if x.get("subs") is not None and c["subs"] is None: c["subs"] = x["subs"]
        if x.get("avatar") and not c["avatar"]: c["avatar"] = x["avatar"]
        if c["channel"] != x["channel"]: print("WARN channel name mismatch", x["handle"])

meta = os.path.join(raw, "meta")
for c in chs.values():
    c["subs_src"] = "videos.json" if c["subs"] is not None else None
    if c["subs"] is None:
        for tab in ("videos", "shorts"):
            p = os.path.join(meta, f"{safe(c['handle'])}__{tab}__en.json")
            if os.path.exists(p):
                v = json.load(open(p, encoding="utf-8")).get("channel_follower_count")
                if v is not None: c["subs"] = v; c["subs_src"] = "channel_follower_count"; break

allc = list(chs.values())
json.dump(allc, open(os.path.join(raw, TAG + "channels_all.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
with open(os.path.join(raw, TAG + "list_nosubs_en.tsv"), "w", encoding="utf-8") as f:
    for c in allc:
        if c["subs_src"] is None: f.write(f"{c['handle']}\ten\n")
ok = [c for c in allc if c["subs"] is not None and c["subs"] >= MIN]
with open(os.path.join(raw, TAG + "list_ok_en.tsv"), "w", encoding="utf-8") as f:
    for c in ok: f.write(f"{c['handle']}\ten\n")
with open(os.path.join(raw, TAG + "list_ok_native.tsv"), "w", encoding="utf-8") as f:
    for c in ok:
        hl = HL.get(c["lang"], "en")
        if hl != "en": f.write(f"{c['handle']}\t{hl}\n")
print(f"total={len(allc)} nosubs={sum(1 for c in allc if c['subs'] is None)} ok={len(ok)}")
