# Screen/cache candidate channels' /videos tab (yt-dlp flat, no download) into data/add_raw/v_<cid>.json
# usage: py -I add_screen.py cids.txt   (lines: CID lang  # comment)
import sys, json, subprocess, os, time
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "add_raw")


def run(url):
    return subprocess.run(["py", "-m", "yt_dlp", "--no-update", "--flat-playlist", "--dump-single-json",
                           "--playlist-end", "600", "--extractor-args", "youtubetab:approximate_date", url],
                          capture_output=True, encoding="utf-8", errors="replace")


def fetch(cid):
    path = os.path.join(RAW, "v_" + cid + ".json")
    if os.path.exists(path) and os.path.getsize(path) > 100:
        return json.load(open(path, encoding="utf-8"))
    err = ""
    for url in (f"https://www.youtube.com/channel/{cid}/videos", f"https://www.youtube.com/channel/{cid}/videos?view=0&sort=p"):
        for attempt in range(3):  # 1 try + 2 retries with backoff
            p = run(url)
            if p.returncode == 0 and p.stdout.strip():
                d = json.loads(p.stdout)
                json.dump(d, open(path, "w", encoding="utf-8"), ensure_ascii=False)
                time.sleep(1)
                return d
            err = p.stderr.strip()[-150:]
            if "429" not in err and "consent" not in err.lower() and "Sign in" not in err:
                break
            time.sleep(5 * (attempt + 1))
    return {"_err": err}


for line in open(sys.argv[1], encoding="utf-8"):
    line = line.split("#")[0].split()
    if not line:
        continue
    cid = line[0]
    d = fetch(cid)
    if "_err" in d:
        print("ERR", cid, d["_err"]); continue
    q = [e for e in d.get("entries") or [] if (e.get("view_count") or 0) >= 70000 and (e.get("duration") or 0) >= 90]
    q.sort(key=lambda e: -e["view_count"])
    print(f"{len(q):3d}\t{cid}\t{line[1] if len(line)>1 else ''}\t{d.get('channel')}\t{d.get('uploader_id')}\tsubs={d.get('channel_follower_count')}\tn={len(d.get('entries') or [])} :: "
          + " || ".join((e.get("title") or "")[:24] for e in q[:2]))
