"""Copy Binance public futures data (data.binance.vision, reachable from GitHub runners) into a folder that GitHub
Actions commits to the `market-data` branch. Files are stored as published, checked against their SHA-256 CHECKSUM,
and never rewritten: each run only adds what is missing.
  metrics/YYYY/BTCUSDT-metrics-YYYY-MM-DD.zip   5-min open interest, top-trader and global long/short, taker ratio
  funding/BTCUSDT-fundingRate-YYYY-MM.zip        funding rates (complete months)
Usage: python collect.py OUT_DIR [--max N]   (N = max new files per run, default no limit)"""
import hashlib
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

BASE = "https://data.binance.vision/data/futures/um"
SYMBOL = "BTCUSDT"
FIRST_DAY = pd.Timestamp("2020-09-01")  # first metrics file published for BTCUSDT
FIRST_MONTH = pd.Timestamp("2020-01-01")


def get(url):
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None  # not published (yet)
            if attempt == 3:
                raise
        except OSError:
            if attempt == 3:
                raise
        time.sleep(2 ** attempt)


def fetch(url, path):
    """Download url to path if its CHECKSUM matches. Returns True if a new file was written."""
    if path.exists():
        return False
    body, check = get(url), get(url + ".CHECKSUM")
    if body is None or check is None:
        return False
    if hashlib.sha256(body).hexdigest() != check.split()[0].decode():
        print(f"[collect] checksum mismatch, skipped: {url}", file=sys.stderr)
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)
    return True


def targets(today):
    """(url, relative path) of every file that should exist by `today` (UTC date): days up to yesterday, months
    up to last month."""
    for d in pd.date_range(FIRST_DAY, today - pd.Timedelta(days=1), freq="D"):
        name = f"{SYMBOL}-metrics-{d:%Y-%m-%d}.zip"
        yield f"{BASE}/daily/metrics/{SYMBOL}/{name}", Path("metrics") / f"{d:%Y}" / name
    for m in pd.date_range(FIRST_MONTH, today.replace(day=1) - pd.Timedelta(days=1), freq="MS"):
        name = f"{SYMBOL}-fundingRate-{m:%Y-%m}.zip"
        yield f"{BASE}/monthly/fundingRate/{SYMBOL}/{name}", Path("funding") / name


def collect(out, today=None, limit=None):
    out, today = Path(out), today or pd.Timestamp.now(tz="UTC").normalize().tz_localize(None)
    new = missing = 0
    for url, rel in targets(today):
        if limit is not None and new >= limit:
            break
        if (out / rel).exists():
            continue
        if fetch(url, out / rel):
            new += 1
        else:
            missing += 1
    print(f"[collect] {new} new files, {missing} not available yet, in {out}")
    return new


def load_metrics(folder):
    """All stored metrics as one frame (5-min rows, UTC index, duplicates dropped, sorted)."""
    frames = [pd.read_csv(p) for p in sorted(Path(folder, "metrics").rglob("*.zip"))]
    df = pd.concat(frames).drop(columns="symbol").drop_duplicates("create_time")
    df.index = pd.to_datetime(df.pop("create_time"), utc=True)
    return df.sort_index().astype(float)


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    collect(args[0], limit=int(args[args.index("--max") + 1]) if "--max" in args else None)
