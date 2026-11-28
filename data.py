"""Download + cache Binance USDT-M perpetual klines and funding history (public REST, no key); data-quality check."""
import json
import time
import urllib.request
from pathlib import Path

import pandas as pd

API = "https://fapi.binance.com/fapi/v1"
SPOT_API = "https://api.binance.com/api/v3"  # spot klines: max limit 1000
COLS = ["open_time", "open", "high", "low", "close", "volume", "close_time",
        "quote_volume", "trades", "taker_buy_base", "taker_buy_quote", "ignore"]
DATA = Path(__file__).parent / "data"
STEP_MS = {"1m": 60_000, "1h": 3_600_000}


def _ms(ts):
    return int(pd.Timestamp(ts, tz="UTC").timestamp() * 1000)


def _get(url):
    for attempt in range(5):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.load(r)
        except OSError:
            if attempt == 4:
                raise
            time.sleep(2 ** attempt)


def fetch(symbol="BTCUSDT", interval="1h", start="2023-07-01", end=None, keep=None, api=API, limit=1500, prefix=""):
    """Add closed bars to data/<symbol>_<interval>.csv: backfills before the cached range and appends after it. end: exclusive UTC date."""
    DATA.mkdir(exist_ok=True)
    path = DATA / f"{prefix}{symbol}_{interval}.csv"  # prefix keeps spot files apart from perp ones
    step = STEP_MS[interval]
    old = pd.read_csv(path) if path.exists() else None
    stop = min(int(time.time() * 1000), _ms(end) if end else 1 << 62)
    if old is None:
        ranges = [(_ms(start), stop)]
    else:
        ranges = [(_ms(start), int(old.open_time.iloc[0])), (int(old.open_time.iloc[-1]) + step, stop)]
    rows = []
    for t, until in ranges:
        while t < until:
            batch = [b for b in _get(f"{api}/klines?symbol={symbol}&interval={interval}&startTime={t}&limit={limit}")
                     if b[6] < until]  # closed bars, before range end
            if not batch:
                break
            rows += batch
            t = batch[-1][0] + step
            time.sleep(0.1)
    new = pd.DataFrame(rows, columns=COLS).drop(columns="ignore")
    if keep:
        new = new[keep]
    df = new if old is None else pd.concat([old, new])
    df.drop_duplicates("open_time").sort_values("open_time").to_csv(path, index=False)
    return path


def fetch_funding(symbol="BTCUSDT", start="2023-08-01", end=None):
    DATA.mkdir(exist_ok=True)
    path = DATA / f"{symbol}_funding.csv"
    t, stop, rows = _ms(start), min(int(time.time() * 1000), _ms(end) if end else 1 << 62), []
    while t < stop:
        batch = [b for b in _get(f"{API}/fundingRate?symbol={symbol}&startTime={t}&endTime={stop - 1}&limit=1000") if b["fundingTime"] < stop]
        if not batch:
            break
        rows += batch
        t = batch[-1]["fundingTime"] + 1
        time.sleep(0.1)
    pd.DataFrame(rows).reindex(columns=["fundingTime", "fundingRate", "markPrice"]).drop_duplicates("fundingTime").to_csv(path, index=False)
    return path


def load_funding_mark(symbol="BTCUSDT"):
    """Funding records with markPrice (empty on old records -> NaN; caller fills and flags)."""
    f = pd.read_csv(DATA / f"{symbol}_funding.csv")
    return pd.DataFrame({"rate": f.fundingRate.astype(float).values,
                         "mark": pd.to_numeric(f.get("markPrice"), errors="coerce").values},
                        index=pd.to_datetime(f.fundingTime, unit="ms", utc=True))


def load(symbol="BTCUSDT", interval="1h", prefix=""):
    df = pd.read_csv(DATA / f"{prefix}{symbol}_{interval}.csv")
    df.index = pd.to_datetime(df.open_time, unit="ms", utc=True)
    return df.drop(columns=[c for c in ("open_time", "close_time", "quote_volume", "trades", "taker_buy_quote") if c in df]).astype(float)


def load_funding(symbol="BTCUSDT"):
    f = pd.read_csv(DATA / f"{symbol}_funding.csv")
    return pd.Series(f.fundingRate.astype(float).values, index=pd.to_datetime(f.fundingTime, unit="ms", utc=True))


def quality(df, freq="1h"):
    """Duplicates, missing bars, invalid OHLCV."""
    idx = df.index
    full = pd.date_range(idx[0], idx[-1], freq=freq)
    step = idx.to_series().diff()
    gaps = step[step > pd.Timedelta(freq)]
    bad = ((df.high < df[["open", "close"]].max(axis=1)) | (df.low > df[["open", "close"]].min(axis=1))
           | (df.low <= 0) | df.isna().any(axis=1))
    if "volume" in df:
        bad |= (df.volume < 0) | (df.taker_buy_base > df.volume)
    return {
        "first": idx[0], "last": idx[-1], "bars": len(df), "expected": len(full),
        "duplicates": int(idx.duplicated().sum()), "missing": len(full.difference(idx)),
        "gaps": [(str(t - d), str(d)) for t, d in gaps.items()][:20], "invalid_ohlcv": int(bad.sum()),
    }


def manifest(out="reports/data_manifest.md"):
    """SHA-256 + size of every cached data file, so a report can be tied to the exact data it used."""
    import hashlib
    import sys
    import numpy
    rows = [f"| {f.name} | {f.stat().st_size} | {hashlib.sha256(f.read_bytes()).hexdigest()} |" for f in sorted(DATA.glob("*.csv"))]
    text = (f"# Data manifest\n\nPython {sys.version.split()[0]}, pandas {pd.__version__}, numpy {numpy.__version__}\n\n"
            "| file | bytes | sha256 |\n|---|---|---|\n" + "\n".join(rows) + "\n")
    Path(out).write_text(text, encoding="utf-8")
    return out


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["manifest"]:
        print(manifest())
    else:
        print(fetch())
        print(quality(load()))
