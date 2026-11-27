# Usage: py -I scripts/channels_scan.py <raw_dir> <tab> <list_file> [end=N]
#   tab: videos | shorts
#   list_file: UTF-8 TSV, each line "handle<TAB>hl[<TAB>path]" (hl e.g. en / ja / zh-TW;
#   optional path e.g. channel/UC... overrides the URL when the @handle fails to resolve)
# For each channel runs: py -m yt_dlp --flat-playlist -J [--playlist-end N] on
# https://www.youtube.com/<handle>/<tab> with youtube:lang=<hl> and youtubetab:approximate_date,
# saving the single playlist JSON to <raw_dir>/<safe>__<tab>__<hl>.json.
# No media is downloaded, no cookies, no login. On failure: sleep and retry once (2 rounds max);
# failures are written to <raw_dir>/<safe>__<tab>__<hl>.err and skipped.
import sys, os, re, subprocess, time, json
from urllib.parse import quote
sys.stdout.reconfigure(encoding="utf-8")

raw_dir, tab, list_file = sys.argv[1], sys.argv[2], sys.argv[3]
end = None
for a in sys.argv[4:]:
    if a.startswith("end="): end = a[4:]
os.makedirs(raw_dir, exist_ok=True)

def safe(h):
    return re.sub(r"[^\w.@-]", "_", h)

rows = [l.rstrip("\n").split("\t") for l in open(list_file, encoding="utf-8") if l.strip() and not l.startswith("#")]
ok = fail = skip = 0
for row in rows:
    handle, hl = row[0], row[1]
    path = row[2] if len(row) > 2 else quote(handle)
    base = os.path.join(raw_dir, f"{safe(handle)}__{tab}__{hl}")
    if os.path.exists(base + ".json") or os.path.exists(base + ".none"):
        skip += 1; continue
    url = f"https://www.youtube.com/{path}/{tab}"
    cmd = [sys.executable, "-m", "yt_dlp", "--no-update", "--flat-playlist", "-J", "--sleep-requests", "1",
           "--extractor-args", f"youtube:lang={hl}", "--extractor-args", "youtubetab:approximate_date"]
    if end: cmd += ["--playlist-end", end]
    cmd.append(url)
    err = ""
    for rnd in range(2):
        p = subprocess.run(cmd, capture_output=True)
        out = p.stdout.decode("utf-8", "replace")
        err = p.stderr.decode("utf-8", "replace")
        if p.returncode == 0 and out.strip().startswith("{"):
            with open(base + ".json", "w", encoding="utf-8") as f: f.write(out)
            if os.path.exists(base + ".err"): os.remove(base + ".err")
            ok += 1; break
        if re.search(rf"does not have a\s+{tab}\s+tab", err, re.I):
            # tab genuinely absent: not a failure
            open(base + ".none", "w", encoding="utf-8").write(err[-500:]); ok += 1; break
        print(f"{handle} {tab} {hl}: round {rnd+1} failed: {err.strip().splitlines()[-1][:160] if err.strip() else p.returncode}", flush=True)
        time.sleep(60 if rnd == 0 else 0)
    else:
        with open(base + ".err", "w", encoding="utf-8") as f: f.write(err[-2000:])
        fail += 1
    time.sleep(3)
print(f"done tab={tab} ok={ok} fail={fail} skip={skip}")
