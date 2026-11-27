# Usage: py -I shorts_merge.py <shorts.json> <raw_dir> <channels.tsv>
# Keeps every existing entry in shorts.json (adds `lang`), then appends new Shorts
# from <raw_dir>/<handle>.jsonl (yt-dlp /shorts tab, hl=en -> parsed view_count).
# If <raw_dir>/hl_<lang>/<handle>.jsonl exists (same tab fetched with youtube:lang),
# its localized title replaces the default one for NEW entries.
# Filters: url contains /shorts/, title non-empty, views >= 70000, <=12 per channel
# (existing entries count toward the cap), ids unique. Output UTF-8 without BOM.
import sys, os, re, json
sys.stdout.reconfigure(encoding="utf-8")
out, raw_dir, tsv = sys.argv[1], sys.argv[2], sys.argv[3]
MIN_VIEWS, PER_CH = 70000, 12
HL = {"ja": "hl_ja", "zh": "hl_zh"}

def safe(h):
    return re.sub(r"[^\w.@-]", "_", h)

def load(path):
    if not os.path.exists(path):
        return []
    rows = []
    for line in open(path, encoding="utf-8"):
        try:
            rows.append(json.loads(line))
        except Exception:
            pass
    return rows

chans = []
for line in open(tsv, encoding="utf-8"):
    if line.startswith("#") or not line.strip():
        continue
    parts = line.rstrip("\n").split("\t")
    chans.append((parts[0].strip(), parts[1].strip(), len(parts) > 2 and parts[2].strip() == "exclude"))
lang_of = {h.lower(): l for h, l, _ in chans}

data = json.load(open(out, encoding="utf-8"))
missing = [d["id"] for d in data if (d.get("handle") or "").lower() not in lang_of]
if missing:
    sys.exit(f"existing entries without lang mapping: {missing[:5]}")
for d in data:
    d["lang"] = lang_of[d["handle"].lower()]
seen = {d["id"] for d in data}
per = {}
for d in data:
    per[d["handle"].lower()] = per.get(d["handle"].lower(), 0) + 1
n_old = len(data)

added = {}
for h, lang, excl in chans:
    if excl:
        continue
    rows = load(os.path.join(raw_dir, safe(h) + ".jsonl"))
    loc = {}
    if lang in HL:
        for r in load(os.path.join(raw_dir, HL[lang], safe(h) + ".jsonl")):
            t = (r.get("title") or "").strip()
            if t and r.get("id"):
                loc[r["id"]] = t
    cand = []
    for r in rows:
        vid, v = r.get("id"), r.get("view_count")
        t = (r.get("title") or "").strip()
        if not (isinstance(vid, str) and re.fullmatch(r"[\w-]{11}", vid)):
            continue
        if "/shorts/" not in (r.get("url") or ""):
            continue
        if not t or not isinstance(v, int) or v < MIN_VIEWS:
            continue
        hd = r.get("playlist_uploader_id") or r.get("uploader_id")
        hd = hd if isinstance(hd, str) and hd.startswith("@") else None
        ch = r.get("playlist_channel") or r.get("channel") or r.get("playlist_uploader")
        cand.append({"id": vid, "title": loc.get(vid, t), "channel": ch, "handle": hd, "views": v, "lang": lang})
    cand.sort(key=lambda r: -r["views"])
    for r in cand:
        key = (r["handle"] or h).lower()
        if per.get(key, 0) >= PER_CH:
            break
        if r["id"] in seen:
            continue
        seen.add(r["id"]); data.append(r)
        per[key] = per.get(key, 0) + 1
        added[h] = added.get(h, 0) + 1

with open(out, "w", encoding="utf-8", newline="\n") as f:
    json.dump(data, f, ensure_ascii=False, indent=1)
by = {}
for d in data:
    s = by.setdefault(d["lang"], [0, set()]); s[0] += 1; s[1].add(d["handle"])
print("old", n_old, "| new", len(data) - n_old, "| total", len(data))
print(" ".join(f"{k}:{v[0]} rows/{len(v[1])} ch" for k, v in sorted(by.items())))
