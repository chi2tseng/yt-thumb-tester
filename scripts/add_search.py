# usage: py -I add_search.py N queries.txt   (UTF-8 file, one query per line)
# Aggregates search hits by channel: channel_id | handle | name | hits | max views
import sys, json, subprocess, time, collections
sys.stdout.reconfigure(encoding="utf-8")
n, qf = sys.argv[1], sys.argv[2]
agg = collections.defaultdict(lambda: [None, None, 0, 0, set()])
for q in [l.strip() for l in open(qf, encoding="utf-8") if l.strip()]:
    p = subprocess.run(["py", "-m", "yt_dlp", "--no-update", "--flat-playlist", "--dump-json", f"ytsearch{n}:{q}"],
                       capture_output=True, encoding="utf-8", errors="replace")
    for l in p.stdout.splitlines():
        try: d = json.loads(l)
        except Exception: continue
        a = agg[d.get("channel_id")]
        a[0], a[1] = d.get("uploader_id"), d.get("channel")
        a[2] += 1; a[3] = max(a[3], d.get("view_count") or 0); a[4].add(q[:12])
    time.sleep(1)
for cid, (h, nm, hits, mv, qs) in sorted(agg.items(), key=lambda x: -x[1][3]):
    print(cid, "|", h, "|", nm, "|", hits, "|", mv, "|", ",".join(qs))
