# usage: py -I videos_search.py N "query" ["query" ...]
# Prints search hits: channel | channel_id | handle | views | duration | title
import sys, json, subprocess
sys.stdout.reconfigure(encoding="utf-8")
n = sys.argv[1]
for q in sys.argv[2:]:
    print("==", q)
    p = subprocess.run(["py", "-m", "yt_dlp", "--flat-playlist", "--dump-json", f"ytsearch{n}:{q}"],
                       capture_output=True, encoding="utf-8", errors="replace")
    for l in p.stdout.splitlines():
        try:
            d = json.loads(l)
        except Exception:
            continue
        print(d.get("channel"), "|", d.get("channel_id"), "|", d.get("uploader_id"), "|",
              d.get("view_count"), "|", d.get("duration"), "|", (d.get("title") or "")[:45])
