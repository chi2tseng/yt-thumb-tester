# Screen candidate channels: fetch /videos tab (cached in data/videos_raw/<cid>.json),
# print qualifying count (views>=70000, dur>=90) and top titles.
# usage: py -I videos_screen.py CID [CID ...]
import sys, json, subprocess, os
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "videos_raw")


def fetch(cid):
    path = os.path.join(RAW, cid + ".json")
    if os.path.exists(path) and os.path.getsize(path) > 100:
        return json.load(open(path, encoding="utf-8"))
    p = subprocess.run(["py", "-m", "yt_dlp", "--flat-playlist", "--dump-single-json",
                        "--extractor-args", "youtubetab:approximate_date",
                        f"https://www.youtube.com/channel/{cid}/videos"],
                       capture_output=True, encoding="utf-8", errors="replace")
    if p.returncode != 0 or not p.stdout.strip():
        return {"_err": p.stderr.strip()[-150:]}
    d = json.loads(p.stdout)
    json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False)
    return d


with ThreadPoolExecutor(5) as ex:
    for cid, d in zip(sys.argv[1:], ex.map(fetch, sys.argv[1:])):
        if "_err" in d:
            print("ERR", cid, d["_err"]); continue
        q = [e for e in d.get("entries") or [] if (e.get("view_count") or 0) >= 70000
             and (e.get("duration") or 0) >= 90]
        q.sort(key=lambda e: -e["view_count"])
        print(f"{len(q):3d} {cid} {d.get('channel')} {d.get('uploader_id')} subs={d.get('channel_follower_count')} :: "
              + " || ".join((e.get("title") or "")[:28] for e in q[:3]))
