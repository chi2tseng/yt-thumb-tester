# Discover candidate channels from many ytsearch queries (metadata only).
# usage: py -I videos_discover.py OUT.json N "q1" "q2" ...
# Writes {channel_id: {name, handle, hits, queries}} where hits = search results with
# views >= 70000 and duration >= 90 (flat-search values).
import sys, json, subprocess, os
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8")
out_path, n, qs = sys.argv[1], sys.argv[2], sys.argv[3:]


def run(q):
    p = subprocess.run(["py", "-m", "yt_dlp", "--flat-playlist", "--dump-json", f"ytsearch{n}:{q}"],
                       capture_output=True, encoding="utf-8", errors="replace")
    res = []
    for l in p.stdout.splitlines():
        try:
            res.append(json.loads(l))
        except Exception:
            pass
    return q, res


agg = json.load(open(out_path, encoding="utf-8")) if os.path.exists(out_path) else {}
with ThreadPoolExecutor(4) as ex:
    for q, res in ex.map(run, qs):
        for d in res:
            cid = d.get("channel_id")
            if not cid:
                continue
            a = agg.setdefault(cid, {"name": d.get("channel"), "handle": d.get("uploader_id"),
                                     "hits": 0, "queries": []})
            v, dur = d.get("view_count") or 0, d.get("duration") or 0
            if v >= 70000 and dur >= 90:
                a["hits"] += 1
                if q not in a["queries"]:
                    a["queries"].append(q)
json.dump(agg, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
top = sorted(agg.items(), key=lambda kv: -kv[1]["hits"])
print("channels", len(agg), "with hits", sum(1 for _, a in top if a["hits"]))
