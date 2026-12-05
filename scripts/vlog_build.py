# Build data/videos_vlog.json + data/shorts_vlog.json: travel / vlog channels (category "vlog").
# Flat /videos + /shorts scans cached in data/vlog_raw/; original titles via oEmbed (flat titles get auto-translated).
# usage: py -I vlog_build.py
import sys, os, json, re, time, subprocess, urllib.request, urllib.parse, urllib.error
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "vlog_raw"); OE = os.path.join(RAW, "oe")
os.makedirs(OE, exist_ok=True)
MIN_VIEWS, MIN_DUR, CAP_V, CAP_S = 70000, 90, 30, 15
# title filters for channels that mix travel with other content
ZH = r"旅|遊|[Vv]log|VLOG|日本|東京|大阪|京都|北海道|沖繩|九州|韓國|首爾|釜山|泰國|曼谷|歐洲|美國|紐約|出國|國外|飯店|機場|自由行|環島|一日遊|杜拜|卡達|埃及|菲律賓|越南|香港|澳門|新加坡|巴黎|倫敦|義大利|瑞士|冰島|澳洲"
JA = r"旅|[Vv]log|VLOG|観光|ホテル|温泉|韓国|台湾|海外|トラベル|散歩|ソウル|京都|沖縄|北海道"
EN = r"(?i)travel|trip|vlog|days? in|japan|korea|tokyo|seoul|europe|italy|paris|thailand|bali|iceland"

# (channel_id, lang[, title regex])
CHANNELS = [
    # zh
    ("UCN8HCR0cBgHtacP_inUsuCg", "zh"),  # 老辣妹
    ("UCnaBc_rvFuhu9eviG2mjryQ", "zh"),  # Mei Time
    ("UCzu9AuzG-yGPZ_KDQkvqHTg", "zh"),  # G先生的日本旅居生活vlog
    ("UCWeBdGB3GyRRJfoGPJ46-_Q", "zh"),  # 林宣 Xuan Lin
    ("UCkx0y73yw5noGmEMQOQL_CA", "zh"),  # 2A夫妻
    ("UCFyLDTNIti6yeSSPkGaGT9g", "zh"),  # 尼莫NEMO
    ("UCjjQjnX5kfPx5XxJINE5W-A", "zh"),  # 進藤喜彥 Yoziness
    ("UCmArFxfDybtCbo0Fa0Z2xxA", "zh"),  # 壹加壹
    ("UCzfNj5-UEvxOBErW2S3_bSg", "zh"),  # 吉田社長 Japan TV
    ("UCpZa7ZTWZd5S98nG61xltWw", "zh"),  # LoLoFu 傅樂樂
    ("UCangQUK41PvVr608Zwnv86A", "zh"),  # 徐海莉 Hailey
    ("UCYAGgbcPzZ1Ov4ZUmWHhR_w", "zh"),  # 憂娘駕駛Outdoor
    ("UCvfsPTQac3tjSZlf8K2zo5A", "zh"),  # 老魚
    ("UCEt1Ef_TQfkaEmjRmOWiFog", "zh"),  # Allan Su
    ("UCTT5gtQU5rX8sUQnZaBqiVw", "zh"),  # 金魚腦Goldfish Brain
    ("UCbIJeyl_va8MG2xx0q4Uobg", "zh", ZH),  # HOOK (travel only)
    ("UCPRWWKG0VkBA0Pqa4Jr5j0Q", "zh", ZH),  # Joeman (travel only)
    ("UCAfcy122TZHqDQMMAwfbvBQ", "zh", ZH),  # 見習網美小吳
    ("UC4pDkJ8bTshNWGWBJ-hTXJA", "zh"),  # 山步五時
    ("UC3oNUKvGDOdTtyIRtR6HEiA", "zh", ZH),  # Kiki & May 隨意吃樂部
    ("UCRm_PQqRwiwA7g8bqCoPH9A", "zh", ZH),  # 一隻阿圓
    ("UC3EwIHkO4dbYoTz2njNSBTA", "zh"),  # R榮
    ("UCVjmBo22Mimyc4NR4Nz89MA", "zh", ZH),  # 錫蘭Ceylan
    ("UCPw76ExYXVhNyCFM-rHVadg", "zh", ZH),  # 鼻妹Bimay
    ("UClMWDYjHyPCd2x90W58x0lA", "zh", ZH),  # Alf 奧菠
    ("UCJPcnheiqkfK-v61Fq_fuxw", "zh", ZH),  # Loot2魯特
    ("UChdJctN_2Vpl15-P47b0A0g", "zh", ZH),  # 阿仁愛吃綠豆湯
    ("UCSRA2BRDIWhKojNorNEY0Jg", "zh"),  # 卡特Kart
    ("UC_Q-waelnYuYUbLD98s-Nmg", "zh"),  # 荒野艾客Wild Adventurer
    ("UCQrHodb5bP9pHoEKeOcdirA", "zh"),  # 里歐愛旅遊
    ("UCTdYKJvB7wIhULzp6RL-p2Q", "zh", ZH),  # 米苔苜MiTaiMu
    ("UC3bJoq2DlK7Fv4D2oM7BxDw", "zh"),  # Slow Down Travel 減速旅行
    ("UCHx9e4PCXdkoFjXGk-tCsig", "zh"),  # Joeyful Joey 豚長
    ("UCAe6yt5CHr8OZlQEV_8zaIA", "zh", ZH),  # 貝蒂在瑞典
    ("UCcb9sv2FqHXxUvzW6mxitAA", "zh"),  # 安迪生拍拍走
    ("UCF3AvN8MyQXgW2jb9Hvltzg", "zh"),  # 溫蒂老師的旅遊筆記
    ("UC18jDfM8UIqYfrYGJNStUag", "zh", ZH),  # 肥波開吃啦
    ("UCfpRvYBWj1jwjXrKhs3abPg", "zh", ZH),  # 栗鼠 Life@台灣
    # ja
    ("UC1EB8moGYdkoZQfWHjh7Ivw", "ja", JA),  # ぽんぽこちゃんねる
    ("UCCO_itOx-wopeBohj5oPkzg", "ja", JA),  # ひまひまチャンネル
    ("UCX23v0voDwuLdlF7kNbfZFA", "ja", JA),  # こつぶちゃんねる
    ("UCOo5z8jJNnsXLwZI_xc7v4w", "ja", JA),  # よしみ子のおひとり様ライフ
    ("UCT_ezglruxBpVYGA89BwKRw", "ja"),  # bien旅行
    ("UCLFbYX_DO2oDnI2ZgyIA18g", "ja"),  # ゼロイチトリップ
    ("UCxDQRSN7cYjdK-YuJcrMDwQ", "ja"),  # Yuitabi
    ("UCFCss966EI5ubODfAWj10Pg", "ja", JA),  # かっぱちゃんねる
    ("UCHwovXEUwMQED3sZcneA1sg", "ja", JA),  # すず 스즈
    ("UCjkdpmFmT9YKOgZVIM9N-pA", "ja", JA),  # rina
    ("UCr7hSJihsm_eJqR_3phNKQQ", "ja"),  # Dream Ami / AMILOG
    ("UCuDdJRJ6qR-wGILbpq-FXCw", "ja"),  # スーツ 旅行 / Suit Travel
    ("UCPBH2bIHXIijK8BwumQyRiQ", "ja"),  # やまももちゃんねるつ
    ("UCNHqosTdwFPSK5OQsjFoS5g", "ja"),  # Kan & Aki's CHANNEL
    ("UCYnoZ1SC1yT1cgSDRpe8gxQ", "ja"),  # Amaneあまね
    ("UCJxR4ILfQ4i1ltqVkvBnXeQ", "ja"),  # ゆーみートラベル CH
    ("UCg9rnGrVKrBKPvrt9RtVJ2Q", "ja"),  # 【旅行Vlog】ハルデイリー
    ("UClJQeZaXmlD5a8XK_vb8-hA", "ja"),  # つーさんとゆっぴ
    # en
    ("UCu1bU86aAq0fRuvi7GCEW_Q", "en", EN),  # camy vlog
    ("UCpsivHVNaBnIAPhkLBZcWQg", "en"),  # Zane Travel
    ("UCz9F9eEkt2KcLXZt--M6vjA", "en", EN),  # Breanna Quan
    ("UCEtkDdEZ0D8BiYnDRIHqYnQ", "en"),  # Trip Insight
    ("UCbdYlWYaDQmhDmtjCXzvlVg", "en", EN),  # Kalani James Lenehan
    ("UCCg-8XaLD8SGrXGwv7TWphQ", "en", EN),  # Rhett and Claire
    ("UCPPfk_xU1vhNvecfW1gXUNg", "en"),  # Angelica & Aileen Wanders
    ("UCTCIjZwdlA8mMl9MvZnxUWQ", "en"),  # Follow Me Away
    ("UCfQx-K9zBExhMLfKQmXBxJg", "en", EN),  # Sam and Victor
    ("UCYT2pUSrIPedmg5HnGeuhKQ", "en", EN),  # kchovlogs
    ("UCpbClyFMuJQJJH7skfiVeQg", "en", EN),  # Ryan Shirley
    ("UCRzaLTMGrECyGkjjuT9OFwQ", "en"),  # Maibaru Travel
    ("UCbrFaFMIn_3EAXmDFLtta5w", "en"),  # Unique Japan Travel
    ("UCTHYY67h1uyqL5TN5CB957g", "en"),  # Kyle Kotajarvi
    ("UCYoNeJRnYGcReuBatFl83Cw", "en"),  # heyitsmindy
    ("UCETIvuUwho7qMJpr_H366Bw", "en"),  # kate elisabeth
    ("UCrEydAOQUSi9JMa8Lpwridg", "en"),  # Jacob Nordin
    ("UCvaslozYkHmrCU-vUaXZ9SQ", "en"),  # Christine Le
]


def ytdlp(url, path, end):
    if os.path.exists(path) and os.path.getsize(path) > 100:
        return open(path, encoding="utf-8").read()
    out = ""
    for attempt in range(3):
        p = subprocess.run(["py", "-m", "yt_dlp", "--ignore-config", "--no-update", "--flat-playlist", "--dump-single-json",
                            "--playlist-end", str(end), "--extractor-args", "youtubetab:approximate_date", url], capture_output=True)
        out = p.stdout.decode("utf-8", "replace")
        if out.strip():
            break
        time.sleep(5 * (attempt + 1))
    open(path, "w", encoding="utf-8").write(out)
    return out


def oembed(vid):
    path = os.path.join(OE, vid + ".json")
    if os.path.exists(path):
        return json.load(open(path, encoding="utf-8")).get("title")
    u = "https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote(f"https://www.youtube.com/watch?v={vid}", safe="")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(u, timeout=20) as r:
                j = json.loads(r.read().decode("utf-8"))
            json.dump(j, open(path, "w", encoding="utf-8"), ensure_ascii=False)
            time.sleep(0.5)
            return j.get("title")
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 404):
                return None
            time.sleep(5 * (attempt + 1))
        except Exception:
            time.sleep(5 * (attempt + 1))
    return None


def avatar(d):
    th = d.get("thumbnails") or []
    for t in th:
        if t.get("id") == "avatar_uncropped" and t.get("url", "").startswith("https"):
            return t["url"]
    sq = [t for t in th if t.get("width") and t.get("width") == t.get("height")]
    return max(sq, key=lambda t: t["width"])["url"] if sq else None


def scan(c):
    cid = c[0]
    v = ytdlp(f"https://www.youtube.com/channel/{cid}/videos", os.path.join(RAW, f"v_{cid}.json"), 250)
    s = ytdlp(f"https://www.youtube.com/channel/{cid}/shorts", os.path.join(RAW, f"s_{cid}.json"), 150)
    return v, s


with ThreadPoolExecutor(4) as ex:
    scans = list(ex.map(scan, CHANNELS))

vids, shorts = [], []
for (cid, lang, *rx), (vj, sj) in zip(CHANNELS, scans):
    rx = rx[0] if rx else None
    ok = lambda t: t and t.strip() and (not rx or re.search(rx, t))
    try:
        d = json.loads(vj)
    except Exception:
        print("FAIL", cid); continue
    name, handle, subs, av = d.get("channel"), d.get("uploader_id"), d.get("channel_follower_count"), avatar(d)
    ents = [e for e in d.get("entries") or [] if isinstance(e.get("id"), str) and len(e["id"]) == 11
            and isinstance(e.get("view_count"), int) and e["view_count"] >= MIN_VIEWS
            and isinstance(e.get("duration"), (int, float)) and e["duration"] >= MIN_DUR]
    top = sorted(ents, key=lambda e: -e["view_count"])
    chosen, ids = [], set()
    for pool, n in ((top, 20), (ents, CAP_V + 6), (top, CAP_V + 20 if rx else 0)):  # mostly top-viewed, rest newest
        for e in pool:
            if len(chosen) >= n: break
            if e["id"] not in ids: chosen.append(e); ids.add(e["id"])
    with ThreadPoolExecutor(3) as ex:
        titles = list(ex.map(oembed, [e["id"] for e in chosen]))
    rows = [{"id": e["id"], "title": t.strip(), "channel": name, "handle": handle, "avatar": av, "subs": subs,
             "views": int(e["view_count"]), "duration": int(e["duration"]),
             "ts": int(e["timestamp"]) if isinstance(e.get("timestamp"), (int, float)) else None, "lang": lang, "cat": "vlog"}
            for e, t in zip(chosen, titles) if ok(t)][:CAP_V]
    oe = [os.path.join(OE, r["id"] + ".json") for r in rows]
    orig = next((json.load(open(f, encoding="utf-8")).get("author_name") for f in oe if os.path.exists(f)), None)
    if orig:  # flat-playlist channel names can be auto-translated; oEmbed keeps the original
        name = orig
        for r in rows: r["channel"] = name
    vids.extend(rows)
    try:
        se = json.loads(sj).get("entries") or []
    except Exception:
        se = []
    st = sorted([s for s in se if isinstance(s.get("view_count"), int) and s["view_count"] >= MIN_VIEWS
                 and re.fullmatch(r"[\w-]{11}", s.get("id") or "")], key=lambda s: -s["view_count"])[:CAP_S + (15 if rx else 2)]
    with ThreadPoolExecutor(3) as ex:
        stt = list(ex.map(oembed, [s["id"] for s in st]))
    srows = [{"id": s["id"], "title": t.strip(), "channel": name, "handle": handle, "views": s["view_count"], "lang": lang, "cat": "vlog"}
             for s, t in zip(st, stt) if ok(t)][:CAP_S]
    shorts.extend(srows)
    print(f"{lang}\t{name}\t{handle}\tsubs={subs}\tvideos={len(rows)}\tshorts={len(srows)}", flush=True)

json.dump(vids, open(os.path.join(ROOT, "data", "videos_vlog.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
json.dump(shorts, open(os.path.join(ROOT, "data", "shorts_vlog.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("TOTAL videos", len(vids), "shorts", len(shorts))
