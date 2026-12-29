import subprocess
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

from db import add_history, approved
from filters import BLOCKED_WORDS, load_blocked

FEED = "https://www.youtube.com/feeds/videos.xml?playlist_id=UULF"
NS = {"a": "http://www.w3.org/2005/Atom",
      "yt": "http://www.youtube.com/xml/schemas/2015"}

def fetch(channel_id, name):
    with urllib.request.urlopen(FEED + channel_id[2:], timeout=15) as response:
        root = ET.fromstring(response.read())
    for entry in root.findall("a:entry", NS):
        video_id = entry.findtext("yt:videoId", namespaces=NS)
        yield {
            "id": video_id,
            "title": entry.findtext("a:title", namespaces=NS),
            "channel": name,
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "date": entry.findtext("a:published", namespaces=NS)[:10],
        }

channels = approved()
if not channels:
    sys.exit("no approved channels yet")

blocked = load_blocked()
videos = []

for channel_id, name in channels.items():
    if channel_id in blocked:
        continue
    try:
        videos += cached(f"feed:{channel_id}", lambda: list(fetch(channel_id, name)))
    except urllib.error.HTTPError as error:
        if error.code in (403, 429):
            sys.exit("YouTube is limiting requests. Try again later.")
        print(f"skipped {name}: HTTP {error.code}")
    except urllib.error.URLError as error:
        print(f"skipped {name}: {error.reason}")

videos = [v for v in videos if not BLOCKED_WORDS.search(v["title"])]
videos.sort(key=lambda v: v["date"], reverse=True)
videos = videos[:20]

for number, video in enumerate(videos, 1):
    print(f"{number:2}. {video['date']}  {video['title']}  [{video['channel']}]")

choice = input("number to play, Enter to quit: ").strip()
if choice.isdigit() and 1 <= int(choice) <= len(videos):
    video = videos[int(choice) - 1]
    if subprocess.run(["mpv", video["url"]]).returncode == 0:
        add_history(video)
