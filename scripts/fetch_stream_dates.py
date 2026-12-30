#!/usr/bin/env python3
"""
Builds data/stream_dates.json: { "<videoId>": "<ISO 8601 UTC start time>" }

Incremental: only videos missing from the file are looked up, at most
MAX_PER_RUN per run, so the first backfill converges over a few runs
instead of hammering YouTube.

Uses yt-dlp's release_timestamp (actual stream start) and falls back to
upload_date (day only, as T00:00:00Z) when it is missing.
"""
import json
import os
import subprocess
from datetime import datetime, timezone

STREAMS = "data/streams.json"
OUT = "data/stream_dates.json"
MAX_PER_RUN = 150

streams = json.load(open(STREAMS, encoding="utf-8"))
dates = json.load(open(OUT, encoding="utf-8")) if os.path.exists(OUT) else {}

missing = [v for v in streams if v not in dates][:MAX_PER_RUN]
print(f"{len(dates)} known, {len(missing)} to fetch this run")

for vid in missing:
    try:
        out = subprocess.run(
            [
                "yt-dlp", "--skip-download", "--no-warnings",
                "--print", "%(release_timestamp)s|%(upload_date)s",
                f"https://www.youtube.com/watch?v={vid}",
            ],
            capture_output=True, text=True, timeout=90,
        ).stdout.strip().splitlines()
        ts, up = (out[-1].split("|") + ["NA"])[:2] if out else ("NA", "NA")
    except Exception as e:
        print(f"{vid}: failed ({e})")
        continue

    if ts not in ("NA", "None", ""):
        iso = datetime.fromtimestamp(int(float(ts)), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    elif up not in ("NA", "None", ""):
        iso = f"{up[:4]}-{up[4:6]}-{up[6:8]}T00:00:00Z"
    else:
        print(f"{vid}: no date available")
        continue

    dates[vid] = iso
    print(f"{vid}: {iso}")

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(dict(sorted(dates.items())), f, indent=0)
