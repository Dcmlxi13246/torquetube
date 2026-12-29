import re
from pathlib import Path

SHORT_LIMIT = 180  # seconds
BLOCK_FILE = Path.home() / ".local/share/torquetube/blocked.txt"

BLOCKED_WORDS = re.compile(
    r"\b(funny|funniest|memes?|skibidi|pranks?|try not to laugh|funny moments)\b",
    re.IGNORECASE,
)

def load_blocked():
    if not BLOCK_FILE.exists():
        return set()
    return {line.split("\t")[0] for line in BLOCK_FILE.read_text().splitlines()}

def block(video):
    BLOCK_FILE.parent.mkdir(parents=True, exist_ok=True)
    with BLOCK_FILE.open("a") as file:
        file.write(f"{video['channel_id']}\t{video['channel']}\n")

def unblock(channel_id):
    if BLOCK_FILE.exists():
        lines = BLOCK_FILE.read_text().splitlines(keepends=True)
        BLOCK_FILE.write_text(
            "".join(l for l in lines if l.split("\t")[0] != channel_id))

def is_short(video):
    """Shorts are dropped for good: never listed, never reviewable."""
    if "/shorts/" in video["url"]:
        return True
    # feed and history entries have no "duration" key; search results do
    return "duration" in video and (video["duration"] or 0) <= SHORT_LIMIT

def why_hidden(video, blocked, rejected, allowed, text):
    """Returns why a video is hidden, or None if it should be shown."""
    if video.get("channel_id") in blocked:
        return "blocked channel"
    if video["id"] in rejected:
        return "rejected"
    if video["id"] not in allowed and BLOCKED_WORDS.search(text):
        return "word filter"
    return None
