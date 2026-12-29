import subprocess
import sys

import yt_dlp

from db import add_history, approve, approved
from filters import is_allowed, load_blocked, block
from cache import cached

args = sys.argv[1:]
only_approved = "--approved" in args
query = " ".join(a for a in args if a != "--approved")
if not query:
    sys.exit("usage: python search.py [--approved] <words>")

def fetch_results():
    with yt_dlp.YoutubeDL({"extract_flat": True, "quiet": True}) as ydl:
        result = ydl.extract_info(f"ytsearch20:{query}", download=False)
        return ydl.sanitize_info(result)["entries"]

entries = cached(f"search:{query}", fetch_results)

blocked = load_blocked()
videos = [v for v in entries if is_allowed(v, blocked)]
if only_approved:
    channels = approved()
    videos = [v for v in videos if v.get("channel_id") in channels]

for number, video in enumerate(videos, 1):
    minutes, seconds = divmod(int(video["duration"]), 60)
    hours, minutes = divmod(minutes, 60)
    length = f"{hours}:{minutes:02}:{seconds:02}" if hours else f"{minutes}:{seconds:02}"
    print(f"{number:2}. {length}  {video['title']}  [{video.get('channel')}]")

print(f"hidden: {len(entries) - len(videos)}")

choice = input("number to play, a+number approve, b+number block, Enter to quit: ").strip()
number = choice.lstrip("ab")

if number.isdigit() and 1 <= int(number) <= len(videos):
    video = videos[int(number) - 1]
    if choice[0] in "ab" and not video.get("channel_id"):
        print("no channel ID for this video")
    elif choice[0] == "a":
        approve(video)
        print("approved:", video["channel"])
    elif choice[0] == "b":
        block(video)
        print("blocked:", video["channel"])
    elif subprocess.run(["mpv", video["url"]]).returncode == 0:
        add_history(video)
