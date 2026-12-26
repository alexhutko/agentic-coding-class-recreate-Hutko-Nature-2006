"""The data of Avants et al. (2006): earthquakes and stations for a comparison with their stacks beneath the central Pacific.

  python3 programs/avants_data.py      data/avants_matches.txt -> data/events_avants.json, data/pairs_avants.csv

Their list of earthquakes is not online any more. data/avants_matches.txt holds what their Figure 2a still tells: the earthquakes
and stations whose ScS reflection points fall on its rings (the head of that file says how they were found). This program adds the
moment tensors and looks up which channel to ask for. Column "ring" of the pairs is 1 when the point has a ring of its own, and 0
when it lies under other rings, so that the figure cannot tell whether the seismogram was used.
"""
import csv
import json

import catalog
from stations import FIELDS, HERE, channel_table, horizontal_pairs, pair_rows


def main():
    events, wanted = [], {}
    for line in (HERE / "data/avants_matches.txt").read_text().splitlines():
        if line.startswith("#"):
            continue
        name, time, lat, lon, depth, mag, support, rings, possible = [x.strip() for x in line.split("|")]
        events.append(dict(id=name, time=time, lat=float(lat), lon=float(lon), depth=float(depth), mag=float(mag), place="Tonga-Fiji", original=0, support=support))
        wanted[name] = {s: 1 for s in rings.split()} | {s: 0 for s in possible.split()}
    known = {e["id"] for e in json.loads((HERE / "data/events.json").read_text())}
    catalog.add_tensors(events)
    (HERE / "data/events_avants.json").write_text(json.dumps([e for e in events if e["id"] not in known], indent=0))
    channels, rows, lost = channel_table(), [], []
    for e in events:
        running = {f"{s['net']}.{s['sta']}": s for s in horizontal_pairs(channels, e["time"][:19])}
        found = [n for n in wanted[e["id"]] if n in running]
        lost += [f"{e['time'][:10]} {n}" for n in wanted[e["id"]] if n not in running]
        rows += [dict(r, ring=wanted[e["id"]][f"{r['net']}.{r['sta']}"]) for r in pair_rows(e, [running[n] for n in found])]
    with open(HERE / "data/pairs_avants.csv", "w", newline="") as f:
        out = csv.DictWriter(f, FIELDS + ["ring"])
        out.writeheader()
        out.writerows(rows)
    print(len(events), "earthquakes,", sum("tensor" in e for e in events), "with a moment tensor;", sum(e["id"] not in known for e in events), "of them outside the ranges of the 2006 Nature paper;",
          len(rows), "pairs,", sum(r["ring"] for r in rows), "with a ring of their own; without horizontal channels:", lost)


if __name__ == "__main__":
    main()
