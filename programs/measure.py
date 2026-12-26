"""Run a command at the lowest priority within the limits of USAGE_CAP.txt, and record what it used.

  python3 programs/measure.py LABEL command and its options

The limits on CPUs and memory count all programs of the user, in every project. With CPUS=48 and 47
CPUs busy in other projects, one CPU is left for this one. The use of all other programs is measured
again every ten seconds, and the jobs of this project together get what is left. Linux enforces that
share. At least 20% of the computer always stays free.
Memory cannot be taken back from a running job. A job therefore starts only when the other programs
leave room for it, and it is stopped if it needs more than that room.
DISK_GB counts this project only. One line per run goes to logs/runs.csv.
"""
import csv
from datetime import datetime, timezone
import os
from pathlib import Path
import resource
import signal
import subprocess
import sys
import time

REPO = Path(__file__).resolve().parents[1]
PROJECT = REPO.parent
RUNS = REPO / "logs/runs.csv"
FIELDS = "start_utc label wall_seconds cpu_seconds peak_memory_gb exit_code".split()
# The published copy of the limits is the one that the investigator edits.
CAPS = [p for p in (PROJECT / "github_main/USAGE_CAP.txt", REPO / "USAGE_CAP.txt") if p.is_file()][0]
# Linux adds up the CPU time and memory of all programs of a user, and of all jobs of this project.
SLICE = "hutko2006.slice"
USER = Path(f"/sys/fs/cgroup/user.slice/user-{os.getuid()}.slice")
OWN = USER / f"user@{os.getuid()}.service" / SLICE
CPUS = os.cpu_count()
FREE = 0.2                     # share of the computer that stays free


def caps():
    pairs = [x.split("=", 1) for x in CAPS.read_text().splitlines() if "=" in x and not x.startswith("#")]
    return {k.strip(): float(v) for k, v in pairs if v.strip()}


def number(path, key):
    """One number of a Linux accounting file, 0 while no job of this project has run yet."""
    if not path.is_file():
        return 0
    return int(dict(x.split() for x in path.read_text().splitlines())[key])


def cpu_time():
    """Clock, and CPU seconds used so far by the whole computer, by the user, and by this project."""
    ticks = [int(x) for x in Path("/proc/stat").read_text().splitlines()[0].split()[1:9]]
    busy = (sum(ticks) - ticks[3] - ticks[4]) / os.sysconf("SC_CLK_TCK")      # all but idle and waiting for disk
    return time.monotonic(), busy, number(USER / "cpu.stat", "usage_usec") / 1e6, number(OWN / "cpu.stat", "usage_usec") / 1e6


def cpus_left(before, after):
    """CPUs that this project may use now."""
    seconds, computer, user, own = (b - a for a, b in zip(before, after))
    by_user = caps().get("CPUS", CPUS) - (user - own) / seconds
    by_computer = (1 - FREE) * CPUS - (computer - own) / seconds
    return max(0.0, min(by_user, by_computer))


def memory_left():
    """GB of memory that this project may use now."""
    info = {k: float(v.split()[0]) / 1e6 for k, v in (x.split(":") for x in Path("/proc/meminfo").read_text().splitlines())}
    own = number(OWN / "memory.stat", "anon") / 1e9
    others = number(USER / "memory.stat", "anon") / 1e9 - own
    return min(caps().get("RAM_GB", 1e9) - others, info["MemAvailable"] - FREE * info["MemTotal"] + own)


def disk_used():
    return int(subprocess.run(["du", "-s", "--block-size=1MB", str(PROJECT)], capture_output=True, text=True).stdout.split()[0]) / 1000


def share(cpus):
    """Tell Linux how many CPUs all jobs of this project may use together."""
    subprocess.run(["systemctl", "--user", "set-property", "--runtime", SLICE, f"CPUQuota={max(1, int(100 * cpus))}%"], check=True)


def job_memory(pid):
    """GB held by a job: its program and all programs that it started. Memory that they share counts once."""
    try:
        group = Path(f"/proc/{pid}/cgroup").read_text().split("::")[1].strip()
        return number(Path("/sys/fs/cgroup" + group) / "memory.stat", "anon") / 1e9 if SLICE in group else 0
    except (OSError, IndexError):                    # the job has just ended
        return 0


def earlier_memory(label):
    """Memory of the latest good run with this label, or 2 GB for a new one."""
    if not RUNS.is_file():
        return 2.0
    good = [float(x["peak_memory_gb"]) for x in csv.DictReader(open(RUNS)) if x["label"] == label and x["exit_code"] == "0"]
    return good[-1] if good else 2.0


def wait_for_room(label):
    """Return the CPUs and the memory left, as soon as a job can start."""
    need = earlier_memory(label)
    while True:
        before = cpu_time()
        time.sleep(1)
        cpus, memory, disk = cpus_left(before, cpu_time()), memory_left(), disk_used()
        if disk > caps().get("DISK_GB", 1e9):
            sys.exit(f"not started: the project fills {disk:.0f} GB, more than DISK_GB in USAGE_CAP.txt")
        if cpus >= 1 and memory >= need:
            return cpus, memory
        print(f"[{label}: waiting, {cpus:.1f} CPUs and {memory:.0f} GB are left within the limits]", flush=True)
        time.sleep(60)


def main():
    label, command = sys.argv[1], sys.argv[2:]
    cpus, room = wait_for_room(label)
    share(cpus)
    threads = str(max(1, int(cpus)))
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", PROJECT_CPUS=threads, NUMBA_NUM_THREADS=threads)
    start, peak, checked, before = time.time(), 0.0, time.time(), cpu_time()
    inside = ["systemd-run", "--user", "--scope", "--quiet", "--collect", f"--slice={SLICE}"]
    run = subprocess.Popen([*inside, "nice", "-n", "19", *command], env=env, start_new_session=True)
    while run.poll() is None:
        peak = max(peak, job_memory(run.pid))
        if peak > room:
            os.killpg(run.pid, signal.SIGTERM)
            print("stopped: more memory than the limits leave to this project", flush=True)
        if time.time() - checked > 10:
            now = cpu_time()
            share(cpus_left(before, now))
            before, checked = now, time.time()
        time.sleep(0.5 if time.time() - start < 120 else 5)
    used = resource.getrusage(resource.RUSAGE_CHILDREN)
    row = [datetime.fromtimestamp(start, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"), label, round(time.time() - start, 1),
           round(used.ru_utime + used.ru_stime, 1), round(peak, 2), run.returncode]
    RUNS.parent.mkdir(exist_ok=True)
    new = not RUNS.is_file()
    with open(RUNS, "a", newline="") as f:
        out = csv.writer(f)
        if new:
            out.writerow(FIELDS)
        out.writerow(row)
    print(f"[{label}: {row[2]:.0f} s, {row[3] / 60:.1f} CPU-minutes, {row[4]:.1f} GB]")
    sys.exit(run.returncode)


if __name__ == "__main__":
    main()
