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
  results     data/status_results.txt, written by programs/pages.py from the result files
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
NEW_FOLDERS = ("raw", "processed", "work", "references/papers", "github_copy/data", "github_copy/figures", "github_copy/programs")

DONE = ("**Version 2** (Claude, December 2026): the paper's data set recovered, all its figures made again, and the step confirmed with newer earthquakes and all of USArray. "
        "[Results](RESULTS.md). Stations of all continents show where else the reflector is found: [the whole globe](questions/3_globe.md). "
        "Two more questions are answered: [the red band](questions/1_red_band.md) and [the data of Avants et al.](questions/2_avants_2006.md). It replaces **version 1** (Codex, October 2026). [What changed](DIFFERENCES.md) \u00b7 [Results of version 1](version1/README.md)")
RUNNING = "Nothing"
NEXT = "The approved work is finished. What could follow: a test of how wide the step is with records that cross it in other directions, and models made for Siberia. [Handoff](HANDOFF.md)"
QUESTIONS = []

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
        return f"{unit}{float(limit[key]):,.10g}" if limit.get(key) else "none set"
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
        f"| **Time for a full run** | {full_run()} |", "",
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
    """The main results, as programs/pages.py wrote them down."""
    page = REPO / "data/status_results.txt"
    return page.read_text().split("\n", 1)[1].strip() if page.is_file() else ""


def full_run():
    """Time of a full run: the first line of the same file."""
    page = REPO / "data/status_results.txt"
    return page.read_text().split("\n", 1)[0].strip() if page.is_file() else "not measured yet"


def without_status(page):
    """The README without its status block."""
    if START in page:
        page = page.split(START)[0] + page.split(END, 1)[1]
    return page.strip("\n") + "\n"


def write_pages(text):
    (REPO / "STATUS.md").write_text(
        "# Status: remaking Hutko et al. (2006)\n\n" + text + "\n\n" + results()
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
