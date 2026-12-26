"""Download horizontal seismograms (S minus 240 s to ScS plus 160 s) for a list of pairs.

  python3 programs/download.py data/pairs_original.csv
  python3 programs/download.py data/pairs_all.csv
  python3 programs/download.py data/pairs_world.csv

Records go to ../raw/waves/EVENT/*.mseed. ../raw/waves/EVENT/done.json remembers what was asked and
what came back, so nothing is asked twice and an interrupted run continues where it stopped.
A pair is "received", "no data" (the centers answered without it) or "failed" (no answer).

The program works in rounds until nothing is left to ask:
  - Earthquakes of South America come first, because they image the region of the paper.
  - What the California centers do not have is asked once at EarthScope, which holds, for example,
    the TERRAscope records of 1991-1997. Canadian records that EarthScope lacks are asked once at Natural
    Resources Canada (NRCan), which had half of them in a test. Outside North America, what the first
    center does not have is asked once at another center that lists the station.
  - What failed is asked again ten minutes later.
  - A network that returned nothing at all from three or more stations is asked once more, because a
    faulty request looks the same as missing records.
"""
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import io
import json
import sys
import time

import numpy as np
from obspy import read

import fdsn
from process import load_events
from stations import AFTER_SCS, BEFORE_S, RAW

# Stations in one request. EarthScope needs about 1.9 s per station (December 2026) and cuts a request
# after 60 s, so 40 stations fail and 20 pass.
PER_REQUEST = {"NCEDC": 40}                                 # 20 at all other centers
ROUNDS = 8
WAVES = RAW / "waves"
SOUTH_AMERICA = -60, 15, -90, -30                           # latitudes and longitudes of the first earthquakes
# Networks that EarthScope shares with their home center. What EarthScope lacks is asked there.
HOME = {"CN": "NRCan", "PO": "NRCan", "C8": "NRCan", "AY": "NRCan", "DK": "GEOFON", "KP": "GEOFON", "GE": "GEOFON", "G": "EPOS-France", "WI": "EPOS-France"}
stopped = set()                                             # centers that said "too many requests"
volume = defaultdict(int)                                   # bytes received


def name(row):
    return f"{row['net']}.{row['sta']}"


def request_text(rows, origin):
    lines = []
    for r in rows:
        a = origin + np.timedelta64(int((float(r["t_S"]) - BEFORE_S) * 1000), "ms")
        b = origin + np.timedelta64(int((float(r["t_ScS"]) + AFTER_SCS) * 1000), "ms")
        for part in r["cha"][2:]:
            lines.append(f"{r['net']} {r['sta']} {r['loc']} {r['cha'][:2]}{part} {str(a)[:23]} {str(b)[:23]}")
    return "\n".join(lines) + "\n"


def second(row):
    """Another center that lists the station, or an empty name."""
    if row.get("second"):
        return row["second"]
    return HOME.get(row["net"], "") if row["center"] == "EarthScope" else "" if "second" in row else "EarthScope"


def lacking(row, center, before):
    """What to note when a center answers without this record."""
    if before == "ask again":
        return "no data, asked twice"
    return "not at home center" if center == row["center"] and second(row) else "no data"


def fetch(event, origin, center, rows, states, number):
    """Ask for one group. Returns {station: outcome}. states: what was known before."""
    if center in stopped:
        return {}
    try:
        got = fdsn.ask(center, "dataselect", request_text(rows, origin))
    except fdsn.CenterStopped as error:
        stopped.add(center)
        print(f"STOP: {error}. No more requests to {center} in this run.", flush=True)
        return {}
    except ConnectionError as error:
        if isinstance(error, fdsn.Refused) and len(rows) == 1:
            return {name(rows[0]): "not open"}
        if isinstance(error, fdsn.TooLarge) and len(rows) > 5 or isinstance(error, fdsn.Refused):
            half = len(rows) // 2
            return {**fetch(event, origin, center, rows[:half], states, f"{number}a"),
                    **fetch(event, origin, center, rows[half:], states, f"{number}b")}
        print("  ", event, error, flush=True)
        return {name(r): "failed" if center == r["center"] else states[name(r)] for r in rows}
    volume[center] += len(got)
    present = defaultdict(set)
    if got:
        folder = WAVES / event
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{center}_{number}.mseed").write_bytes(got)
        for tr in read(io.BytesIO(got), headonly=True):
            present[f"{tr.stats.network}.{tr.stats.station}"].add(tr.stats.channel)
    return {name(r): "received" if len(present[name(r)]) >= 2 else lacking(r, center, states[name(r)]) for r in rows}


def state(done, row):
    return done[row["event"]].get(name(row), "never asked")


def next_requests(pairs, done):
    """What is still to be asked, in groups: (earthquake, center, rows)."""
    groups = defaultdict(list)
    for r in pairs:
        known = state(done, r)
        if known in ("never asked", "failed"):
            groups[r["event"], r["center"]].append(r)
        elif known in ("not at home center", "ask again"):
            groups[r["event"], second(r) or r["center"]].append(r)
    jobs = []
    for (event, center), rows in groups.items():
        rows.sort(key=lambda r: (r["net"], r["sta"]))
        if center not in stopped:
            size = PER_REQUEST.get(center, 20)
            jobs += [(event, center, rows[k:k + size]) for k in range(0, len(rows), size)]
    return jobs


def mark_silent_networks(pairs, done):
    """Networks of three or more stations that returned nothing for an earthquake are asked once more."""
    groups = defaultdict(list)
    for r in pairs:
        groups[r["event"], r["net"]].append(r)
    marked = 0
    for (event, net), rows in groups.items():
        if len(rows) >= 3 and all(state(done, r) == "no data" for r in rows):
            done[event].update({name(r): "ask again" for r in rows})
            marked += len(rows)
    print(marked, "stations of networks without any record are asked once more", flush=True)
    return marked


def write_progress(pairs, done, left, per_hour):
    """Counts for the status page, which shows them every ten minutes."""
    hours = max((left[c] / per_hour[c] for c in left if per_hour.get(c)), default=0)
    counts = Counter(state(done, r) for r in pairs)
    text = json.dumps(dict(updated=time.time(), wanted=len(pairs), states=counts, requests_left=sum(left.values()),
                           hours_left=round(hours, 1), megabytes=round(sum(volume.values()) / 1e6)))
    (WAVES / "progress.json").write_text(text)


def one_round(pairs, done, jobs, origins):
    """Send all requests of a round. The outcome of each is written down as soon as it is known."""
    asked = {j[1] for j in jobs}
    alive = {c for c in asked if fdsn.heartbeat(c) is not None}
    for c in asked - alive:
        print("skipping", c, "in this round: the heartbeat failed", flush=True)
    if not alive:
        return False
    start, finished, left = time.time(), Counter(), Counter(j[1] for j in jobs if j[1] in alive)
    pools = {c: ThreadPoolExecutor(fdsn.AT_ONCE.get(c, 3)) for c in alive}
    running = {}
    for k, (event, center, rows) in enumerate(jobs):
        if center in alive:
            states = {name(r): state(done, r) for r in rows}
            running[pools[center].submit(fetch, event, origins[event], center, rows, states, f"{int(start)}_{k}")] = event, center
    shown = 0.0
    for f in as_completed(running):
        event, center = running[f]
        done[event].update(f.result())
        (WAVES / event).mkdir(parents=True, exist_ok=True)
        # Another download may have added stations of the same earthquake in the meantime: keep them.
        known = WAVES / event / "done.json"
        both = json.loads(known.read_text()) if known.is_file() else {}
        known.write_text(json.dumps(both | f.result()))
        finished[center] += 1
        left[center] -= 1
        if time.time() - shown > 60 or not sum(left.values()):
            shown, hours = time.time(), (time.time() - start) / 3600
            write_progress(pairs, done, left, {c: n / hours for c, n in finished.items()})
            text = ", ".join(f"{c} {finished[c]} of {finished[c] + left[c]} requests, {volume[c] / 1e6:.0f} MB" for c in sorted(left))
            print(f"{hours * 60:.0f} min: {text}", flush=True)
    return True


def main(path):
    south, north, west, east = SOUTH_AMERICA
    events = load_events()
    pairs = list(csv.DictReader(open(path)))
    first = {i for i, e in events.items() if south < e["lat"] < north and west < e["lon"] < east}
    pairs.sort(key=lambda r: r["event"] not in first)
    origins = {i: np.datetime64(e["time"]) for i, e in events.items()}
    done = {}
    for event in {r["event"] for r in pairs}:
        known = WAVES / event / "done.json"
        done[event] = json.loads(known.read_text()) if known.is_file() else {}
    for number in range(1, ROUNDS + 1):
        jobs = next_requests(pairs, done)
        if not jobs and (stopped or not mark_silent_networks(pairs, done)):
            break
        jobs = jobs or next_requests(pairs, done)
        print(f"Round {number}: {len(jobs)} requests for {sum(len(j[2]) for j in jobs)} of {len(pairs)} pairs", flush=True)
        if not one_round(pairs, done, jobs, origins):
            print("No data center answers: stopped", flush=True)
            break
        if any(state(done, r) == "failed" for r in pairs):
            time.sleep(600)
    print("wanted", len(pairs), dict(Counter(state(done, r) for r in pairs)), flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
