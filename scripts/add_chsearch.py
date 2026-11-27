# Channel-type YouTube search (sp=EgIQAg==) via yt-dlp flat; prints channel_id | name | subs
# usage: py -I add_chsearch.py queries.txt
import sys, json, subprocess, time
from urllib.parse import quote
sys.stdout.reconfigure(encoding="utf-8")
seen = set()
for q in [l.strip() for l in open(sys.argv[1], encoding="utf-8") if l.strip()]:
    url = f"https://www.youtube.com/results?search_query={quote(q)}&sp=EgIQAg%3D%3D"
    p = subprocess.run(["py", "-m", "yt_dlp", "--no-update", "--flat-playlist", "--dump-json", "--playlist-end", "40", url],
                       capture_output=True, encoding="utf-8", errors="replace")
    for l in p.stdout.splitlines():
        try: d = json.loads(l)
        except Exception: continue
        cid = d.get("channel_id") or d.get("id")
        if cid in seen: continue
        seen.add(cid)
        print(cid, "|", d.get("uploader_id"), "|", d.get("channel") or d.get("title"), "|", d.get("channel_follower_count"), "|", q)
    time.sleep(1)
