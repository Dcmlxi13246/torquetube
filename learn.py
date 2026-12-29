import math
import re
import sys
from collections import Counter

from db import connect, rejected

COMMON = set("a an and are as at be by for from how i in is it its my of on or "
             "the this to was what why with you your".split())

def words(title, channel):
    found = set(re.findall(r"\w{2,}", title.lower())) - COMMON
    found.add("channel:" + (channel or "").lower())
    return found

def train():
    with connect() as db:
        watched = db.execute("SELECT id, title, channel FROM history").fetchall()
    bad = {row[0]: words(row[1], row[2]) for row in rejected()}
    good = {row[0]: words(row[1], row[2]) for row in watched if row[0] not in bad}
    return {
        "good": Counter(w for found in good.values() for w in found),
        "bad": Counter(w for found in bad.values() for w in found),
        "good_total": len(good),
        "bad_total": len(bad),
    }

def score(video, model):
    """0 means looks like what you watch, 1 like what you reject."""
    good_total, bad_total = model["good_total"], model["bad_total"]
    if not good_total or not bad_total:
        return 0.5
    odds = 0.0
    for word in words(video["title"], video.get("channel")):
        good, bad = model["good"][word], model["bad"][word]
        if good or bad:  # ignore words never seen before
            usual = (good + bad) / (good_total + bad_total)
            odds += math.log((bad + usual) / (bad_total + 1))
            odds -= math.log((good + usual) / (good_total + 1))
    return 1 / (1 + math.exp(-max(-30, min(30, odds))))

if __name__ == "__main__":
    from core import search

    model = train()
    print(f"examples: {model['good_total']} watched, {model['bad_total']} rejected")
    if len(sys.argv) > 1:
        videos, _ = search(" ".join(sys.argv[1:]))
        for video in videos:
            print(f"{score(video, model):.2f}  {video['title']}  [{video.get('channel')}]")
