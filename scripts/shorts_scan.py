# Usage: py -I shorts_scan.py <raw_dir> [hl=xx] <handle_or_url|list:file> [<handle_or_url> ...]
# Scans each channel's /shorts tab with yt-dlp --flat-playlist --dump-json and
# saves raw lines to <raw_dir>/<safe-name>.jsonl. No media is downloaded.
import sys, os, re, subprocess
sys.stdout.reconfigure(encoding="utf-8")

raw_dir = sys.argv[1]
os.makedirs(raw_dir, exist_ok=True)
args, extra = [], []
for a in sys.argv[2:]:
    if a.startswith("hl="):  # interface language for localized titles, e.g. hl=ja / hl=zh-TW
        extra = ["--extractor-args", "youtube:lang=" + a[3:]]; continue
    if a.startswith("list:"):  # UTF-8 file, one handle/url per line (avoids argv codepage issues)
        args += [x.strip() for x in open(a[5:], encoding="utf-8") if x.strip() and not x.startswith("#")]
    else:
        args.append(a)
from urllib.parse import quote
for h in args:
    url = h if h.startswith("http") else f"https://www.youtube.com/{quote(h)}/shorts"
    safe = re.sub(r"[^\w.@-]", "_", h.replace("https://www.youtube.com/", ""))
    if os.path.exists(os.path.join(raw_dir, safe + ".jsonl")):
        print(f"{h}: skip (exists)"); continue
    p = subprocess.run([sys.executable, "-m", "yt_dlp", "--no-update", "--flat-playlist", "--dump-json",
                        "--playlist-end", "400", *extra, url], capture_output=True)
    out = p.stdout.decode("utf-8", "replace")
    with open(os.path.join(raw_dir, safe + ".jsonl"), "w", encoding="utf-8") as f:
        f.write(out)
    err = p.stderr.decode("utf-8", "replace").strip().splitlines()
    err = [e for e in err if "ERROR" in e]
    print(f"{h}: {len(out.splitlines())} entries" + (f" | {err[-1][:120]}" if err else ""))
