# Build data/videos.json from channel /videos tabs via yt-dlp (metadata only, no downloads).
# usage: py -I videos_build.py
import sys, json, subprocess, os
from concurrent.futures import ThreadPoolExecutor

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "videos.json")
RAW = os.path.join(ROOT, "data", "videos_raw")  # cached per-channel JSON
os.makedirs(RAW, exist_ok=True)

# (channel_id, max_videos, lang) - lang = channel main language/audience (manual)
CHANNELS = [
    ("UCDdx9WdeWOywPL27NaIavuA", 40, "zh"),  # 曲奇放克 @kookiefunk
    ("UC5nTm5r59RB7jocKYDDlzuw", 40, "zh"),  # 空罐王CankingSketch
    ("UC5BG_WCTqMrJP2m4feY1OBw", 40, "zh"),  # Nuomi諾米
    ("UCGs_cktFPCgN8ggJJVon84g", 40, "zh"),  # ami.moment
    ("UCiGAHTgv8_KFrWfvqftwfNQ", 25, "zh"),  # 愛麗絲氛圍插畫 fernweh illustration
    ("UCkyotJ5kzn3eLOlOdVDvWOA", 25, "zh"),  # Kayline Liu
    ("UCLwTcif0ooLQ7X6uctZcnOg", 25, "zh"),  # 屯門畫室 Tuen Mun Studio
    ("UCIKVN8LKD5uYaWtJ1426wrA", 25, "zh"),  # 塗塗畫畫
    ("UCg_vGObqiALrRfUC2orrDPQ", 25, "zh"),  # 乔老师素描
    ("UCeVBJYkySOkubq4vyZ_OhQg", 25, "zh"),  # 上平素描教程
    ("UCEswKU_uIMQmxbuhaMKpWRQ", 25, "zh"),  # 一川水彩教程
    ("UCuHn9FuN_NmFLKEPP69SOOw", 25, "zh"),  # YUANCHi
    ("UCXdOfvWrO1tYZqvTBe6AHbw", 25, "zh"),  # Rokku小鎖
    ("UCKiyWJs-ObPAcV1lX2vU4Iw", 25, "zh"),  # KIMU ART 一起畫畫
    ("UC3Ea6H5tCT3Kpahltnh6Q6g", 25, "zh"),  # 插畫觀測室
    ("UCkALFJFYajyP7vaNe0Q6m1Q", 25, "zh"),  # 劣质罐头Kanzume
    ("UCKs9Kn5yAYm32dqIqnFI_og", 25, "zh"),  # 鬼画连篇指挥部
    ("UCT6FJRaarqAjXESF4_dQV7w", 25, "zh"),  # 水心彩繪花園 Lan S. Art Studio
    ("UCVJ5hHQMXBiRwNv394EOj_w", 25, "en"),  # Art with Flo
    ("UCSp8aQzVc7PnjEt72MXpwew", 25, "en"),  # Valerie Lin
    ("UCHu2KNu6TtJ0p4hpSW7Yv7Q", 25, "en"),  # Jazza
    ("UCNNOvB507MRfny7Jcv8MmOw", 25, "en"),  # SamDoesArts
    ("UCOJ6G6WHidZWJWxN3IM8DPA", 25, "en"),  # Natasha Elle
    ("UChfjFIaQtd514PWnPzfj8xg", 25, "en"),  # Brooke Glaser
    ("UCh-ArhaGOqFsBPrR2yQd42w", 25, "en"),  # Ten Hundred
    ("UCHm9SiOLG8UoBT8STWY5mVA", 25, "en"),  # Jay Lee Painting
    ("UCPiQ_mEXdEbB-3Yhiq7gq5w", 25, "ja"),  # Watercolor by Shibasaki
    ("UCqGhYy5IwoKZB5vGouFA_Sw", 25, "en"),  # Izzy Webber Art
    ("UCBARESDB1dvUXUHZwIVHUdw", 25, "en"),  # DrawingWiffWaffles
    ("UCWHCLOzW54CpIwbN55CQfFw", 25, "en"),  # Jana Polak
    # --- batch 2: user-named ---
    ("UCfFEIysDpjGJDOxgEwAZu4w", 40, "zh"),  # Krenz's Artwork (KK魔法學院官方頻道)
    ("UCqRahK0MDsNVAWe5my4GF6Q", 40, "zh"),  # ZUDartS Lee
    ("UCWwGJ8ZBi0FZsbN4yJSEZzw", 40, "zh"),  # 駿恆Antilousart
    # --- batch 2: zh ---
    ("UCjTaf9qM3KzWQsXtJIGPHyA", 25, "zh"),  # 抖抖村
    ("UC76L9GNGVX0w-zJVbVoa60Q", 25, "zh"),  # 畫畫La! Draw with Lala
    ("UCKwPZd7dyWw0eYY08o6mT3w", 25, "zh"),  # 檸檬酸姐姐
    ("UCkpQiPVu7QcuFhf3KdaFCJA", 25, "zh"),  # 用腳板绘插画
    ("UCQ9FRBZmxoLG5lxX3Zpg_Lg", 25, "zh"),  # 齊齊嚟畫畫 Draw Something HK
    ("UCZxfxIxFme8PF8OTqGxDgMQ", 25, "zh"),  # 柯小逸
    ("UCGg4WK_mM6keAtq6SFzyeSw", 25, "zh"),  # 水彩咖啡廳 - Eric
    ("UC7du8nCTdfG9gwaa8jyv91w", 25, "zh"),  # BardX繪畫生活會話世界
    ("UC_CP3f_WaSRAMbHyssOe57g", 25, "zh"),  # 叶子Msyemin
    ("UC6J4gyG5Xv6bQZubKRsZnXw", 25, "zh"),  # Steven Tang Art (廣東話)
    ("UCxV7IHIsq-5tonbeeUnGG8Q", 25, "zh"),  # 贝大大Xibei Liu
    ("UCinly6oBtteEBXFwojyGetQ", 25, "zh"),  # 有点艺思哦
    ("UCzqgJb7k_bVf4EAlkNthYAQ", 25, "zh"),  # Ksr桑
    ("UCrX8x1BjVXe5PqhKO8U4QFw", 25, "zh"),  # YuNikDraw
    ("UC8ki69Qzkp2mfGtQeeuH42g", 25, "zh"),  # クロネコ翼 Tsubasa (Chinese-language content)
    ("UCJKEZRjPSUy9QWIkbt5sGaQ", 25, "zh"),  # 杨将
    ("UCAOcEe0D7UmTanyshjMRYQQ", 25, "zh"),  # 柠萌
    ("UCp84Aav5cNA4TpADWzeFJJg", 25, "zh"),  # 佳秋书画工作室
    ("UCTXU0jG-BbG9ISBfRHcIzQA", 25, "zh"),  # 漫漫話畫
    ("UC6zRU4-i0kaTSGsU60HZ1hw", 25, "zh"),  # 水墨丹青
    ("UCcUF8cGseDFacJcHZpzdg3A", 25, "zh"),  # Winnie Tu
    ("UCphc87oABL1Nt8SbYhnBbJw", 25, "zh"),  # Tsun Studio (廣東話)
    ("UCqNQivkJKAWZmWTKcbuj-eg", 25, "zh"),  # Comic Black Rainbow黑虹
    ("UCsTSO7LN3_l-KhyNPRuaXSA", 25, "zh"),  # WatsonLai Art
    ("UC_ej9BNDk54bSsWNHyFWRUA", 25, "zh"),  # TstNemo Arts
    ("UCagMyeOwiiCvknElRC0_cGQ", 25, "zh"),  # Kilin Usagi Ch. 兔兔希凛
    ("UCL5aHsRG1frSJLMiYsJplsw", 25, "zh"),  # 沒轉外框的學藝股長
    ("UCSdHtaWRJrcTr1-4oWE8JBg", 25, "zh"),  # 說哈設計 Show Hand Design
    ("UCCgwXXMgRkr1OINfxr-TVqw", 25, "zh"),  # 吉娜吉普賽ginagypsy
    ("UCEW2pahdlHYZ0EhPv4XPYFQ", 25, "zh"),  # Faber-Castell Taiwan
    ("UCD114v8IMP5HWSUXrIJlJuQ", 25, "zh"),  # 孫沁岳 (manga/mangaka commentary)
    # --- batch 2: ja ---
    ("UCCiOsYX3Q3wtgvtep-x_yjA", 25, "ja"),  # さいとうなおき2
    ("UCAcGenBoh-mXpufzPtNh0hg", 25, "ja"),  # hide channel
    ("UCd76oqcgFGKUOpyB-1Hmndw", 25, "ja"),  # SS manga diary-慎本 真-
    ("UCuSRzuQayUyETYvmE-78eVQ", 25, "ja"),  # なつめさんち
    ("UCOp2E63vw8m2ChLdvZ_fYYw", 25, "ja"),  # かかげ
    ("UCg7aL_drCGzlPCrV6Hys_-w", 25, "ja"),  # 焼まゆるのお絵かきちゃんねる
    ("UCS-3SzKRe7Ccw2w1KCJFYMw", 25, "ja"),  # Neg Illustration
    ("UChTGSVnVKxkuuss6DpcKH5g", 25, "ja"),  # Haru はるアトリエ
    ("UC2GS74txP1QN_pa3Svh1uHA", 25, "ja"),  # kaiteki ART
    ("UChpVEyd-1uH83UAteImbZgA", 25, "ja"),  # uniatelier
    ("UCp9hTcWw62un10cM-CvK9BQ", 25, "ja"),  # ハミタ
    ("UCB8gUdHweo--1aou95RQvQw", 25, "ja"),  # お絵かき講座パルミー【公式】
    ("UCA0g_xvZWxDbfjNomg3GZig", 25, "ja"),  # taka-ciao
    ("UCY_xV9bTztu6BBJGJuSr5zA", 25, "ja"),  # KYOSUKE MARUYAMA【漫画家】
    ("UCPim9DvMsKIOFayfFY96MSQ", 25, "ja"),  # COLOR FACTORY
    ("UCFIbL8vBsf3DM3wGOp5kVfQ", 25, "ja"),  # 千葉コズエ
    ("UC40Q4L2vd-zc9ucdsMHm83A", 25, "ja"),  # 水視ずみ
    ("UCNDlQMiJb56Zns6V8T-kutw", 25, "ja"),  # 描乃EMO
    ("UC2rXWNBT_YT-i197ia7slXQ", 25, "ja"),  # 【イラスト講座】たか
    ("UCcbZ1ZpfR2UjU9FSrjAXtZg", 25, "ja"),  # へんてこ画塾
    ("UCdIyiKDeQyloJWOUXsHqUkQ", 25, "ja"),  # 稲妻しぃ
    # --- batch 2: en ---
    ("UCyPUBwc9IQl2FZZa0_Tn32Q", 25, "en"),  # SLEW
    ("UC4SwwK7ooyuDrmBROndfRXw", 25, "en"),  # kuroshiro
    ("UCM55RjebjSevVWPnj2LEymw", 25, "en"),  # viyaura
    ("UCpJU5mN3mv6VJCDb-1k7PAA", 25, "en"),  # pikat
    ("UCM58aXNq0HvzVFJ43HHBqjQ", 25, "en"),  # oridays
    ("UC_wJGmcWEZwe_WwFdsokRDg", 25, "en"),  # Skynix Art
    ("UClM2LuQ1q5WEc23462tQzBg", 25, "en"),  # Proko
    ("UCnzCSbvTWDvty7Hr9Ind4ow", 25, "en"),  # Draw like a Sir
    ("UCpU6wzwKXR2BQnd9nBdlIXw", 25, "en"),  # NIRO
    ("UCLMkh2PYXpQh52d3m2bzNNA", 25, "en"),  # KeshArt
    ("UCLEVrhumRsK67JkP3G4w5cQ", 25, "en"),  # Ross Draws
    ("UCmRUWE1s-M5TR0Ykn1dzkWw", 25, "en"),  # Aka
    ("UCD4XIm3ZFhT72WjqhIXMN9w", 25, "en"),  # LavenderTowne
    ("UChIHYCXYpUsHY6Wjk03C_uQ", 25, "en"),  # Love2DrawManga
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
    data = list(ex.map(fetch, [c[0] for c in CHANNELS]))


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
for (cid, cap, lang), d in zip(CHANNELS, data):
    if not d:
        continue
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
                     "ts": as_int(f.get("timestamp")), "lang": lang})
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
