"""Talk to the data centers: heartbeat, station lists and seismograms.

EarthScope is asked with the login in ~/.earthscope_credentials (two lines, username=... and
password=...). The user must add their own. Without the file EarthScope allows 1 GiB per day.
The login is kept in memory, sent only to EarthScope, and never printed or saved.
"""
import fcntl
import os
from pathlib import Path
import time

import requests
from requests.auth import HTTPDigestAuth

CENTERS = {"EarthScope": "https://service.earthscope.org",
           "NCEDC": "https://service.ncedc.org",
           "SCEDC": "https://service.scedc.caltech.edu"}
HEARTBEAT = {"EarthScope": "IU ANMO 00 BHZ", "NCEDC": "BK BKS 00 BHZ", "SCEDC": "CI GSC -- BHZ"}
HEARTBEAT_MINUTE = "2025-06-01T00:00:00 2025-06-01T00:01:00"
AT_ONCE = 4                        # requests running at one time at one center
# A running request holds one of four small files per center, which Linux locks for it. That way all programs
# of this project share the four places, and the place of a program that stops is free again at once.
PLACES = Path(__file__).resolve().parents[2] / "raw/requests"
# Another project of the same user lists its running requests in this file, one per line: state, center, ...,
# process number. Both projects together keep to AT_ONCE. Without the file only this program is counted.
OTHERS = Path(os.environ.get("OTHER_DOWNLOADS", Path.home() / "DATA/RUPTURE_IMAGING/current_download_requests"))
OTHER_NAMES = {"EarthScope": "earthscope", "NCEDC": "service.ncedc.org", "SCEDC": "service.scedc.caltech.edu"}


class CenterStopped(Exception):
    """The data center said "too many requests" twice. Stop asking it for this run."""


def others_running(center):
    """Requests that the user's other project has running at this center now."""
    if not OTHERS.is_file():
        return 0
    lines = [x.split("\t") for x in OTHERS.read_text().splitlines()]
    return sum(x[:2] == ["active", OTHER_NAMES[center]] and Path("/proc", x[-1]).exists() for x in lines)


def wait_for_place(center):
    """Return a locked file as soon as one more request may run at the center."""
    PLACES.mkdir(parents=True, exist_ok=True)
    # Whoever holds the file "line" is next. The others wait behind it, so that a program with a few requests
    # is not kept out by one with thousands.
    with open(PLACES / f"{center}_line", "w") as line:
        fcntl.flock(line, fcntl.LOCK_EX)
        while True:
            for k in range(AT_ONCE - others_running(center)):
                place = open(PLACES / f"{center}_{k + 1}", "w")
                try:
                    fcntl.flock(place, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    time.sleep(0.1)     # a program never starts requests closer together than this
                    return place
                except BlockingIOError:
                    place.close()
            time.sleep(0.2)


def send(center, url, text, params, silence, auth):
    """One request to a center, within the limit of requests at one time."""
    with wait_for_place(center):        # leaving this block frees the place
        if text is None:
            return requests.get(url, params=params, timeout=silence, auth=auth)
        return requests.post(url, data=text.encode(), timeout=silence, auth=auth)


def login():
    path = Path.home() / ".earthscope_credentials"
    if not path.is_file():
        return None
    pairs = dict(line.split("=", 1) for line in path.read_text().splitlines() if "=" in line)
    pairs = {k.strip().lower(): v.strip() for k, v in pairs.items()}
    return HTTPDigestAuth(pairs["username"], pairs["password"])


class TooLarge(ConnectionError):
    """The center gave up on the request (HTTP 504). A smaller one usually works."""


def ask(center, service, text=None, params=None, silence=60):
    """One request. Returns the bytes, or b"" when the center has no such data.

    silence is the longest wait in seconds without receiving anything. A timeout or a refusal
    is tried once more after a pause, as the project rules ask.
    """
    url = f"{CENTERS[center]}/fdsnws/{service}/1/query"
    auth = login() if center == "EarthScope" and service == "dataselect" else None
    if auth:
        url += "auth"
    for attempt in (1, 2):
        try:
            r = send(center, url, text, params, silence, auth)
        except requests.RequestException as error:
            if attempt == 2:
                raise ConnectionError(f"{center}: {type(error).__name__}") from None
            time.sleep(30)
            continue
        if r.status_code == 200:
            return r.content
        if r.status_code in (204, 404):
            return b""
        if r.status_code in (429, 503):
            if attempt == 2:
                raise CenterStopped(f"{center}: HTTP {r.status_code}")
            time.sleep(60)
            continue
        if r.status_code == 504:
            raise TooLarge(f"{center}: request cut after 60 s")
        raise ConnectionError(f"{center}: HTTP {r.status_code} {' '.join(r.text.split())[:120]!r}")
    return b""


def heartbeat(center):
    """Seconds needed for one known minute of data, or None when the center does not answer."""
    start = time.time()
    try:
        got = ask(center, "dataselect", f"{HEARTBEAT[center]} {HEARTBEAT_MINUTE}\n", silence=15)
    except (ConnectionError, CenterStopped) as error:
        print(f"  heartbeat {center}: {error}")
        return None
    return time.time() - start if got else None


def channel_list(center, params):
    """Channel table of a center as a list of dictionaries."""
    text = ask(center, "station", params=dict(params, level="channel", format="text")).decode(errors="replace")
    rows = []
    for line in text.splitlines():
        if line.startswith("#") or not line.strip():
            continue
        f = line.split("|")
        rows.append(dict(net=f[0], sta=f[1], loc=f[2].strip() or "--", cha=f[3], lat=float(f[4]), lon=float(f[5]),
                         azimuth=float(f[8] or "nan"), dip=float(f[9] or "nan"), rate=float(f[14] or "nan"),
                         start=f[15][:19], end=f[16][:19] or "2599-12-31T23:59:59", center=center))
    return rows


if __name__ == "__main__":
    for name in CENTERS:
        print(name, "login used" if name == "EarthScope" and login() else "", heartbeat(name))
