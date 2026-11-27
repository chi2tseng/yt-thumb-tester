# Usage: py -I shorts_discover.py <out.jsonl> <queries.txt> [sp]
# Runs YouTube search result URLs (default sp = Shorts type filter) via yt-dlp flat,
# appends id/title/channel/uploader_id/views/url per line. Used only to discover channels.
import sys, json, subprocess
from urllib.parse import quote
sys.stdout.reconfigure(encoding="utf-8")
out, qfile = sys.argv[1], sys.argv[2]
sp = sys.argv[3] if len(sys.argv) > 3 else "EgIQCQ%3D%3D"
qs = [x.strip() for x in open(qfile, encoding="utf-8") if x.strip()]
with open(out, "a", encoding="utf-8") as f:
    for q in qs:
        url = f"https://www.youtube.com/results?search_query={quote(q)}&sp={sp}"
        p = subprocess.run([sys.executable, "-m", "yt_dlp", "--no-update", "--flat-playlist", "--dump-json",
                            "--playlist-end", "60", url], capture_output=True)
        n = 0
        for line in p.stdout.decode("utf-8", "replace").splitlines():
            try:
                d = json.loads(line)
            except Exception:
                continue
            n += 1
            f.write(json.dumps({"q": q, "id": d.get("id"), "title": d.get("title"), "channel": d.get("channel"),
                                "uploader_id": d.get("uploader_id"), "channel_id": d.get("channel_id"),
                                "views": d.get("view_count"), "url": d.get("url")}, ensure_ascii=False) + "\n")
        print(q, n)
