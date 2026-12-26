"""Write the project status: STATUS.md, and the block at the top of README.md.

  python3 scripts/status.py            write the two pages
  python3 scripts/status.py --publish  write them, then commit and push them,
                                       unless nothing else changed for a day
  python3 scripts/status.py --start    do that every ten minutes, at the lowest priority,
                                       until the computer restarts
  python3 scripts/status.py --stop     end the ten-minute refresh

No AI is used. The numbers come from records on the project's own computer:
  version 1   logs/version1-use.json, a fixed record of what Codex and its runs used in October 2026
              (python3 scripts/status.py --freeze-version1 made it from the Codex session logs)
  version 2   the session logs of Claude Code (~/.claude), counting only sessions started in the
              project folder; logs/runs.csv with the time and memory of every run; the disk itself
  results     report/panels.csv and data/comparison.json of version 1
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
RUNS = PROJECT / "github_copy/logs/runs.csv"          # runs of version 2
PROGRESS = PROJECT / "raw/waves/progress.json"         # written by the download program
TIMER = "hutko2006-status"
SLICE = "hutko2006.slice"                             # Linux adds up the CPU time of all jobs in it
NEW_FOLDERS = ("raw", "work", "references/papers", "github_copy/data", "github_copy/figures", "github_copy/programs")

DONE = ("**Version 1** (Codex, October 2026) is finished but not good enough. "
        "**Version 2** (Claude, December 2026) was made new from the start and is finished on the project's computer. It is not on these pages yet: "
        "the paper's data set recovered from its Figure 1 (266 of 270 seismograms named, 264 downloaded), every figure made again, "
        "and 33,766 seismograms of 242 earthquakes since 1991, recorded in all of North America, imaged in the same way.")
RUNNING = "Nothing"
NEXT = "The investigator's review of version 2. After that it replaces version 1 on these pages."
QUESTIONS = ["May version 2 replace version 1 on these public pages? The review pages are private."]

# US dollars per million tokens: new input, read from cache, written to cache, output.
# OpenAI: developers.openai.com/api/docs/pricing, read December 24, 2026.
# No Codex request here was above 272,000 tokens, where a higher price starts.
CODEX_PRICE = {"gpt-6-astra": (10.0, 1.0, 12.5, 50.0),
               "gpt-5.6-luna": (0.2, 0.02, 0.25, 1.2)}
# Anthropic: platform.claude.com/docs/en/about-claude/pricing, read December 24, 2026.
# New input, read from cache, written to cache for 5 minutes, for 1 hour, output.
CLAUDE_PRICE = {"claude-opus-5-5": (4.0, 0.2, 5.0, 8.0, 20.0),
                "claude-opus-5-6": (4.0, 0.2, 5.0, 8.0, 20.0),
                "claude-haiku-5-5": (0.1, 0.01, 0.125, 0.2, 0.5)}

START, END = "<!-- status start -->", "<!-- status end -->"


def seconds(stamp):
    return datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()


def old(path):
    """A file of version 1: in the folder version1, or at the top before it was moved there."""
    moved = REPO / "version1" / path
    return moved if moved.exists() else REPO / path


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


def running_now(now):
    """What runs now: the progress of the download, and how many other calculations of this project."""
    parts, count = [], 0
    if PROGRESS.is_file():
        p = json.loads(PROGRESS.read_text())
        if now - p["updated"] < 1200:
            waiting = p["states"].get("never asked", 0)
            parts.append(f"Large download: {p['wanted'] - waiting:,} of {p['wanted']:,} earthquake-station pairs asked for, "
                         f"{p['states'].get('received', 0):,} received, about {p['hours_left']:.0f} h left")
    for process in Path("/proc").glob("[0-9]*"):
        try:
            words = (process / "cmdline").read_bytes().decode(errors="replace").split("\0")
            programs = [w for w in words if w.endswith(".py") and " " not in w and Path(w).parent.name in ("scripts", "programs", "work")]
            if programs and Path(programs[0]).name not in ("status.py", "measure.py", "download.py") and in_project(os.readlink(process / "cwd")):
                count += 1
        except OSError:
            continue                       # it ended, or belongs to another user
    if count:
        parts.append(f"{count} other program{'s' * (count > 1)} of this project")
    return "; ".join(parts) or RUNNING


def cpus_now():
    """CPUs in use now, measured over two seconds: by this project, and by all programs of the user."""
    user = Path(f"/sys/fs/cgroup/user.slice/user-{os.getuid()}.slice")
    groups = user / f"user@{os.getuid()}.service" / SLICE / "cpu.stat", user / "cpu.stat"
    def used():
        return [int(g.read_text().split()[1]) / 1e6 if g.is_file() else 0.0 for g in groups]
    first, start = used(), time.time()
    time.sleep(2)
    return [(b - a) / (time.time() - start) for a, b in zip(first, used())]


def ai_cells(use):
    """Dollars, tokens and hours of one AI, as three table cells."""
    hours = "<br>".join(f"{level}: {h:.2f} h" for level, h in sorted(use["hours"].items(), key=lambda x: -x[1]))
    left_out = f"; {use['unpriced']} replies without a known price left out" if use["unpriced"] else ""
    return (f"${use['dollars']:.2f}{left_out}",
            f"{use['tokens'] / 1e6:.1f} million, of which {use['cached'] / 1e6:.1f} million read again from cache", hours or "none")


def disk_gb(folder):
    if not folder.exists():
        return 0.0
    return int(subprocess.run(["du", "-s", "--block-size=1MB", str(folder)], capture_output=True, text=True).stdout.split()[0]) / 1000


def new_computing():
    """CPU-hours of all runs of version 2, and the largest memory among the latest good runs of its steps."""
    if not RUNS.is_file():
        return 0.0, 0.0
    with open(RUNS, newline="") as stream:
        rows = list(csv.DictReader(stream))
    latest = {x["label"]: float(x["peak_memory_gb"]) for x in rows if x["exit_code"] == "0"}
    return sum(float(x["cpu_seconds"]) for x in rows) / 3600, max(latest.values())


def freeze_version1():
    """Write down once what version 1 used, so that it stays known when the Codex logs are gone."""
    use = codex_use()
    computing = json.loads(old("logs/usage-summary.json").read_text())
    new = sum(disk_gb(PROJECT / name) for name in NEW_FOLDERS)
    record = dict(use, hours=dict(use["hours"]), cpu_hours=computing["accounted_cpu_hours"],
                  memory_gb=computing["peak_tree_rss_gb"], disk_gb=round(disk_gb(PROJECT) - new, 1),
                  note="Codex sessions of October 13, 2026. Disk: the whole project just before version 2 began.")
    (old("logs/usage-summary.json").parent / "version1-use.json").write_text(json.dumps(record, indent=1) + "\n")
    print("Wrote", record)


def block(now):
    """The shaded status block, the same on both pages."""
    limit = caps()
    def cap(key, unit=""):
        return f"{unit}{limit[key]}" if limit.get(key) else "none set"
    one = json.loads(old("logs/version1-use.json").read_text())
    claude = claude_use()
    cpu, memory = new_computing()
    disk = sum(disk_gb(PROJECT / name) for name in NEW_FOLDERS)
    here, everywhere = cpus_now()
    a, b = ai_cells(one), ai_cells(claude)
    rows = [
        f"**Status** · {utc(now)} · {local(now)}", "",
        "| | |", "|---|---|",
        f"| **Done** | {DONE} |",
        f"| **Running** | {running_now(now)} |",
        f"| **Next** | {NEXT} |",
        "| **Time for a full run** | Version 1: about 5 minutes for 58 earthquakes with the records on disk, about "
        "20 minutes the first time. Version 2: about 4 hours for the download of all records, then 24 minutes for everything else. |", "",
        "| Used so far | Version 1 (Codex), fixed record | Version 2 (Claude), still counting | Limit |", "|---|---|---|---|",
        f"| **AI cost** at published prices | {a[0]} | {b[0]} | {cap('AI_USD', '$')} for Claude |",
        f"| **AI tokens** | {a[1]} | {b[1]} | |",
        f"| **AI working time** by reasoning level | {a[2]} | {b[2]} | |",
        f"| **AI account limits** used now | not recorded | {claude_limits()} | |",
        f"| **CPUs in use now** | | {here:.1f} by this project, {everywhere:.1f} by all of the user's programs | "
        f"{cap('CPUS')} for all of the user's programs |",
        f"| **CPU time** of finished runs | {one['cpu_hours']:.1f} CPU-hours | {cpu:.1f} CPU-hours | |",
        f"| **Memory**, largest | {one['memory_gb']:.1f} GB | {memory:.1f} GB | {cap('RAM_GB')} GB for all of the user's programs |",
        f"| **Disk** | {one['disk_gb']:.1f} GB | {disk:.1f} GB | {cap('DISK_GB')} GB |",
    ]
    rows += ["", "**Questions that need the investigator**", ""] if QUESTIONS else \
            ["", "**Questions that need the investigator:** none"]
    rows += [f"{i}. {q}" for i, q in enumerate(QUESTIONS, 1)]
    return "> [!NOTE]\n" + "\n".join(("> " + row).rstrip() for row in rows), claude["last"]


def results():
    """Two small tables: the 100 km step, and how many figure panels were remade."""
    names = {"historical": "Original earthquakes (as far as known)",
             "modern_same": "More earthquakes, same region", "expanded": "More earthquakes, wider region"}
    rows = ["## Version 1: does it show the published 100 km step?", "",
            "**Not confirmed.** These are the results of October 2026, which version 2 will replace. The paper reports that the reflector above the core-mantle boundary is about "
            "100 km higher in the northwest than in the southeast. The table gives that height difference in this "
            "reconstruction, from the strongest peak in each of the two areas.", "",
            "| Records | Earthquakes | Seismograms | Step, S as reference | Step, ScS as reference |",
            "|---|---:|---:|---:|---:|", "| [Published (2006)](https://doi.org/10.1038/nature04757) | 15 | 270 | about 100 km | about 100 km |"]
    peaks = clear = 0
    for d in json.loads(old("data/comparison.json").read_text()):
        rows.append(f"| {names[d['dataset']]} | {d['n_events']} | {d['n_traces']} | "
                    f"{d['S_descriptive_peak_offset_km']:.0f} km | {d['ScS_descriptive_peak_offset_km']:.0f} km |")
        peaks += len(d["double_array_peaks"])
        clear += sum(p["positive_95_percent"] for p in d["double_array_peaks"])
    rows += ["", f"**{clear} of the {peaks} peaks behind these numbers stand out from zero at 95% confidence**, "
             "so a value near 100 km is not a confirmation. Several peaks sit at the top of the searched height range.",
             "", "The 270 seismograms of the paper are the sum of 54, 180 and 36 in the caption of its "
             "Supplementary Figure 2.",
             "", f"The [usage report]({old('usage.pdf').relative_to(REPO)}) of version 1 gives 0.69 million tokens. That is too low: it leaves out the "
             "text that Codex read again from its cache. The table above counts it.",
             "", "## Version 1: figure panels", "", "| Result | Panels |", "|---|---:|"]
    with open(old("report/panels.csv"), newline="") as stream:
        table = list(csv.DictReader(stream))
    counts = defaultdict(int)
    for row in table:
        counts[row["status"]] += 1
    counts.setdefault("independently reproduced", 0)
    rows += [f"| {status.capitalize()} | {n} |" for status, n in sorted(counts.items(), key=lambda x: -x[1])]
    rows += ["", f"Each dataset counts its own copy of a panel. [The list of panels]({old('report/panels.csv').relative_to(REPO)}) gives the "
             "reason for each one."]
    return "\n".join(rows)


TIMELINE = """## Version 1: where the time went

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
    stages = json.loads((old("logs/run-20261014T001400.json")).read_text())["stages"]
    wall = {s["name"]: s["wall_seconds"] / 60 for s in stages}
    plot = wall["plot"] + wall["report-source"] + wall["compile"]
    image = sum(wall.values()) - plot - wall["process"]
    earlier = json.loads((old("logs/run-20261014T000025.json")).read_text())["stages"]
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
        + f"\n\nThis page is written by [a small program]({Path(__file__).resolve().relative_to(REPO)}), without AI.\n")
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


def update():
    """Take over what was changed on GitHub, for example new numbers in USAGE_CAP.txt."""
    git("fetch", "origin", "main")
    if git("rev-list", "--count", "HEAD..FETCH_HEAD").strip() != "0":
        git("checkout", "--", "STATUS.md")
        if without_status(git("show", "HEAD:README.md")) == without_status((REPO / "README.md").read_text()):
            git("checkout", "--", "README.md")
        git("rebase", "FETCH_HEAD")


def timer(start):
    """Start or stop the ten-minute refresh. Linux keeps the time, so nothing of this project has to stay open."""
    subprocess.run(["systemctl", "--user", "stop", f"{TIMER}.timer"], stderr=subprocess.DEVNULL)
    if start:
        log = PROJECT / "logs/status.log"
        subprocess.run(["systemd-run", "--user", "--quiet", f"--unit={TIMER}", "--on-calendar=*:0/10", "--nice=19", f"--slice={SLICE}",
                        f"--property=StandardOutput=append:{log}", f"--property=StandardError=append:{log}",
                        f"--working-directory={REPO}", sys.executable, str(Path(__file__).resolve()), "--publish"], check=True)
    print("Ten-minute refresh", "started" if start else "stopped")


def publish():
    """Commit and push only the status pages, never text of the README that someone is still editing."""
    if without_status(git("show", "HEAD:README.md")) != without_status((REPO / "README.md").read_text()):
        sys.exit("README.md has other changes that are not committed yet: not published")
    git("commit", "-m", "Refresh status", "--", "STATUS.md", "README.md", "USAGE_CAP.txt")
    git("push", "origin", "HEAD")
    print("Published")


if __name__ == "__main__":
    start = time.time()
    if "--freeze-version1" in sys.argv[1:]:
        sys.exit(freeze_version1())
    if "--start" in sys.argv[1:] or "--stop" in sys.argv[1:]:
        sys.exit(timer("--start" in sys.argv[1:]))
    if "--publish" in sys.argv[1:]:
        update()
    status, newest_ai = block(start)
    if "--publish" in sys.argv[1:] and quiet(start, newest_ai):
        sys.exit("Nothing else changed for a day: status left as it is")
    write_pages(status)
    if "--publish" in sys.argv[1:]:
        publish()
