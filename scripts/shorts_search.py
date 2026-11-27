# Usage: py -I shorts_search.py <out.jsonl> <query> [N]
# Flat ytsearch, writes id/title/channel/channel_id/uploader_id per line (UTF-8).
import sys, json, subprocess

out, q = sys.argv[1], sys.argv[2]
n = sys.argv[3] if len(sys.argv) > 3 else "10"
p = subprocess.run([sys.executable, "-m", "yt_dlp", "--no-update", "--flat-playlist", "--dump-json",
                    f"ytsearch{n}:{q}"], capture_output=True)
with open(out, "a", encoding="utf-8") as f:
    for line in p.stdout.decode("utf-8", "replace").splitlines():
        try:
            d = json.loads(line)
        except Exception:
            continue
        f.write(json.dumps({"q": q, "id": d.get("id"), "title": d.get("title"), "channel": d.get("channel"),
                            "channel_id": d.get("channel_id"), "channel_url": d.get("channel_url"),
                            "uploader_id": d.get("uploader_id"), "views": d.get("view_count"),
                            "duration": d.get("duration")}, ensure_ascii=False) + "\n")
