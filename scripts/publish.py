#!/usr/bin/env python3
"""Add one episode to the triage-cast feed.

Usage: publish.py DATE TITLE DESCRIPTION MP3_PATH

DATE is YYYY-MM-DD.  Copies the MP3 into the feed's episodes folder,
rebuilds feed.xml from episodes.json, and drops episodes older than
KEEP_DAYS.  Run from the repo root, then commit and push.
"""
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
from email.utils import format_datetime
from xml.sax.saxutils import escape

TOKEN = "988835888871da572086d593f7dc2af8"
BASE = f"https://samdengler.github.io/triage-cast/{TOKEN}"
KEEP_DAYS = 30
SHOW_TITLE = "The Daily Dengler"
SHOW_DESC = "Sam's daily reading brief.  Public article summaries only."

root = TOKEN
eps_dir = os.path.join(root, "episodes")
index_path = os.path.join(root, "episodes.json")


def duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return int(float(out))


def main():
    date, title, desc, mp3 = sys.argv[1:5]
    os.makedirs(eps_dir, exist_ok=True)
    name = f"{date}-reading-triage.mp3"
    dest = os.path.join(eps_dir, name)
    shutil.copyfile(mp3, dest)

    eps = json.load(open(index_path)) if os.path.exists(index_path) else []
    eps = [e for e in eps if e["date"] != date]
    eps.append({
        "date": date,
        "title": title,
        "description": desc,
        "file": name,
        "bytes": os.path.getsize(dest),
        "seconds": duration(dest),
        "published": format_datetime(dt.datetime.now(dt.timezone.utc)),
    })

    cutoff = (dt.date.today() - dt.timedelta(days=KEEP_DAYS)).isoformat()
    keep = []
    for e in sorted(eps, key=lambda e: e["date"], reverse=True):
        if e["date"] < cutoff:
            p = os.path.join(eps_dir, e["file"])
            if os.path.exists(p):
                os.remove(p)
        else:
            keep.append(e)
    json.dump(keep, open(index_path, "w"), indent=2)

    items = "".join(
        f"""<item>
<title>{escape(e['title'])}</title>
<guid isPermaLink="false">triage-{e['date']}</guid>
<pubDate>{e['published']}</pubDate>
<enclosure url="{BASE}/episodes/{e['file']}" length="{e['bytes']}" type="audio/mpeg"/>
<itunes:duration>{e['seconds']}</itunes:duration>
<description>{escape(e['description'])}</description>
</item>
"""
        for e in keep
    )
    feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:itunes="http://www.itunes.com/dtds/podcast-1.0.dtd">
<channel>
<title>{escape(SHOW_TITLE)}</title>
<link>{BASE}/</link>
<description>{escape(SHOW_DESC)}</description>
<language>en-us</language>
<itunes:author>Sam Dengler</itunes:author>
<itunes:image href="{BASE}/cover.jpg"/>
<image><url>{BASE}/cover.jpg</url><title>{escape(SHOW_TITLE)}</title><link>{BASE}/</link></image>
<itunes:explicit>false</itunes:explicit>
<itunes:block>Yes</itunes:block>
{items}</channel>
</rss>
"""
    open(os.path.join(root, "feed.xml"), "w").write(feed)
    print(f"published {name}, {len(keep)} episodes in feed")


if __name__ == "__main__":
    main()
