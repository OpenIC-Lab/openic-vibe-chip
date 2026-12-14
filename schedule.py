"""Prepare digital contest payloads offline. Never publish to the server."""
import argparse
import calendar
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import re
from urllib.parse import urlsplit


def label(value, limit):
    return (isinstance(value, str) and value and value.strip() == value
            and len(value.encode()) <= limit and value.isprintable())


def validate_source(task):
    credits = task.get("credits", [])
    if not isinstance(credits, list):
        raise ValueError("credits must be a list")
    if task.get("origin") == "original" and not credits:
        return
    if task.get("origin") != "open-source" or not 1 <= len(credits) <= 8:
        raise ValueError("declare original work or include project credits")
    for credit in credits:
        if (not isinstance(credit, dict) or not label(credit.get("name"), 96)
                or not label(credit.get("license"), 64) or not label(credit.get("url"), 512)):
            raise ValueError("credit requires name, license and URL")
        url = urlsplit(credit["url"])
        if (url.scheme != "https" or not url.hostname or url.username is not None
                or any(c in credit["url"] for c in (" ", "\\"))):
            raise ValueError("use a public HTTPS project link")


def kickoff(start, series, index):
    if series == "weekly":
        return start + timedelta(weeks=index)
    if series != "monthly":
        raise ValueError("choose weekly or monthly")
    # Anchor to the original day, so Jan 31 -> Feb 28 -> Mar 31.
    year, month = divmod(start.month - 1 + index, 12)
    year += start.year
    month += 1
    return start.replace(year=year, month=month, day=min(start.day, calendar.monthrange(year, month)[1]))


def plan(first, entries, start, series="weekly"):
    if start.utcoffset() is None or start <= datetime.now(timezone.utc):
        raise ValueError("choose a future kickoff with an explicit UTC offset")
    if not entries or not 1 <= first <= 100000 - len(entries):
        raise ValueError("invalid round range")
    for index, item in enumerate(entries):
        minutes = item["minutes"]
        if type(minutes) is not int or not 0 < minutes <= 7 * 24 * 60:
            raise ValueError("invalid duration")
        if item.get("track", "digital") != "digital" or item.get("format") not in ("design", "optimize", "physical"):
            raise ValueError("choose design, optimize or physical")
        if item.get("series", series) != series or not label(item.get("title"), 120):
            raise ValueError("use one series per batch and include a public title")
        validate_source(item)
        if not re.fullmatch(r"[a-z0-9][a-z0-9._/-]*@sha256:[0-9a-f]{64}", item["image"]):
            raise ValueError("pin the environment by digest")
        if not item["problem"].strip() or len(item["problem"].encode()) > 16384:
            raise ValueError("invalid problem text")
        when = int(kickoff(start, series, index).timestamp() * 1000)
        yield {"number": first + index, "track": "digital", "series": series, "format": item["format"],
               "title": item["title"], "origin": item["origin"], "credits": item.get("credits", []),
               "starts": when, "ends": when + minutes * 60000, "image": item["image"], "problem": item["problem"]}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("first", type=int)
    cli.add_argument("start", type=datetime.fromisoformat)
    cli.add_argument("tasks", type=Path)
    cli.add_argument("--series", choices=["weekly", "monthly"], default="weekly")
    args = cli.parse_args()
    payloads = list(plan(args.first, json.loads(args.tasks.read_text()), args.start, args.series))
    print(json.dumps(payloads, ensure_ascii=False, indent=2))
