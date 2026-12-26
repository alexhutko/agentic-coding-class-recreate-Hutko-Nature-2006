"""Write usage.tex: tokens, dollars, power, memory and computer hours, for version 1 and version 2 apart.

  python3 programs/usage.py        then tectonic usage.tex makes usage.pdf (bash rebuild.sh pages does both)

AI use comes from the session logs of the two AI programs, read by scripts/status.py. Computing comes from logs/runs.csv.
Power and accelerator hours of the AI are guesses, and the page says so: no provider publishes them.
"""
import json
import sys
from datetime import datetime, timezone

from pages import runs, wall
from style import HERE

sys.path.insert(0, str(HERE / "scripts"))
import status

CPU_WATTS = (5.0, 8.0)                # per busy CPU, with its share of memory, fans and cooling
ACCELERATORS = (0.4, 4.0)             # busy for one AI session: 5% to 50% of a server with 8 of them
ACCELERATOR_WATTS = 1100.0            # one accelerator of 700 W with its share of the server and of cooling
ACCELERATOR_GB = 80.0

STEPS = (("Seismograms of the original data set", ("seismograms, original",)), ("Seismograms of the expanded data set", ("seismograms, expanded",)),
         ("Tests of the processing choices", ("test of choices, step", "test of choices, noise")), ("One set of synthetic seismograms", ("synthetic seismograms prem",)),
         ("Figures, original data set", ("figures, original",)), ("Figures, all records in the same region", ("figures, modern", "figures, modern, four models")), ("Figures, expanded data set", ("figures, expanded",)),
         ("Data supplement, expanded data set", ("supplement, expanded",)))


def column(use, cpu_hours, memory, disk):
    """The rows of one version."""
    hours = sum(use["hours"].values())
    span = lambda v, form: f"{form.format(v[0])} to {form.format(v[1])}"
    return dict(tokens=f"{use['tokens'] / 1e6:.0f} million", cached=f"{use['cached'] / 1e6:.0f} million", dollars=f"\\${use['dollars']:.0f}", hours=f"{hours:.1f} h",
                gpu=span([hours * q for q in ACCELERATORS], "{:.0f}") + " h", watts=span([q * ACCELERATOR_WATTS / 1000 for q in ACCELERATORS], "{:.1f}") + " kW",
                energy=span([hours * q * ACCELERATOR_WATTS / 1000 for q in ACCELERATORS], "{:.0f}") + " kWh", aimemory=span([q * ACCELERATOR_GB for q in ACCELERATORS], "{:.0f}") + " GB",
                cpu=f"{cpu_hours:.1f} h", power=span([cpu_hours * w for w in CPU_WATTS], "{:.0f}") + " Wh", memory=f"{memory:.0f} GB", disk=f"{disk:.0f} GB")


def main():
    one = json.loads(status.old("logs/version1-use.json").read_text())
    two = status.claude_use()
    cpu, memory = status.new_computing()
    a = column(one, one["cpu_hours"], one["memory_gb"], one["disk_gb"])
    b = column(two, cpu, memory, sum(status.disk_gb(status.PROJECT / name) for name in status.NEW_FOLDERS))
    rows = (("\\textbf{AI, measured}", None), ("Tokens", "tokens"), ("\\quad of these, read again from the cache", "cached"), ("Cost at published prices", "dollars"), ("Working time", "hours"),
            ("\\textbf{AI, guessed}", None), ("Accelerator (GPU) hours", "gpu"), ("Accelerator memory in use", "aimemory"), ("Power while working", "watts"), ("Energy", "energy"),
            ("\\textbf{This project's computer, measured}", None), ("CPU-hours of all runs, tests included", "cpu"), ("GPU-hours", ""), ("Largest memory of one run", "memory"), ("Disk", "disk"), ("Energy, guessed", "power"))
    table = "\n".join(f"{name} & & \\\\" if key is None else f"{name} & {a.get(key, '0')} & {b.get(key, '0')} \\\\" for name, key in rows)
    use = runs()
    steps = []
    for name, labels in STEPS:
        got = [use[k] for k in labels if k in use]
        if got:
            steps.append(f"{name} & {wall(max(g[0] for g in got))} & {sum(g[1] for g in got) / 60:.0f} min & {max(g[2] for g in got):.0f} GB & {sum(g[1] for g in got) / 3600 * CPU_WATTS[1]:.0f} Wh \\\\")
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    (HERE / "usage.tex").write_text(r"""% Written by programs/usage.py. Do not edit.
\documentclass[10pt,letterpaper]{article}
\usepackage[margin=0.9in]{geometry}
\usepackage{fontspec}
\setmainfont{texgyreheros}[Extension=.otf,UprightFont=*-regular,BoldFont=*-bold,ItalicFont=*-italic,BoldItalicFont=*-bolditalic]
\usepackage{booktabs,xcolor}
\usepackage[hidelinks]{hyperref}
\definecolor{link}{HTML}{1F4E9E}\hypersetup{colorlinks=true,urlcolor=link}
\setlength{\parindent}{0pt}\setlength{\parskip}{6pt}\pagestyle{empty}
\begin{document}
{\LARGE\bfseries What this project used}\par
Recreation of Hutko et al. (2006). Counted until """ + now + r""".\par
\medskip
\begin{tabular}{@{}lrr@{}}\toprule
 & Version 1 (Codex, October 2026) & Version 2 (Claude, December 2026)\\\midrule
""" + table + r"""
\bottomrule\end{tabular}\par
\medskip
\textbf{What is measured.} Tokens and working time are added up from the session logs of the two AI programs, for sessions started in the folder of this project. Working time is the time in which the AI was writing or thinking, without waiting for commands or answers. Dollars are tokens times the prices that \href{https://developers.openai.com/api/docs/pricing}{OpenAI} and \href{https://platform.claude.com/docs/en/about-claude/pricing}{Anthropic} publish for their programming interfaces. A subscription costs something else. Text that the AI reads again from its cache is most of the tokens and costs least.

\textbf{What is guessed.} No provider publishes how much hardware one session keeps busy. The table assumes """ + f"{ACCELERATORS[0]:g} to {ACCELERATORS[1]:g} accelerators, 5\\% to 50\\% of a server with eight of them, at {ACCELERATOR_WATTS / 1000:g} kW each with their share of the server and its cooling, and {ACCELERATOR_GB:g} GB of memory each. The true value may lie outside this range. The energy of the project's computer assumes {CPU_WATTS[0]:g} to {CPU_WATTS[1]:g} W for each busy CPU." + r"""

\textbf{Correction.} The usage report of version 1 gave 0.69 million tokens. It left out the text that was read again from the cache. The table above counts it.\par
\medskip
{\large\bfseries What one run needs on the computer of the user}\par
The programs call no AI, so they use no tokens. They need no GPU. Time was measured on a shared computer with 96 CPUs (Intel Xeon Gold 5220R), with at most 48 of them in use. On a computer with fewer CPUs, divide the CPU time by their number.\par
\medskip
\begin{tabular}{@{}lrrrr@{}}\toprule
Step & Time & CPU time & Memory & Energy, guessed\\\midrule
""" + "\n".join(steps) + r"""
\bottomrule\end{tabular}\par
\medskip
All steps, with the download: TIMELINE.md. Every single run: logs/runs.csv (start, seconds, CPU-seconds, memory, exit code).
\end{document}
""")
    print("usage.tex ready")


if __name__ == "__main__":
    main()
