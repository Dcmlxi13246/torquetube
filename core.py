import subprocess
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

import yt_dlp

from cache import cached
from db import add_history, allowed, approved, rejected, watched
from filters import is_short, load_blocked, why_hidden

FEED = "https://www.youtube.com/feeds/videos.xml?playlist_id=UULF"
NS = {"a": "http://www.w3.org/2005/Atom",
      "yt": "http://www.youtube.com/xml/schemas/2015"}

class Silent:
    """Stops yt-dlp printing over the interface."""
    def debug(self, message): pass
    def warning(self, message): pass
    def error(self, message): pass

def sort_out(videos, with_channel_name=True):
    """Split into (shown, hidden). Shorts go into neither."""
    blocked, ok = load_blocked(), allowed()
    gone = {row[0] for row in rejected()}
    shown, hidden = [], []
    for video in videos:
        if is_short(video):
            continue
        text = video["title"]
        if with_channel_name:
            text += " " + (video.get("channel") or "")
        reason = why_hidden(video, blocked, gone, ok, text)
        if reason:
            hidden.append({**video, "reason": reason})
        else:
            shown.append(video)
    return shown, hidden

def search(query, only_approved=False):
    def fetch():
        options = {"extract_flat": True, "quiet": True, "logger": Silent()}
        with yt_dlp.YoutubeDL(options) as ydl:
            result = ydl.extract_info(f"ytsearch20:{query}", download=False)
            return ydl.sanitize_info(result)["entries"]

    shown, hidden = sort_out(cached(f"search:{query}", fetch))
    if only_approved:
        channels = approved()
        shown = [v for v in shown if v.get("channel_id") in channels]
    return shown, hidden

def fetch_feed(channel_id, name):
    with urllib.request.urlopen(FEED + channel_id[2:], timeout=15) as response:
        root = ET.fromstring(response.read())
    videos = []
    for entry in root.findall("a:entry", NS):
        video_id = entry.findtext("yt:videoId", namespaces=NS)
        videos.append({
            "id": video_id,
            "title": entry.findtext("a:title", namespaces=NS),
            "channel": name,
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "date": entry.findtext("a:published", namespaces=NS)[:10],
        })
    return videos

def subscriptions():
    blocked = load_blocked()
    videos, skipped = [], []
    for channel_id, name in approved().items():
        if channel_id in blocked:
            continue
        try:
            found = cached(f"feed:{channel_id}", lambda: fetch_feed(channel_id, name))
        except urllib.error.HTTPError as error:
            if error.code in (403, 429):
                raise RuntimeError("429: limited")  # stop, don't keep asking
            skipped.append(name)
            continue
        except urllib.error.URLError:
            skipped.append(name)
            continue
        videos += [{**video, "channel_id": channel_id} for video in found]

    videos.sort(key=lambda v: v["date"], reverse=True)
    # you approved these channels, so only titles are checked, not their names
    shown, hidden = sort_out(videos, with_channel_name=False)
    return shown[:20], hidden, skipped

def history():
    return [{"id": video_id, "title": title, "channel": channel, "date": date,
             "url": f"https://www.youtube.com/watch?v={video_id}"}
            for video_id, title, channel, date in watched()]

def length(video):
    if "duration" not in video:
        return video["date"]  # feeds and history give a date, not a length
    minutes, seconds = divmod(int(video["duration"]), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02}:{seconds:02}" if hours else f"{minutes}:{seconds:02}"

def play(video, remember=True):
    command = ["mpv", "--no-terminal", "--force-window=immediate", video["url"]]
    if subprocess.run(command, stderr=subprocess.DEVNULL).returncode != 0:
        return "mpv could not play that video"
    if remember:
        add_history(video)
    return ""
