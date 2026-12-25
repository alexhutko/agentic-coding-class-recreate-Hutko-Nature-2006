"""Write the project status: STATUS.md, and the block at the top of README.md.

  python3 scripts/status.py            write the two pages
  python3 scripts/status.py --publish  write them, then commit and push them,
                                       unless nothing else changed for a day

No AI is used. The numbers come from records on the project's own computer:
  AI use      the session logs of Codex (~/.codex) and Claude Code (~/.claude),
              counting only sessions started in the project folder
  computing   logs/usage-summary.json, logs/run-*.json and the disk itself
  results     report/panels.csv and data/comparison.json
Edit the texts below (DONE, RUNNING, NEXT, QUESTIONS) when the work changes.
"""
from collections import defaultdict
import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from zoneinfo import ZoneInfo

REPO = Path(__file__).resolve().parents[1]
PROJECT = REPO.parent            # also holds the raw records and Python programs
HOME = Path.home()
# Readings of the Claude account limits, saved on this computer by the rupture imaging project.
CLAUDE_LIMITS = HOME / "DATA/RUPTURE_IMAGING/.status/claude-limits.tsv"

DONE = ("Program, 53-page report and three event supplements finished and "
        "published in October 2026. The last full run passed all 11 steps.")
RUNNING = "Nothing"
NEXT = ("No work is scheduled. The largest known gap is the correction for shear-wave "
        "splitting under each station: no table of values was found, so it is not applied.")
QUESTIONS = [
    "**Which limits should [USAGE_CAP.txt](USAGE_CAP.txt) hold?** They are blank. "
    "Suggested: 16 CPUs, 20 GB memory, 20 GB disk, $100 per AI.",
    "**Correct the [usage report](usage.pdf)?** It gives 0.69 million tokens and $0.8 to $12. "
    "It leaves out text that Codex read again from its cache. The Codex records give the "
    "numbers on this page. Suggested: yes.",
    "**Did the 2006 paper use 270 seismograms?** The project report says so, but "
    "the source was not found in the text of the paper or its supplement.",
]

# US dollars per million tokens: new input, read from cache, written to cache, output.
# OpenAI: developers.openai.com/api/docs/pricing, read December 24, 2026.
# No Codex request here was above 272,000 tokens, where a higher price starts.
CODEX_PRICE = {"gpt-6-astra": (10.0, 1.0, 12.5, 50.0),
               "gpt-5.6-luna": (0.2, 0.02, 0.25, 1.2)}
# Anthropic: platform.claude.com/docs/en/about-claude/pricing, read December 24, 2026.
# New input, read from cache, written to cache for 5 minutes, for 1 hour, output.
CLAUDE_PRICE = {"claude-opus-5-5": (4.0, 0.2, 5.0, 8.0, 20.0),
                "claude-opus-5-6": (4.0, 0.2, 5.0, 8.0, 20.0)}

START, END = "<!-- status start -->", "<!-- status end -->"


def seconds(stamp):
    return datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()


def in_project(folder):
    return bool(folder) and Path(folder).resolve().is_relative_to(PROJECT.resolve())


def records(path):
    """The lines of one log file. The last line may still be being written."""
    with open(path, errors="replace") as stream:
        for line in stream:
            try:
                yield json.loads(line)
            except ValueError:
                continue


def new_total():
    return dict(tokens=0, cached=0, dollars=0.0, unpriced=0, hours=defaultdict(float), last=0.0)


def codex_use():
    """Tokens, dollars and hours of Codex. Time spent running commands is left out."""
    total, seen = new_total(), set()
    for path in sorted((HOME / ".codex/sessions").glob("*/*/*/*.jsonl")):
        log = records(path)
        first = next(log, {})
        if not in_project(first.get("payload", {}).get("cwd")):
            continue
        model = effort = ""
        waiting, last, active = set(), None, 0.0
        for entry in log:
            body = entry.get("payload") or {}
            kind = body.get("type", entry.get("type"))
            now = seconds(entry["timestamp"])
            if last and not waiting:
                active += now - last
            last = now
            if entry.get("type") == "turn_context":
                model, effort = body.get("model"), body.get("effort")
            elif kind == "task_started":
                active = 0.0               # the wait for the investigator is not AI time
                waiting.clear()
            elif kind in ("function_call", "custom_tool_call"):
                waiting.add(body.get("call_id"))
            elif kind in ("function_call_output", "custom_tool_call_output"):
                waiting.discard(body.get("call_id"))
            elif kind == "token_usage_record" and body["response_id"] not in seen:
                seen.add(body["response_id"])
                use = body["usage"]
                read, write = use["cached_input_tokens"], use.get("cache_write_input_tokens", 0)
                counts = (use["input_tokens"] - read - write, read, write, use["output_tokens"])
                total["tokens"] += sum(counts)
                total["cached"] += read
                total["last"] = max(total["last"], now)
                total["hours"][f"{effort} ({model})"] += active / 3600
                if model in CODEX_PRICE:
                    total["dollars"] += sum(n * p for n, p in zip(counts, CODEX_PRICE[model])) / 1e6
                else:
                    total["unpriced"] += 1
                active = 0.0
    return total


def claude_use():
    """The same for Claude Code. One reply is logged in several parts that repeat its usage."""
    replies = {}
    for path in (HOME / ".claude/projects").glob("*/**/*.jsonl"):
        asked = None
        for entry in records(path):
            if not entry.get("timestamp") or not in_project(entry.get("cwd")):
                continue
            now, message = seconds(entry["timestamp"]), entry.get("message") or {}
            if entry.get("type") == "user":
                asked = now
            elif entry.get("type") == "assistant" and "usage" in message:
                reply = replies.setdefault(message["id"], dict(start=asked or now))
                reply.update(end=now, use=message["usage"], model=message.get("model", ""),
                             effort=entry.get("effort") or "level not recorded")
    total = new_total()
    for reply in replies.values():
        if not reply["model"].startswith("claude"):
            continue
        use = reply["use"]
        hour = (use.get("cache_creation") or {}).get("ephemeral_1h_input_tokens", 0)
        read = use.get("cache_read_input_tokens", 0)
        counts = (use.get("input_tokens", 0), read,
                  use.get("cache_creation_input_tokens", 0) - hour, hour, use.get("output_tokens", 0))
        total["tokens"] += sum(counts)
        total["cached"] += read
        total["last"] = max(total["last"], reply["end"])
        total["hours"][f"{reply['effort']} ({reply['model']})"] += max(0, reply["end"] - reply["start"]) / 3600
        if reply["model"] in CLAUDE_PRICE:
            total["dollars"] += sum(n * p for n, p in zip(counts, CLAUDE_PRICE[reply["model"]])) / 1e6
        else:
            total["unpriced"] += 1
    return total


def claude_limits():
    """Newest reading of the 5-hour and weekly limits. They cover the whole account."""
    if not CLAUDE_LIMITS.is_file():
        return "not recorded"
    with open(CLAUDE_LIMITS) as stream:
        newest = {row["limit"]: row for row in csv.DictReader(stream, delimiter="\t")}
    parts = [f"{name} {float(newest[key]['used_percent']):.0f}%"
             for key, name in (("five_hour", "5-hour"), ("seven_day", "weekly")) if key in newest]
    read = max(float(row["time"]) for row in newest.values())
    return " · ".join(parts) + f" (whole account, read {utc(read)})"


def utc(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def local(t):
    with open("/etc/localtime", "rb") as zone:
        return datetime.fromtimestamp(t, ZoneInfo.from_file(zone)).strftime("%Y-%m-%d %H:%M %Z")


def caps():
    lines = (REPO / "USAGE_CAP.txt").read_text().splitlines()
    pairs = [line.split("=", 1) for line in lines if "=" in line and not line.startswith("#")]
    return {key.strip(): value.strip() for key, value in pairs}


def running_programs():
    """How many of this project's calculations run now."""
    count = 0
    for process in Path("/proc").glob("[0-9]*"):
        try:
            command = (process / "cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")
            if "scripts/" in command and "status.py" not in command and in_project(os.readlink(process / "cwd")):
                count += 1
        except OSError:
            continue                       # it ended, or belongs to another user
    return count


def ai_row(name, use, limits, cap):
    hours = " · ".join(f"{level} {h:.2f} h" for level, h in sorted(use["hours"].items(), key=lambda x: -x[1]))
    left_out = f"; {use['unpriced']} replies without a known price left out" if use["unpriced"] else ""
    return (f"| **{name}** | **${use['dollars']:.2f}** at published prices, for {use['tokens'] / 1e6:.1f} million tokens "
            f"({use['cached'] / 1e6:.1f} million read again from cache{left_out}). Limit: {cap}.<br>"
            f"AI working time by reasoning level: {hours or 'none'}.<br>Account limits used now: {limits} |")


def block(now):
    """The shaded status block, the same on both pages."""
    limit = caps()
    def cap(key, unit=""):
        return f"{unit}{limit[key]}" if limit.get(key) else "none set"
    computing = json.loads((REPO / "logs/usage-summary.json").read_text())
    disk = int(subprocess.run(["du", "-s", "--block-size=1MB", str(PROJECT)], capture_output=True,
                              text=True).stdout.split()[0]) / 1000
    programs = running_programs()
    codex, claude = codex_use(), claude_use()
    rows = [
        f"**Status** · {utc(now)} · {local(now)}", "",
        "| | |", "|---|---|",
        f"| **Done** | {DONE} |",
        f"| **Running** | {RUNNING if not programs else f'{programs} programs of this project'} |",
        f"| **Next** | {NEXT} |",
        "| **Time for a full run** | About 5 minutes for all 58 earthquakes with the records on disk. "
        "About 20 minutes the first time, with 6 minutes of downloading. |",
        f"| **CPU** | {computing['accounted_cpu_hours']:.1f} CPU-hours used in all. Limit: {cap('CPUS')} |",
        f"| **Memory** | {computing['peak_tree_rss_gb']:.1f} GB at most. Limit: {cap('RAM_GB')} |",
        f"| **Disk** | {disk:.1f} GB. Limit: {cap('DISK_GB')} |",
        ai_row("Codex", codex, "not recorded", cap("AI_USD", "$")),
        ai_row("Claude", claude, claude_limits(), cap("AI_USD", "$")),
    ]
    rows += ["", "**Questions that need the investigator**", ""] if QUESTIONS else \
            ["", "**Questions that need the investigator:** none"]
    rows += [f"{i}. {q}" for i, q in enumerate(QUESTIONS, 1)]
    return "> [!NOTE]\n" + "\n".join(("> " + row).rstrip() for row in rows), max(codex["last"], claude["last"])


def results():
    """Two small tables: the 100 km step, and how many figure panels were remade."""
    names = {"historical": "Original earthquakes (as far as known)",
             "modern_same": "More earthquakes, same region", "expanded": "More earthquakes, wider region"}
    rows = ["## Does it show the published 100 km step?", "",
            "**Not confirmed.** The paper reports that the reflector above the core-mantle boundary is about "
            "100 km higher in the northwest than in the southeast. The table gives that height difference in this "
            "reconstruction, from the strongest peak in each of the two areas.", "",
            "| Records | Earthquakes | Seismograms | Step, S as reference | Step, ScS as reference |",
            "|---|---:|---:|---:|---:|", "| [Published (2006)](https://doi.org/10.1038/nature04757) | 15 | see note | about 100 km | about 100 km |"]
    peaks = clear = 0
    for d in json.loads((REPO / "data/comparison.json").read_text()):
        rows.append(f"| {names[d['dataset']]} | {d['n_events']} | {d['n_traces']} | "
                    f"{d['S_descriptive_peak_offset_km']:.0f} km | {d['ScS_descriptive_peak_offset_km']:.0f} km |")
        peaks += len(d["double_array_peaks"])
        clear += sum(p["positive_95_percent"] for p in d["double_array_peaks"])
    rows += ["", f"**{clear} of the {peaks} peaks behind these numbers stand out from zero at 95% confidence**, "
             "so a value near 100 km is not a confirmation. Several peaks sit at the top of the searched height range.",
             "", "Note: the project report gives 270 seismograms for the paper. The source of this number was not found "
             "in the text of the paper or its supplement, so it is left out here.",
             "", "## Figure panels", "", "| Result | Panels |", "|---|---:|"]
    with open(REPO / "report/panels.csv", newline="") as stream:
        table = list(csv.DictReader(stream))
    counts = defaultdict(int)
    for row in table:
        counts[row["status"]] += 1
    counts.setdefault("independently reproduced", 0)
    rows += [f"| {status.capitalize()} | {n} |" for status, n in sorted(counts.items(), key=lambda x: -x[1])]
    rows += ["", "Each dataset counts its own copy of a panel. [The list of panels](report/panels.csv) gives the "
             "reason for each one."]
    return "\n".join(rows)


TIMELINE = """## Where the time goes

| Step | First time | Again, records on disk |
|---|---:|---:|
| Download the records of 58 earthquakes | 6 min | 0 |
| Prepare the seismograms (16 CPUs) | 5.5 min | 0.4 min |
| Image, tests and comparison | FIRST_IMAGE | WARM_IMAGE |
| Figures and report | WARM_PLOT | WARM_PLOT |

Measured on October 13, 2026, on a computer with 96 CPUs. The first column is put together from separate
runs: the first download, the first preparation, the longest imaging run (3 minutes) and the last full run.
Installing Python is not included."""


def timeline():
    """Times of the last complete run, in minutes."""
    stages = json.loads((REPO / "logs/run-20261014T001400.json").read_text())["stages"]
    wall = {s["name"]: s["wall_seconds"] / 60 for s in stages}
    plot = wall["plot"] + wall["report-source"] + wall["compile"]
    image = sum(wall.values()) - plot - wall["process"]
    earlier = json.loads((REPO / "logs/run-20261014T000025.json").read_text())["stages"]
    first = image - wall["migrate"] + next(s["wall_seconds"] for s in earlier if s["name"] == "migrate") / 60
    return TIMELINE.replace("FIRST_IMAGE", f"{first:.1f} min").replace("WARM_IMAGE", f"{image:.1f} min").replace("WARM_PLOT", f"{plot:.1f} min")


def without_status(page):
    """The README without its status block."""
    if START in page:
        page = page.split(START)[0] + page.split(END, 1)[1]
    return page.strip("\n") + "\n"


def write_pages(text):
    (REPO / "STATUS.md").write_text(
        "# Status: remaking Hutko et al. (2006)\n\n" + text + "\n\n" + results() + "\n\n" + timeline()
        + "\n\nThis page is written by [a small program](scripts/status.py), without AI.\n")
    readme = REPO / "README.md"
    page = without_status(readme.read_text())
    link = "\n>\n> [Full status, with the results so far](STATUS.md) · [Limits](USAGE_CAP.txt)"
    readme.write_text(f"{START}\n{text}{link}\n{END}\n\n" + page)
    print("Wrote STATUS.md and the top of README.md")


def git(*words):
    return subprocess.run(["git", "-C", str(REPO), *words], check=True, capture_output=True, text=True).stdout


def quiet(now, last_ai):
    """True when nothing but the status itself changed for a day."""
    other = git("log", "-1", "--format=%ct", "--invert-grep", "--grep=^Refresh status$").strip()
    return now - max(float(other or 0), last_ai) > 86400


def publish():
    """Commit and push only the status pages, never text of the README that someone is still editing."""
    if without_status(git("show", "HEAD:README.md")) != without_status((REPO / "README.md").read_text()):
        sys.exit("README.md has other changes that are not committed yet: not published")
    git("commit", "-m", "Refresh status", "--", "STATUS.md", "README.md", "USAGE_CAP.txt")
    git("push", "origin", "HEAD")
    print("Published")


if __name__ == "__main__":
    start = time.time()
    status, newest_ai = block(start)
    if "--publish" in sys.argv[1:] and quiet(start, newest_ai):
        sys.exit("Nothing else changed for a day: status left as it is")
    write_pages(status)
    if "--publish" in sys.argv[1:]:
        publish()
