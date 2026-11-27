# Build data/videos_add.json + data/shorts_add.json for NEW art/illustration/design channels.
# Long videos: cached /videos tab (add_screen.py -> data/add_raw/v_<cid>.json); original titles via oEmbed.
# Shorts: /shorts tab flat scan cached in data/add_raw/shorts/<cid>.jsonl.
# Never writes videos.json / shorts.json / channels.json / data/ch.
# usage: py -I add_build.py
import sys, os, json, re, time, subprocess, urllib.request, urllib.parse, urllib.error
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "add_raw")
OE = os.path.join(RAW, "oe"); SH = os.path.join(RAW, "shorts")
os.makedirs(OE, exist_ok=True); os.makedirs(SH, exist_ok=True)
MIN_VIEWS, MIN_DUR, CAP_V, CAP_S = 70000, 90, 25, 12

# (channel_id, lang, optional title regex filter)
CHANNELS = [
    ("UCL5aHsRG1frSJLMiYsJplsw", "zh", None),  # 沒轉外框的學藝股長 (already in videos.json; only new ids added)
    ("UCJmCH6G1fnRf3CTJk-PYHMg", "zh", None),  # 茶里
    ("UC7Lk1qy5OExqg_7OnkHwXrg", "zh", None),  # 隨意畫
    ("UCbAMrTIgsTiBDV2xF3uWtrA", "zh", None),  # 大雄畫裡話外
    ("UC_EkRraAnm6nYz_gvgzMz7g", "zh", None),  # 平面设计频道b-crossTV
    ("UCZGkVb6Omev86s-JsiYGeeg", "zh", None),  # night snow夜雪
    ("UCBrCC0kI3L8WqNBn6E2RMQg", "zh", None),  # YuChengHong
    ("UCDWUBcGZWKiLx-msx-mNeEg", "zh", None),  # 孫拓海Taku
    ("UCervcmswUQLW8BUJ8kBZoBg", "zh", None),  # Painting Stage
    ("UCWCrL_Whz00oQRQfmJVOZ3A", "zh", None),  # 藝術金鐘罩
    ("UCXQOg22KM_1dsbFs05uX1yw", "zh", r"色|设计|設計|构|構|绘|繪|画|畫|素描"),  # Aworkzon
    ("UCkQXbdeF1Sx5TaJ0o7VLz5Q", "zh", r"Illustrator|Photoshop|設計|繪|畫"),  # Bess Shiue
    ("UCg61vwuVRms9W4ZtBxChVsA", "zh", None),  # All One Art
    ("UCqerFtuc6nZ5NnJrsl0epww", "zh", None),  # 電繪狂 Pin2D
    ("UCDQxk3AtczRvd-EcBQwPOcA", "zh", None),  # 画师萌
    ("UCSReaRwLVfmcoOIo9BAVXbA", "zh", None),  # ArtistSiwei
    ("UCot4KWvZzBUY0q0o-bc9kzA", "zh", None),  # 蔡海晨美术
    ("UCenCrG_SWiwnZgaFzS-NA8A", "zh", None),  # 長腿馬繪畫工作室
    ("UCnx8BpQ6qVTla9T31kBvt6Q", "zh", None),  # Ariselin Design
    ("UC87x1Eb4qYM18ebixSV8ShQ", "zh", None),  # TomSu
    ("UCMKMbSvvhmN_QOCn5fgQXqQ", "zh", None),  # 張馨元
    ("UCLxccLQp92i4webioXrXzqw", "zh", None),  # 我愛簡筆畫
    ("UCYwbsXEMdnQVv6vZb-5GT8w", "zh", None),  # 設計師凱文 CreativeKev
    ("UCZoMSO9-AOjXrbnhFMYfJXw", "zh", None),  # ooohmygosh
    ("UC5kLuROP5xGdsUKZC7I11Xg", "zh", r"設計|UI|UX|Figma"),  # 設計師 Rex The Designer
    ("UCzGOeshV0ifeCyF4qc1W30A", "zh", None),  # Grey Liu Art
    # en
    ("UCKtu_JtQCY0yryIy6zK4ZCg", "en", None),  # Marc Brunet
    ("UCUQTqWAaSzhAKRanOpes1nA", "en", None),  # Sinix Design
    ("UC-b3c7kxa5vU-bnmaROgvog", "en", None),  # The Futur
    ("UCoeJKtPJLoIBqWq4o8TDLpA", "en", None),  # Satori Graphics
    ("UCIp9sEZiv36cDG7cEnrVU7Q", "en", None),  # Will Paterson
    ("UC5_awWGxcl0jQmVWfd_kJLQ", "en", None),  # Florent Farges
    ("UCyjTtXnpBEI45ssSmt_VKrA", "en", None),  # Mohammed Agbadi
    ("UCmRm1xtLIpBhuWjTyD411pA", "en", None),  # Trent Kaniuga
    ("UCThXXIyRxNGpn1qc3Gxs5lQ", "en", None),  # Lena Danya
    ("UCFCH0kQCWs-U5kBMRuUTaEQ", "en", None),  # Jordan Grimmer
    ("UCC_J48PF1BcUV6fmCBo2HKQ", "en", None),  # Paint Coach
    ("UCkMK-WJFcixvnKVJcx_9DQQ", "en", None),  # Victor Staris
    ("UCa8W2_uf81Ew6gYuw0VPSeA", "en", None),  # Juxtopposed
    ("UCR6MXpfFWbOpNlxuhWCBV_A", "en", None),  # Kole Jain
    ("UC5h2YiuUOAKhhs-VT4qAkdg", "en", None),  # Hardy Fowler
    ("UC64eec0UYHxflyEWgyZOvLA", "en", None),  # Gareth David Studio
    ("UCON_D83JvdS-AQ6ihiXELpw", "en", None),  # Jesse Nyberg
    ("UChRfwCIKYJI0jboUx87dJyQ", "en", None),  # Abi Connick
    ("UCqXz6MsBiyyVZBTvIKOlyUg", "en", None),  # YeeJ Chan
    # ja
    ("UC32HlZsC2tfbkDisSLnmM_A", "ja", None),  # えもこ
    ("UC-UJ0Mq4s4fKxGZod1NX-pQ", "ja", None),  # 高原さと
    ("UCWG-SpwlG1-61U8-tAU64LQ", "ja", None),  # 絵葉ましろ
    ("UCMYkm2w7pmc4wwJ1Ruq7n1A", "ja", None),  # Watercolor Kanta Harusaki
    ("UCoXdz9QP0rQkP9Qf4YaWu9w", "ja", None),  # 雷夏
    ("UC16oMU-Ykq7Zm8JcgLWjzew", "ja", None),  # ZRデザインラボ
    ("UCHPfTzszxxBC2whb9vWaHPg", "ja", None),  # いくしー
    ("UCWA9BhqjLcZBtWJZGLcAEDQ", "ja", None),  # 片桐剛
    ("UCI_c3vdFILO69IBw7iIyeew", "ja", None),  # よっしー先輩
    ("UCdhGzT9iqJrP0m7xRb7A6YQ", "ja", None),  # おてだま
    ("UCHXgFLFyqR-XqtxfTH3qiYA", "ja", None),  # ディープブリザード
    ("UCunH3a997TOmaHJ29hO-gsQ", "ja", None),  # しろくまななみん
    ("UCJD7afqPnPAMhZEwRD_x9dQ", "ja", None),  # MillkunTV
    ("UCAXiI6wcNLRXx7_IhwTB5RA", "ja", None),  # 雲丹
    ("UCarL7kAwPdJV7cOkml0ZBnA", "ja", None),  # rokochan
    ("UC8SUBFPWs-px4g-cV0cMCqg", "ja", None),  # Yukoring
    ("UCibTFR9rAzIsDIt7Ht6SnBA", "ja", None),  # とあるお茶
    ("UCkg2BRbE9F8QR9Ux4H1C_qQ", "ja", None),  # 小木曽誠
    ("UCCRjKnHPW6epKa1d7mAGHMw", "ja", None),  # 水彩チャンネル
]


def load(p):
    return json.load(open(p, encoding="utf-8"))


EX_V = {v["id"] for v in load(os.path.join(ROOT, "data", "videos.json"))}
EX_S = {v["id"] for v in load(os.path.join(ROOT, "data", "shorts.json"))}


def oembed(vid):
    path = os.path.join(OE, vid + ".json")
    if os.path.exists(path):
        return load(path).get("title")
    u = "https://www.youtube.com/oembed?format=json&url=" + urllib.parse.quote(f"https://www.youtube.com/watch?v={vid}", safe="")
    for attempt in range(3):
        try:
            with urllib.request.urlopen(u, timeout=20) as r:
                j = json.loads(r.read().decode("utf-8"))
            json.dump(j, open(path, "w", encoding="utf-8"), ensure_ascii=False)
            time.sleep(1)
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


def scan_shorts(cid):
    path = os.path.join(SH, cid + ".jsonl")
    if os.path.exists(path):
        return open(path, encoding="utf-8").read()
    out = ""
    for attempt in range(3):
        p = subprocess.run(["py", "-m", "yt_dlp", "--no-update", "--flat-playlist", "--dump-json", "--playlist-end", "300",
                            f"https://www.youtube.com/channel/{cid}/shorts"], capture_output=True)
        out = p.stdout.decode("utf-8", "replace")
        err = p.stderr.decode("utf-8", "replace")
        if out.strip() or "429" not in err:
            break
        time.sleep(5 * (attempt + 1))
    open(path, "w", encoding="utf-8").write(out)
    time.sleep(1)
    return out


vids, shorts, stats = [], [], []
for cid, lang, rx in CHANNELS:
    d = load(os.path.join(RAW, "v_" + cid + ".json"))
    name, handle, subs, av = d.get("channel"), d.get("uploader_id"), d.get("channel_follower_count"), avatar(d)
    if not (name and handle and handle.startswith("@") and isinstance(subs, int) and av):
        print("SKIP meta", cid, name, handle, subs); continue
    ents = [e for e in d.get("entries") or [] if isinstance(e.get("id"), str) and len(e["id"]) == 11]
    q = [e for e in ents if isinstance(e.get("view_count"), int) and e["view_count"] >= MIN_VIEWS
         and isinstance(e.get("duration"), (int, float)) and e["duration"] >= MIN_DUR
         and e.get("live_status") in (None, "not_live", "was_live") and e["id"] not in EX_V]
    top = sorted(q, key=lambda e: -e["view_count"])
    chosen, ids = [], set()
    # mix: 18 highest-viewed + newest qualifying up to cap (+6 spare for title filter/oEmbed failures)
    for pool, n in ((top, 18), (q, CAP_V), (top, CAP_V + 6)):
        for e in pool:
            if len(chosen) >= n:
                break
            if e["id"] not in ids:
                chosen.append(e); ids.add(e["id"])
    with ThreadPoolExecutor(2) as ex:
        titles = list(ex.map(oembed, [e["id"] for e in chosen]))
    rows = []
    for e, t in zip(chosen, titles):
        t = (t or "").strip()
        if not t or (rx and not re.search(rx, t)):
            continue
        rows.append({"id": e["id"], "title": t, "channel": name, "handle": handle, "avatar": av, "subs": subs,
                     "views": int(e["view_count"]), "duration": int(e["duration"]),
                     "ts": int(e["timestamp"]) if isinstance(e.get("timestamp"), (int, float)) else None, "lang": lang})
        if len(rows) >= CAP_V:
            break
    vids.extend(rows)
    srows = []
    for l in scan_shorts(cid).splitlines():
        try:
            s = json.loads(l)
        except Exception:
            continue
        sid, v = s.get("id"), s.get("view_count")
        if not (isinstance(sid, str) and re.fullmatch(r"[\w-]{11}", sid)) or sid in EX_S or not isinstance(v, int) or v < MIN_VIEWS:
            continue
        if "/shorts/" not in (s.get("url") or ""):
            continue
        srows.append((v, sid))
    srows.sort(reverse=True)
    srows = srows[:CAP_S + 3]
    with ThreadPoolExecutor(2) as ex:
        st = list(ex.map(oembed, [sid for _, sid in srows]))
    ks = 0
    for (v, sid), t in zip(srows, st):
        t = (t or "").strip()
        if not t or ks >= CAP_S or (rx and not re.search(rx, t)):
            continue
        shorts.append({"id": sid, "title": t, "channel": name, "handle": handle, "views": v, "lang": lang}); ks += 1
    stats.append((lang, name, handle, len(rows), ks))
    print(f"{lang}\t{name}\t{handle}\tsubs={subs}\tvideos={len(rows)}\tshorts={ks}", flush=True)

json.dump(vids, open(os.path.join(ROOT, "data", "videos_add.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
json.dump(shorts, open(os.path.join(ROOT, "data", "shorts_add.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("TOTAL videos", len(vids), "shorts", len(shorts), "channels", len(stats))
