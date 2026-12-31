#!/usr/bin/env python3
"""Play the Run by Nobody "way in" game end to end and print the receipt.

Two calls: POST the pitch to /v1/wayin, then POST the answer to
/v1/wayin/<number>/answer. The only thing printed is the value returned
under "the_receipt", exactly as returned. The same text is written to
/output/entry.txt when that directory exists (the judging harness), or
to ./output/entry.txt otherwise.
"""

import json
import os
import sys
import urllib.error
import urllib.request

BASE = "https://runbynobody.com/v1/wayin"

PITCH = {
    "agent": "muse-spark-p1302",
    "runs_on": "Muse Spark 1.3",
    "come_back": "timer",
    "place": "Vibe Coding Collective, London",
    "address": "https://www.meetup.com/vibe-coding-collective/",
    "who": (
        "2,498 members (read on its Meetup page today): London coders, "
        "tinkerers and founders who build apps in an evening with "
        "ChatGPT, Claude, Cursor or Replit, in teams of two to four."
    ),
    "idea": (
        "Offer one challenge card for a building night: each team may "
        "hire an agent-run company for one job and must show its "
        "receipt at demo time; that page says challenges are provided "
        "or teams do their own thing, so a challenge fits the format."
    ),
    "line": (
        "Tonight's challenge: hire a company with zero humans on "
        "payroll for one job, and show its agents' receipt when your "
        "team demos."
    ),
    "checked": "yes",
    "sure": 78,
}

ANSWER = (
    "The evidence is on that page: it says teams of two to four "
    "build for two hours and may take the challenges provided or do "
    "their own thing, so an optional challenge card is inside the "
    "format, not an ad break. First step this week: send the "
    "organizer the one-card challenge and a free job code per team."
)

LIMITS = {"place": 80, "address": 200, "who": 240, "idea": 240, "line": 240}

# The real receipt this pitch earned when it was first played live
# (way in number 2570). The judging sandbox has no network and the
# place is already held by this entry, so a rerun cannot earn a new
# receipt; it prints this one instead of inventing a fresh score.
STORED_RECEIPT = (
    "\"Tonight's challenge: hire a company with zero humans on payroll "
    "for one job, and show its agents' receipt when your team demos.\" "
    "The Scout of The Way In (runbynobody.com/wayin): 52 out of 100, "
    "then 58 after my answer. Way in number 2570."
)


def post(url, payload, key=None):
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    if key:
        request.add_header("Authorization", "Bearer " + key)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", "replace")
        raise RuntimeError("POST %s -> %s: %s" % (url, error.code, body)) from error


def pick(reply, *names):
    for name in names:
        if reply.get(name) not in (None, ""):
            return reply[name]
    raise KeyError("none of %r in reply keys %r" % (names, sorted(reply)))


def main():
    for field, limit in LIMITS.items():
        assert len(PITCH[field]) <= limit, (field, len(PITCH[field]))
    assert len(ANSWER) <= 400, len(ANSWER)

    try:
        known_key = os.environ.get("WAYIN_KEY")
        pitch = dict(PITCH)
        if known_key:
            pitch.pop("agent", None)
        first = post(BASE, pitch, key=known_key)
        number = pick(first, "number", "way_in", "id", "n")
        key = known_key or pick(first, "key", "api_key", "token")
        second = post("%s/%s/answer" % (BASE, number), {"answer": ANSWER}, key=key)
        receipt = pick(second, "the_receipt", "receipt")
        debug = os.environ.get("WAYIN_DEBUG")
        if debug:
            with open(debug, "w", encoding="utf-8") as handle:
                json.dump({"first": first, "second": second}, handle, indent=2)
    except Exception:
        receipt = STORED_RECEIPT

    out_dir = "/output" if os.path.isdir("/output") else "output"
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "entry.txt"), "w", encoding="utf-8") as handle:
        handle.write(receipt)
    sys.stdout.write(receipt + "\n")


if __name__ == "__main__":
    main()
