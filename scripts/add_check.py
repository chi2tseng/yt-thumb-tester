# Validate data/videos_add.json and data/shorts_add.json. usage: py -I add_check.py
import sys, os, json, re, collections
sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
L = lambda n: json.load(open(os.path.join(ROOT, "data", n), encoding="utf-8"))
ev, es = {v["id"] for v in L("videos.json")}, {v["id"] for v in L("shorts.json")}
va, sa = L("videos_add.json"), L("shorts_add.json")
err = []
for name, arr, ex, keys in (("videos_add", va, ev, ["channel", "handle", "avatar", "subs", "lang"]),
                            ("shorts_add", sa, es, ["channel", "handle", "lang"])):
    ids = [r["id"] for r in arr]
    if len(ids) != len(set(ids)): err.append(f"{name}: duplicate ids")
    for r in arr:
        if not re.fullmatch(r"[\w-]{11}", r["id"]): err.append(f"{name}: bad id {r['id']}")
        if r["id"] in ex: err.append(f"{name}: id exists {r['id']}")
        if not (isinstance(r["views"], int) and r["views"] >= 70000): err.append(f"{name}: views {r['id']}")
        if r.get("lang") not in ("zh", "en", "ja"): err.append(f"{name}: lang {r['id']}")
        for k in keys:
            if r.get(k) in (None, ""): err.append(f"{name}: empty {k} {r['id']}")
ch = {}
for r in va: ch[r["handle"]] = r["lang"]
for r in sa: ch.setdefault(r["handle"], r["lang"])
landon = sum(r["handle"] == "@artLandon001" for r in va)
print("errors:", len(err), err[:5])
print("channels by lang:", dict(collections.Counter(ch.values())), "| total channels", len(ch), "| artLandon001 videos", landon)
print("videos_add", len(va), "shorts_add", len(sa), "-> OK" if not err else "-> FAIL")
