"""Records of the Northern California Earthquake Data Center (NCEDC) from its public copy on Amazon's cloud.

  python3 programs/ncedc_cloud.py data/pairs_middle.csv data/pairs_avants.csv

For the time in which the web service of the center does not answer (as since 25 December 2026). The center keeps the same
records in a public store, open without an account: https://ncedc.org/db/cloud.html. Test of 26 December 2026: 60 records
that the web service had delivered are all in the store, those compared are the same sample by sample, and 60 that the
service did not have are not in the store either. So what is not found here counts as "no data". One file there holds one
channel for one day, in time order. Only the part with the wanted minutes is fetched: the place in the file is guessed from the time
of day, checked with the times in the records, and corrected when a gap has moved it.

Records go to ../raw/waves/EVENT/NCEDC_cloud_*.mseed, and done.json of the earthquake gets the outcome, as with download.py.
Only pairs that download.py could not ask, or that failed, are looked for.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
import csv
import io
import json
import sys
import time

from obspy import Stream, UTCDateTime, read
import requests

from download import WAVES, name
from process import load_events
from stations import AFTER_SCS, BEFORE_S

STORE = "https://ncedc-pds.s3.amazonaws.com/continuous_waveforms"
AT_ONCE = 4                                      # files at the same time
BLOCK = 4096                                     # bytes: the longest miniSEED record, so every piece starts with a whole record
MARGIN = 900.0                                   # s before and after the wanted minutes in the first guess
session = requests.Session()


def piece(address, a, b):
    """Bytes a to b of a file, and the size of the whole file; none when the file does not exist."""
    for attempt in range(3):
        try:
            got = session.get(address, headers={"Range": f"bytes={a}-{b - 1}"}, timeout=60)
        except requests.RequestException:
            time.sleep(10)
            continue
        if got.status_code in (404, 416):                                  # no such file, or an empty one
            return None, 0
        if got.status_code in (200, 206):
            size = int(got.headers["Content-Range"].split("/")[1]) if got.status_code == 206 else len(got.content)
            return got.content, size
        time.sleep(30)
    raise ConnectionError(f"{address}: no answer")


def times(data):
    """Start of the first and end of the last whole record of a piece."""
    traces = read(io.BytesIO(data), format="MSEED", headonly=True)
    return min(t.stats.starttime for t in traces), max(t.stats.endtime for t in traces)


def part_of_day(address, day, start, end):
    """Records of one file between start and end, or none. day: beginning of the day of this file."""
    head, size = piece(address, 0, BLOCK)
    if head is None or size < 512:
        return None
    round_down, round_up = lambda x: max(int(x) // BLOCK * BLOCK, 0), lambda x: min((int(x) // BLOCK + 1) * BLOCK, size)
    rate = size / 86400                                                    # bytes per second, when the day has no gap
    a, b = round_down((start - day - MARGIN) * rate), round_up((end - day + MARGIN) * rate)
    a = min(a, round_down(size - BLOCK))
    for _ in range(8):
        data, _ = piece(address, a, b)
        first, last = times(data)
        early, late = first <= start or a == 0, last >= end or b >= size
        if early and late:
            return read(io.BytesIO(data), format="MSEED").trim(start - 5, end + 5)
        here = max((b - a) / max(last - first, 1.0), 1.0)                  # bytes per second in this piece
        if not early:
            a = round_down(a - (first - start + 120) * here)
        if not late:
            b = round_up(b + (end - last + 120) * here)
        if b - a > 60e6:                                                   # far off, because of a long gap: move the window, do not widen it
            a, b = (a, round_up(a + 20e6)) if not early else (round_down(b - 20e6), b)
    return None


def one_channel(row, channel, start, end):
    """Records of one channel, from one file or, around midnight, from two."""
    got, day = Stream(), UTCDateTime(start.year, start.month, start.day)
    while day < end:
        place = "" if row["loc"] == "--" else row["loc"]
        stamp = f"{day.year}.{day.julday:03d}"
        part = part_of_day(f"{STORE}/{row['net']}/{day.year}/{stamp}/{row['sta']}.{row['net']}.{channel}.{place}.D.{stamp}", day, start, end)
        if part:
            got += part
        day += 86400
    return got


def one_pair(job):
    row, origin = job
    start, end = origin + float(row["t_S"]) - BEFORE_S, origin + float(row["t_ScS"]) + AFTER_SCS
    try:
        return row, [one_channel(row, row["cha"][:2] + part, start, end) for part in row["cha"][2:]]
    except (ConnectionError, OSError, ValueError, TypeError) as error:
        print("  ", name(row), row["event"], str(error)[:120], flush=True)
        return row, None


def main(paths):
    events, wanted = load_events(), defaultdict(dict)
    for path in paths:
        for r in csv.DictReader(open(path)):
            if r["center"] == "NCEDC":
                wanted[r["event"]][name(r)] = r
    outcome, start = Counter(), time.time()
    with ThreadPoolExecutor(AT_ONCE) as pool:
        for k, (event, rows) in enumerate(sorted(wanted.items())):
            path = WAVES / event / "done.json"
            done = json.loads(path.read_text()) if path.is_file() else {}
            rows = [r for key, r in rows.items() if done.get(key, "never asked") in ("never asked", "failed")]
            if not rows:
                continue
            origin, all_records, new = UTCDateTime(events[event]["time"]), Stream(), {}
            for row, parts in pool.map(one_pair, [(r, origin) for r in rows]):
                if parts is None:
                    outcome["failed"] += 1
                    continue
                parts = [p for p in parts if len(p)]
                new[name(row)] = "received" if len(parts) >= 2 else "no data"
                outcome[new[name(row)]] += 1
                if len(parts) >= 2:
                    for p in parts:
                        all_records += p
            path.parent.mkdir(parents=True, exist_ok=True)
            if len(all_records):
                all_records.write(str(path.parent / f"NCEDC_cloud_{int(time.time())}.mseed"), format="MSEED")
            done = json.loads(path.read_text()) if path.is_file() else {}              # another download may have added stations meanwhile
            path.write_text(json.dumps(done | new))
            print(f"{(time.time() - start) / 60:.0f} min: {k + 1} of {len(wanted)} earthquakes, {event}: {len(rows)} pairs; so far {dict(outcome)}", flush=True)
    print("finished:", dict(outcome))


if __name__ == "__main__":
    main(sys.argv[1:])
