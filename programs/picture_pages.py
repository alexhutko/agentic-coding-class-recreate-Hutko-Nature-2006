"""Every PDF file of the repository as pictures, because some browsers and networks do not show a PDF on GitHub.

  python3 programs/picture_pages.py

GitHub sends PDF files to a viewer at another web address (viewscreen.githubusercontent.com). Where that address is blocked, the
page only says "Unable to render code block". Pictures in ordinary pages are shown everywhere.

  one page (a figure)      NAME.pdf gets NAME.png beside it
  several pages            NAME.pdf gets a folder NAME_pages with one picture per page and a page that shows them all (README.md)

The data supplements (supplements/data_*.pdf) are left out: supplement.py makes their pictures and pages itself.
A PDF that has not changed since the last run is skipped (data/picture_pages.json holds a fingerprint of each).
Needs pdftoppm (Poppler) and convert (ImageMagick).
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib
import json
import os
import subprocess

from stations import HERE

DOTS = 110                      # per inch: a page of A4 becomes 910 dots wide, about the width of a page on GitHub
FIGURE_DOTS = 130
PART = 30                       # pictures on one page
TITLES = {"report/report.pdf": "Full report", "summary/summary.pdf": "Short paper", "usage.pdf": "Use of AI",
          "version1/report/report.pdf": "Report of version 1 (Codex, October 2026)", "version1/usage.pdf": "Use of AI in version 1",
          "version1/report/supplement-historical.pdf": "Version 1, seismograms of the original data set",
          "version1/report/supplement-modern_same.pdf": "Version 1, seismograms of the same region from newer data",
          "version1/report/supplement-expanded.pdf": "Version 1, seismograms of its expanded data set"}


def draw(job):
    """One page of a PDF as a small picture (16 colors for text, 48 for figures)."""
    pdf, number, target, dots = job
    raw = subprocess.run(["pdftoppm", "-r", str(dots), "-f", str(number), "-l", str(number), "-png", str(pdf)], check=True, stdout=subprocess.PIPE).stdout
    subprocess.run(["convert", "png:-", "-colors", "48", "-depth", "8", "-define", "png:compression-level=9", f"PNG8:{target}"], input=raw, check=True)


def pages_in(pdf):
    text = subprocess.run(["pdfinfo", str(pdf)], check=True, capture_output=True, text=True).stdout
    return next(int(line.split()[1]) for line in text.splitlines() if line.startswith("Pages:"))


def show(pdf, count):
    """The pages (Markdown) that show all pictures of a document, PART pictures each."""
    name = str(pdf.relative_to(HERE))
    folder, title = pdf.parent / f"{pdf.stem}_pages", TITLES.get(name, pdf.stem.replace("_", " "))
    up = "../" * len(folder.relative_to(HERE).parts)
    parts = [range(a, min(a + PART, count + 1)) for a in range(1, count + 1, PART)]
    file = lambda k: "README.md" if k == 0 else f"part{k + 1}.md"
    for k, numbers in enumerate(parts):
        links = " \u00b7 ".join(f"**pages {p[0]}\u2013{p[-1]}**" if i == k else f"[pages {p[0]}\u2013{p[-1]}]({file(i)})" for i, p in enumerate(parts))
        text = [f"# {title}, page by page", "", f"The same as [the PDF file](../{pdf.name}), as pictures. [Landing page]({up}README.md)", ""]
        if len(parts) > 1:
            text += [links, ""]
        for n in numbers:
            text += [f"![{title}, page {n} of {count}](page-{n:03d}.png)", ""]
        if len(parts) > 1:
            text += [links, ""]
        (folder / file(k)).write_text("\n".join(text))
    for old in list(folder.glob("part*.md")) + list(folder.glob("page-*.png")):          # left from a longer document
        if old.name not in {file(k) for k in range(len(parts))} | {f"page-{n:03d}.png" for n in range(1, count + 1)}:
            old.unlink()


def main():
    store = HERE / "data/picture_pages.json"
    known = json.loads(store.read_text()) if store.is_file() else {}
    found, jobs, documents, new = {}, [], [], 0
    for pdf in sorted(HERE.rglob("*.pdf")):
        name = str(pdf.relative_to(HERE))
        if name.startswith("supplements/data_"):
            continue
        beside = pdf.with_suffix(".png")
        if beside.is_file() and name not in known:             # a figure of version 2: style.py writes both files
            continue
        found[name] = hashlib.sha256(pdf.read_bytes()).hexdigest()
        count = pages_in(pdf)
        folder = pdf.parent / f"{pdf.stem}_pages"
        if count > 1:
            documents.append((pdf, count))
        if known.get(name) == found[name] and (beside.is_file() if count == 1 else (folder / f"page-{count:03d}.png").is_file()):
            continue
        new += 1
        if count == 1:
            jobs.append((pdf, 1, beside, FIGURE_DOTS))
        else:
            folder.mkdir(exist_ok=True)
            jobs += [(pdf, n, folder / f"page-{n:03d}.png", DOTS) for n in range(1, count + 1)]
    with ThreadPoolExecutor(min(16, int(os.environ.get("PROJECT_CPUS", 16)))) as pool:
        list(pool.map(draw, jobs))
    for pdf, count in documents:
        show(pdf, count)
    store.write_text(json.dumps(found, indent=1))
    print(f"pictures ready: {len(jobs)} pages of {new} new or changed PDF files; {len(found)} PDF files have pictures")


if __name__ == "__main__":
    main()
