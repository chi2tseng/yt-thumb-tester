# Channel pages for the travel-vlog channels: writes data/channels_vlog.json + data/ch/<key>.json,
# and fills missing subscriber counts in data/videos_vlog.json.
# Channel list = CHANNELS in vlog_build.py. Run vlog_build.py first (its en-pass scans give views/duration/ts).
# Titles: native-language pass (youtube:lang=zh-TW / ja); subs + banner from the channel page HTML.
# usage: py -I vlog_channels.py
import sys, os, json, re, ast, time, subprocess, urllib.request
from concurrent.futures import ThreadPoolExecutor
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data"); RAW = os.path.join(DATA, "vlog_raw"); FULL = os.path.join(RAW, "full")
os.makedirs(FULL, exist_ok=True); os.makedirs(os.path.join(DATA, "ch"), exist_ok=True)
HL = {"zh": "zh-TW", "ja": "ja", "en": "en"}

ns = {}  # CHANNELS (+ ZH/JA/EN regexes it refers to) without running vlog_build.py
for node in ast.parse(open(os.path.join(ROOT, "scripts", "vlog_build.py"), encoding="utf-8").read()).body:
    if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id in ("ZH", "JA", "EN", "CHANNELS") for t in node.targets):
        exec(compile(ast.Module([node], []), "vlog_build", "exec"), ns)
CHANNELS = ns["CHANNELS"]


def jload(p):
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return None


def ytdlp(cid, tab, hl, end):
    path = os.path.join(FULL, f"{cid}__{tab}__{hl}.json")
    if os.path.exists(path) and os.path.getsize(path) > 100:
        return jload(path)
    for attempt in range(3):
        p = subprocess.run(["py", "-m", "yt_dlp", "--ignore-config", "--no-update", "--flat-playlist", "-J", "--playlist-end", str(end),
                            "--extractor-args", f"youtube:lang={hl}", "--extractor-args", "youtubetab:approximate_date",
                            f"https://www.youtube.com/channel/{cid}/{tab}"], capture_output=True)
        out = p.stdout.decode("utf-8", "replace")
        if out.strip():
            open(path, "w", encoding="utf-8").write(out)
            return jload(path)
        if b"does not have a" in p.stderr:  # no such tab
            return None
        time.sleep(5 * (attempt + 1))
    return None


def page(cid):
    path = os.path.join(FULL, f"{cid}__page.html")
    if not os.path.exists(path):
        req = urllib.request.Request(f"https://www.youtube.com/channel/{cid}", headers={"Accept-Language": "en", "User-Agent": "Mozilla/5.0"})
        try:
            open(path, "w", encoding="utf-8").write(urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace"))
        except Exception:
            return None, None
    h = open(path, encoding="utf-8").read()
    # page header only: other channels' cards on the page also carry "N subscribers"
    m = (re.search(r'"metadataParts":\[\{"text":\{"content":"([\d.,]+) ?(K|M|)() subscribers"', h)
         or re.search(r'"accessibilityLabel":"([\d.,]+) ?(thousand|million|)() subscribers, [\d,]+ videos', h))
    subs = int(float(m.group(1).replace(",", "")) * {"": 1, "K": 1e3, "M": 1e6, "thousand": 1e3, "million": 1e6}[m.group(2)]) if m else None
    b = sorted(set(re.findall(r'(https://yt3\.googleusercontent\.com/[^"]+?)=w(\d+)-fcrop64', h)), key=lambda x: -int(x[1]))
    banner = b[0][0] + "=w2560-fcrop64=1,00005a57ffffa5a8-k-c0xffffffff-no-nd-rj" if b else None
    return subs, banner


def one(c):
    cid, lang = c[0], c[1]
    hl = HL[lang]
    nat = {t: ytdlp(cid, t, hl, 300 if t == "videos" else 200) for t in ("videos", "shorts")}
    return cid, lang, nat, page(cid)


with ThreadPoolExecutor(4) as ex:
    res = list(ex.map(one, CHANNELS))

vv = json.load(open(os.path.join(DATA, "videos_vlog.json"), encoding="utf-8"))
meta = {}  # handle -> original channel name / avatar from the feed rows
for r in vv:
    meta.setdefault(r["handle"], r)
used = {x["key"] for f in ("channels.json", "channels_add.json") for x in (jload(os.path.join(DATA, f)) or [])}
out, subs_of = [], {}
for cid, lang, nat, (subs, banner) in res:
    en = {t: jload(os.path.join(RAW, f"{'v' if t == 'videos' else 's'}_{cid}.json")) or {} for t in ("videos", "shorts")}
    m0 = nat["videos"] or nat["shorts"] or en["videos"] or {}
    handle = m0.get("uploader_id") or en["videos"].get("uploader_id")
    feed = meta.get(handle)
    if not feed or not handle:
        print("SKIP (not in feed)", cid, handle); continue
    lists = {}
    for t in ("videos", "shorts"):
        en_by = {e["id"]: e for e in en[t].get("entries") or [] if e.get("id")}
        ents = [e for e in (nat[t] or {}).get("entries") or [] if e.get("id")]
        seen = {e["id"] for e in ents}
        ents += [e for i, e in en_by.items() if i not in seen]  # native pass can stop early; keep the en-pass extras
        ents.sort(key=lambda e: -(e.get("timestamp") or en_by.get(e["id"], {}).get("timestamp") or 0))
        lst = []
        for e in ents:
            if not e.get("id"):
                continue
            a = en_by.get(e["id"], {})
            pick = lambda k: a.get(k) if a.get(k) is not None else e.get(k)
            item = {"id": e["id"], "title": e.get("title") or a.get("title"), "views": pick("view_count")}
            if t == "videos":
                item["duration"], item["ts"] = pick("duration"), pick("timestamp")
            lst.append(item)
        lists[t] = lst
    if not lists["videos"] and not lists["shorts"]:
        print("SKIP (empty)", handle); continue
    key = re.sub(r"[^A-Za-z0-9_-]", "", handle.lstrip("@")) or cid
    if key in used: key = cid
    used.add(key)
    json.dump(lists, open(os.path.join(DATA, "ch", key + ".json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    subs = feed.get("subs") or subs  # yt-dlp count first, page header as fallback
    subs_of[handle] = subs
    out.append({"key": key, "channel": feed["channel"], "handle": handle, "channelId": cid, "avatar": feed.get("avatar"),
                "banner": banner, "description": (m0.get("description") or "")[:200], "subs": subs, "lang": lang,
                "videoCount": len(lists["videos"]), "shortCount": len(lists["shorts"])})
    print(f"{lang}\t{feed['channel']}\tsubs={subs}\tbanner={'y' if banner else '-'}\tvideos={len(lists['videos'])}\tshorts={len(lists['shorts'])}", flush=True)

for r in vv:
    if not r.get("subs") and subs_of.get(r["handle"]):
        r["subs"] = subs_of[r["handle"]]
json.dump(vv, open(os.path.join(DATA, "videos_vlog.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
json.dump(out, open(os.path.join(DATA, "channels_vlog.json"), "w", encoding="utf-8", newline="\n"), ensure_ascii=False, indent=1)
print("channels", len(out), "with subs", sum(1 for x in out if x["subs"]), "with banner", sum(1 for x in out if x["banner"]))
