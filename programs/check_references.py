"""Check the references: names of the networks, and citations both ways.

  python3 programs/check_references.py networks     get names and DOIs of all networks used from the FDSN (data/networks.json)
  python3 programs/check_references.py              ask Crossref and DataCite for the title, first author and year of every DOI,
                                                    and compare the pages with REFERENCES.md

Prints one line per DOI. A line that starts with !! needs a look: the DOI is unknown, the first author or the year on
the page differs from the record, a cited DOI is missing from the list, or a listed one is cited nowhere.
"""
import csv
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.request

import process
from style import HERE

PAGES = ["README.md", "RESULTS.md", "METHODS.md", "DATA.md", "TIMELINE.md", "DIFFERENCES.md", "Figure_record.md", "Working_Decisions.md", "Open_questions.md"]


def ask(url):
    request = urllib.request.Request(url, headers={"User-Agent": "reference check (python)", "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=60) as f:
        return json.load(f)


def networks():
    """Name, DOI and number of good seismograms of every network: data/networks.json. The code of a temporary network (first letter X, Y, Z
    or a digit) is given to another experiment some years later, so the date of each seismogram decides which one is meant."""
    listed = {}
    for q in ask("https://www.fdsn.org/ws/networks/1/query?format=json")["networks"]:
        listed.setdefault(q["fdsn_code"], []).append((q.get("start_date") or "1900", q.get("end_date") or "2100", q["name"].strip(), (q.get("doi") or "").strip()))
    events, good, seen = process.load_events(), {}, set()
    for name in ("original", "avants", "expanded", "world", "middle"):
        path = HERE / f"data/traces_{name}.csv"
        for r in csv.DictReader(open(path)) if path.is_file() else []:
            if r["used"] != "1" or (r["event"], r["station"]) in seen:          # a seismogram may be in several data sets
                continue
            seen.add((r["event"], r["station"]))
            code, day = r["station"].split(".")[0], events[r["event"]]["time"][:10]
            fits = [q for q in listed.get(code, []) if q[0][:10] <= day <= q[1][:10] or q[1] == "2100" and q[0][:10] <= day] or listed.get(code, [])[:1]
            key = (code, *(fits[0] if fits else ("", "", "", "")))
            good[key] = good.get(key, 0) + 1
    out = [dict(code=k[0], start=k[1][:4], end="" if k[2] == "2100" else k[2][:4], name=k[3], doi=k[4], seismograms=n) for k, n in sorted(good.items(), key=lambda v: -v[1])]
    (HERE / "data/networks.json").write_text(json.dumps(out, indent=0, ensure_ascii=False))
    print(len(out), "networks,", sum(bool(q["doi"]) for q in out), "with a DOI; not in the FDSN list:", [q["code"] for q in out if not q["name"]])


def plain(text):
    return "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c)).lower()


def record(doi):
    """(first author, year, title) from Crossref or DataCite."""
    try:
        q = ask(f"https://api.crossref.org/works/{doi}")["message"]
        years = [q[k]["date-parts"][0][0] for k in ("published-print", "issued", "published-online") if k in q and q[k]["date-parts"][0][0]]
        return q.get("author", [{}])[0].get("family", q.get("author", [{}])[0].get("name", "")), years, (q.get("title") or [""])[0], q.get("page", ""), q.get("volume", "")
    except urllib.error.HTTPError:
        q = ask(f"https://api.datacite.org/dois/{doi}")["data"]["attributes"]
        return (q["creators"] or [{}])[0].get("familyName") or (q["creators"] or [{}])[0].get("name", ""), [q.get("publicationYear")], q["titles"][0]["title"], "", ""


def dois(text):
    text = text.replace("\\(", "(").replace("\\)", ")")
    return {d.rstrip("*).,;:") for d in re.findall(r"doi\.org/(10\.\d+/[^\s|\"'<>\]]+)", text)}


def main():
    listed = (HERE / "REFERENCES.md").read_text()
    pages = {p: (HERE / p).read_text() for p in PAGES if (HERE / p).is_file()} | {str(p.relative_to(HERE)): p.read_text() for p in (HERE / "differences").glob("*.md")}
    cited = {d: [p for p, t in pages.items() if d in dois(t)] for d in set().union(*(dois(t) for t in pages.values()))}
    nets = {v["doi"] for v in json.loads((HERE / "data/networks.json").read_text()).values() if v["doi"]}
    for d in sorted(cited):
        if d not in dois(listed) and d not in ("10.7932/NCEDC", "10.7909/C3WD3xH1"):
            print("!! cited but not listed:", d, cited[d])
    for d in sorted(dois(listed)):
        line = next((x for x in listed.splitlines() if d in x.replace("\\(", "(").replace("\\)", ")")), "")
        try:
            author, years, title, page, volume = record(d)
        except Exception as problem:
            print("!! no record:", d, type(problem).__name__)
            continue
        time.sleep(0.3)
        if d in nets:
            print("   network", d, "|", title[:80])
            continue
        good = f"[file](https://doi.org/{d})" in line or plain(author.split()[-1] if author else "?") in plain(line) and any(str(y) in line for y in years)
        print("  " if good and (d in cited or "file]" in line) else "!!", d, "|", author, years, "|", title[:110], "| vol", volume, "p", page, "| cited in", cited.get(d, "nothing (beside the list)"))


if __name__ == "__main__":
    networks() if sys.argv[1:] == ["networks"] else main()
