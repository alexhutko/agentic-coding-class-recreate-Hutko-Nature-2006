"""Which data center delivered the records: numbers for the table on the data page.

  python3 programs/deliveries.py      writes data/deliveries.json

The files are named after the center (../raw/waves/EVENT/CENTER_*.mseed). Only their headers are read. For every center:
  first      earthquake-station pairs for which it was the first one asked
  received   records it delivered (one record: both horizontal components of a station for one earthquake)
  good       those that passed the checks and are used in the images
"""
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
import json
import os

from obspy import read

from stations import HERE, RAW

LISTS = {"expanded": "pairs_all.csv", "world": "pairs_world.csv", "middle": "pairs_middle.csv"}


def stations_of(path):
    """(earthquake, center, stations) of one file."""
    try:
        return path.parent.name, path.name.split("_")[0], {f"{t.stats.network}.{t.stats.station}" for t in read(str(path), headonly=True)}
    except Exception:                       # a damaged file: process.py reads it record by record, here it is left out
        return path.parent.name, path.name.split("_")[0], set()


def main():
    first, good, wanted = Counter(), set(), set()
    for name, table in LISTS.items():
        if (HERE / f"data/traces_{name}.csv").is_file():
            for r in csv.DictReader(open(HERE / "data" / table)):
                first[r["center"]] += 1
                wanted.add((r["event"], f"{r['net']}.{r['sta']}"))
            good |= {(r["event"], r["station"]) for r in csv.DictReader(open(HERE / f"data/traces_{name}.csv")) if r["used"] == "1"}
    events = {e for e, _ in wanted}
    files = [p for p in (RAW / "waves").glob("*/*.mseed") if p.parent.name in events]
    with ProcessPoolExecutor(min(24, int(os.environ.get("PROJECT_CPUS", 24)))) as pool:
        found = list(pool.map(stations_of, files, chunksize=20))
    by = defaultdict(set)
    for event, center, stations in found:
        by[center] |= {(event, s) for s in stations} & wanted
    out = {c: dict(first=first[c], received=len(by[c]), good=len(by[c] & good)) for c in sorted(set(first) | set(by), key=lambda c: -len(by[c]))}
    (HERE / "data/deliveries.json").write_text(json.dumps(out, indent=1))
    print(f"{len(files):,} files:", {c: tuple(q.values()) for c, q in out.items()})


if __name__ == "__main__":
    main()
