# Usage: py -I shorts_build.py <raw_dir> <out.json>
# Reads raw /shorts-tab jsonl files produced by shorts_scan.py, filters
# view_count >= 70000 and non-empty title, max 12 per channel (views desc),
# dedups ids, writes UTF-8 (no BOM) JSON array.
import sys, os, json, re
sys.stdout.reconfigure(encoding="utf-8")

raw_dir, out = sys.argv[1], sys.argv[2]
MIN_VIEWS, PER_CH = 70000, 12
seen, result, stats = set(), [], []
for fn in sorted(os.listdir(raw_dir)):
    if not fn.endswith(".jsonl"):
        continue
    rows = []
    for line in open(os.path.join(raw_dir, fn), encoding="utf-8"):
        try:
            d = json.loads(line)
        except Exception:
            continue
        vid, title, views = d.get("id"), (d.get("title") or "").strip(), d.get("view_count")
        if not (isinstance(vid, str) and re.fullmatch(r"[\w-]{11}", vid)):
            continue
        if "/shorts/" not in (d.get("url") or ""):
            continue  # must come from the /shorts tab
        if not title or not isinstance(views, int) or views < MIN_VIEWS:
            continue
        channel = d.get("channel") or d.get("playlist_channel") or d.get("playlist_uploader") or d.get("uploader")
        handle = d.get("uploader_id") or d.get("playlist_uploader_id")
        if not (isinstance(handle, str) and handle.startswith("@")):
            handle = None
        rows.append({"id": vid, "title": title, "channel": channel, "handle": handle, "views": views})
    rows.sort(key=lambda r: -r["views"])
    kept = 0
    for r in rows:
        if kept >= PER_CH:
            break
        if r["id"] in seen:
            continue
        seen.add(r["id"])
        result.append(r)
        kept += 1
    stats.append((fn, kept))
with open(out, "w", encoding="utf-8", newline="\n") as f:
    json.dump(result, f, ensure_ascii=False, indent=1)
for fn, k in stats:
    print(f"{fn}: {k}")
print("channels with >=1:", sum(1 for _, k in stats if k), "| total:", len(result))
