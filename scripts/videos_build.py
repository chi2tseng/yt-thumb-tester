# Build data/videos.json from channel /videos tabs via yt-dlp (metadata only, no downloads).
# usage: py -I videos_build.py
import sys, json, subprocess, os
from concurrent.futures import ThreadPoolExecutor

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "videos.json")
RAW = os.path.join(ROOT, "data", "videos_raw")  # cached per-channel JSON
os.makedirs(RAW, exist_ok=True)

# (channel_id, priority) - priority channels may contribute up to 40 videos
CHANNELS = [
    ("UCDdx9WdeWOywPL27NaIavuA", True),   # 曲奇放克 @kookiefunk
    ("UC5nTm5r59RB7jocKYDDlzuw", True),   # 空罐王CankingSketch
    ("UC5BG_WCTqMrJP2m4feY1OBw", True),   # Nuomi諾米
    ("UCGs_cktFPCgN8ggJJVon84g", True),   # ami.moment
    # --- Chinese drawing / illustration / art channels ---
    ("UCiGAHTgv8_KFrWfvqftwfNQ", False),  # 愛麗絲氛圍插畫 fernweh illustration
    ("UCkyotJ5kzn3eLOlOdVDvWOA", False),  # Kayline Liu
    ("UCLwTcif0ooLQ7X6uctZcnOg", False),  # 屯門畫室 Tuen Mun Studio
    ("UCIKVN8LKD5uYaWtJ1426wrA", False),  # 塗塗畫畫
    ("UCg_vGObqiALrRfUC2orrDPQ", False),  # 乔老师素描
    ("UCeVBJYkySOkubq4vyZ_OhQg", False),  # 上平素描教程
    ("UCEswKU_uIMQmxbuhaMKpWRQ", False),  # 一川水彩教程
    ("UCuHn9FuN_NmFLKEPP69SOOw", False),  # YUANCHi
    ("UCXdOfvWrO1tYZqvTBe6AHbw", False),  # Rokku小鎖
    ("UCKiyWJs-ObPAcV1lX2vU4Iw", False),  # KIMU ART 一起畫畫
    ("UC3Ea6H5tCT3Kpahltnh6Q6g", False),  # 插畫觀測室
    ("UCkALFJFYajyP7vaNe0Q6m1Q", False),  # 劣质罐头Kanzume
    ("UCKs9Kn5yAYm32dqIqnFI_og", False),  # 鬼画连篇指挥部
    ("UCT6FJRaarqAjXESF4_dQV7w", False),  # 水心彩繪花園 Lan S. Art Studio
    # --- English art channels ---
    ("UCVJ5hHQMXBiRwNv394EOj_w", False),  # Art with Flo
    ("UCSp8aQzVc7PnjEt72MXpwew", False),  # Valerie Lin
    ("UCHu2KNu6TtJ0p4hpSW7Yv7Q", False),  # Jazza
    ("UCNNOvB507MRfny7Jcv8MmOw", False),  # SamDoesArts
    ("UCOJ6G6WHidZWJWxN3IM8DPA", False),  # Natasha Elle
    ("UChfjFIaQtd514PWnPzfj8xg", False),  # Brooke Glaser
    ("UCh-ArhaGOqFsBPrR2yQd42w", False),  # Ten Hundred
    ("UCHm9SiOLG8UoBT8STWY5mVA", False),  # Jay Lee Painting
    ("UCPiQ_mEXdEbB-3Yhiq7gq5w", False),  # Watercolor by Shibasaki
    ("UCqGhYy5IwoKZB5vGouFA_Sw", False),  # Izzy Webber Art
    ("UCBARESDB1dvUXUHZwIVHUdw", False),  # DrawingWiffWaffles
    ("UCWHCLOzW54CpIwbN55CQfFw", False),  # Jana Polak
]
MIN_VIEWS, MIN_DUR = 70000, 90


def fetch(cid):
    path = os.path.join(RAW, cid + ".json")
    if os.path.exists(path) and os.path.getsize(path) > 100:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    p = subprocess.run(["py", "-m", "yt_dlp", "--flat-playlist", "--dump-single-json",
                        "--extractor-args", "youtubetab:approximate_date",
                        f"https://www.youtube.com/channel/{cid}/videos"],
                       capture_output=True, encoding="utf-8", errors="replace")
    if p.returncode != 0 or not p.stdout.strip():
        print("FAIL", cid, p.stderr.strip()[-200:])
        return None
    d = json.loads(p.stdout)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
    return d


def avatar(d):
    th = d.get("thumbnails") or []
    for t in th:
        if t.get("id") == "avatar_uncropped" and t.get("url", "").startswith("https"):
            return t["url"]
    # fallback: square thumbnail (width == height)
    sq = [t for t in th if t.get("width") and t.get("width") == t.get("height")]
    if sq:
        return max(sq, key=lambda t: t["width"])["url"]
    return None


def as_int(v):
    return int(v) if isinstance(v, (int, float)) else None


with ThreadPoolExecutor(6) as ex:
    data = list(ex.map(fetch, [c for c, _ in CHANNELS]))


# ---- selection + enrichment (appended into videos_build.py) ----
# Flat-playlist values are rounded ("877K") and titles may be auto-translated,
# so each candidate is re-read with a full (no-download) extraction for the
# original title, exact view_count, duration and upload timestamp.
VRAW = os.path.join(ROOT, "data", "videos_raw", "v")
os.makedirs(VRAW, exist_ok=True)


USE_FULL = os.environ.get("VIDEOS_FULL") == "1"  # full extraction only if explicitly enabled


def oembed_title(vid):
    """Original-language title via YouTube oEmbed (flat titles may be auto-translated)."""
    import urllib.request, urllib.parse
    path = os.path.join(VRAW, vid + ".oembed.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f).get("title")
    u = "https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote(
        f"https://www.youtube.com/watch?v={vid}", safe="")
    try:
        with urllib.request.urlopen(u, timeout=20) as r:
            j = json.loads(r.read().decode("utf-8"))
    except Exception:
        return None
    with open(path, "w", encoding="utf-8") as f:
        json.dump(j, f, ensure_ascii=False)
    return j.get("title")


def fetch_video(vid):
    path = os.path.join(VRAW, vid + ".json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    if not USE_FULL:
        return None
    p = subprocess.run(["py", "-m", "yt_dlp", "--skip-download", "-j", "--no-warnings",
                        f"https://www.youtube.com/watch?v={vid}"],
                       capture_output=True, encoding="utf-8", errors="replace")
    if p.returncode != 0 or not p.stdout.strip():
        return None  # e.g. YouTube bot check; caller falls back to oEmbed + flat values
    full = json.loads(p.stdout)
    keep = {k: full.get(k) for k in ("id", "title", "view_count", "duration", "timestamp",
                                     "channel", "uploader_id", "channel_id", "live_status")}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(keep, f, ensure_ascii=False)
    return keep


out, seen, failed, approx = [], set(), 0, []
for (cid, prio), d in zip(CHANNELS, data):
    if not d:
        continue
    cap = 40 if prio else 25
    name = d.get("channel") or d.get("uploader")
    handle = d.get("uploader_id")
    handle = handle if handle and handle.startswith("@") else None
    av, subs = avatar(d), as_int(d.get("channel_follower_count"))
    cands, flat = [], {}
    for e in d.get("entries") or []:
        flat[e.get("id")] = e
        vid = e.get("id")
        v, dur = as_int(e.get("view_count")), as_int(e.get("duration"))
        if not vid or len(vid) != 11 or vid in seen or v is None or dur is None:
            continue
        if v >= MIN_VIEWS * 0.98 and dur >= MIN_DUR - 2:
            cands.append((v, vid))
    cands.sort(reverse=True)
    cands = [vid for _, vid in cands[: cap + 8]]
    with ThreadPoolExecutor(8) as ex:
        fulls = list(ex.map(fetch_video, cands))
    rows = []
    for vid, f in zip(cands, fulls):
        if not f:
            # fallback: flat-playlist numbers (views rounded, ts approximate) + oEmbed title
            e = flat[vid]
            t = oembed_title(vid)
            if not t:
                failed += 1
                continue
            f = {"title": t, "view_count": e.get("view_count"), "duration": e.get("duration"),
                 "timestamp": e.get("timestamp")}
            approx.append(vid)
        title = (f.get("title") or "").strip()
        v, dur = as_int(f.get("view_count")), as_int(f.get("duration"))
        if not title or v is None or dur is None or v < MIN_VIEWS or dur < MIN_DUR:
            continue
        if f.get("live_status") not in (None, "not_live", "was_live"):
            continue
        rows.append({"id": vid, "title": title, "channel": name, "handle": handle,
                     "avatar": av, "subs": subs, "views": v, "duration": dur,
                     "ts": as_int(f.get("timestamp"))})
    rows.sort(key=lambda r: -r["views"])
    rows = rows[:cap]
    seen.update(r["id"] for r in rows)
    print(f"{name}\t{handle}\tsubs={subs}\tkept={len(rows)}\tcands={len(cands)}")
    out.extend(rows)

with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    json.dump(out, f, ensure_ascii=False, indent=1)
kept_ids = {r["id"] for r in out}
with open(os.path.join(RAW, "approx_ids.txt"), "w", encoding="utf-8") as f:
    f.write(chr(10).join(v for v in approx if v in kept_ids))
print("approx (flat values)", sum(v in kept_ids for v in approx))
print("TOTAL", len(out), "channels", len({r["channel"] for r in out}), "enrich_failed", failed)
