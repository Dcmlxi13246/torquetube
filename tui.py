import curses
import os
import signal
import sys

from core import search, subscriptions, history, length, play
from db import approve, unapprove, reject, allow, forget_rejections
from filters import block, unblock

HELP = "Enter play  / search  s subs  H history  h hidden  o approved  a/u/x/b  q quit"
REVIEW_HELP = "Enter play  r restore  h or Esc back  q quit"
SUBS = object()  # marks "load subscriptions"
HISTORY = object()  # marks "load history"
resized = False

def on_resize(signum, frame):
    global resized
    resized = True

def draw(screen, header, videos, selected, top, message, help_line=HELP):
    global resized
    size = os.get_terminal_size()
    if curses.is_term_resized(size.lines, size.columns):
        curses.resizeterm(size.lines, size.columns)
        resized = True
    if resized:
        resized = False
        screen.clear()  # repaint every cell, not only changed ones
    else:
        screen.erase()
    height, width = screen.getmaxyx()
    screen.addnstr(0, 0, header, width - 1, curses.A_BOLD)
    for row, video in enumerate(videos[top:top + height - 2]):
        text = f"{length(video):>10}  {video['title']}  [{video.get('channel')}]"
        if "reason" in video:
            text = f"({video['reason']}) " + text.lstrip()
        style = curses.A_REVERSE if top + row == selected else curses.A_NORMAL
        screen.addnstr(row + 1, 0, text, width - 1, style)
    screen.addnstr(height - 1, 0, message or help_line, width - 1)
    screen.refresh()

def ask(screen, prompt):
    """Read a line of text. Returns None if Esc is pressed."""
    text = ""
    curses.curs_set(1)
    while True:
        height, width = screen.getmaxyx()
        screen.move(height - 1, 0)
        screen.clrtoeol()
        screen.addnstr((prompt + text)[-(width - 1):], width - 1)
        screen.refresh()
        try:
            key = screen.get_wch()
        except curses.error:  # nothing typed yet
            continue
        if key == "\x1b":
            text = None
            break
        if key in ("\n", "\r", curses.KEY_ENTER):
            text = text.strip()
            break
        if key in ("\b", "\x7f", curses.KEY_BACKSPACE):
            text = text[:-1]
        elif isinstance(key, str) and key.isprintable():
            text += key
    curses.curs_set(0)
    return text

def explain(error):
    text = str(error)
    if "429" in text or "not a bot" in text:
        return "YouTube is limiting requests. Wait before trying again."
    return f"failed: {text}"

def main(screen, query):
    curses.curs_set(0)
    curses.use_default_colors()  # keep the terminal's own background
    signal.signal(signal.SIGWINCH, on_resize)
    screen.timeout(500)
    curses.set_escdelay(25)  # react to Esc at once
    videos, hidden = [], []
    selected = top = 0
    back_to = 0  # where you were before opening the hidden list
    review = False
    message = ""
    pending = query  # what is waiting to load
    title = ""
    only_approved = False
    last = ""  # the last search

    while True:
        items = hidden if review else videos
        selected = max(0, min(selected, len(items) - 1))
        rows = max(1, screen.getmaxyx()[0] - 2)
        top = max(0, min(max(top, selected - rows + 1), selected))
        header = f"TorqueTube   {title}   hidden: {len(hidden)}"
        if only_approved:
            header += "   [approved only]"
        if review:
            header = f"TorqueTube   hidden videos: {len(hidden)}"
        help_line = REVIEW_HELP if review else HELP

        if pending:
            draw(screen, header, items, selected, top, "loading...", help_line)
            try:
                if pending is SUBS:
                    videos, hidden, skipped = subscriptions()
                    title = "subscriptions"
                    if skipped:
                        message = "could not load: " + ", ".join(skipped)
                    elif not videos:
                        message = "nothing to show (approve channels with a)"
                elif pending is HISTORY:
                    videos, hidden = history(), []
                    title = "history"
                else:
                    videos, hidden = search(pending, only_approved)
                    title = f"search: {pending}"
                    last = pending
                selected = top = 0
                review = False
            except Exception as error:
                message = explain(error)
            pending = ""
            curses.flushinp()
            continue

        draw(screen, header, items, selected, top, message, help_line)
        key = screen.getch()
        if key == -1:
            continue
        message = ""
        video = items[selected] if items else None

        if key == ord("q"):
            break
        elif key in (curses.KEY_DOWN, ord("j")):
            selected += 1
        elif key in (curses.KEY_UP, ord("k")):
            selected -= 1
        elif key == ord("h") or (key == 27 and review):
            review = not review
            if review:
                back_to, selected = selected, 0
            else:
                selected = back_to
        elif key in (curses.KEY_ENTER, 10, 13) and video:
            draw(screen, header, items, selected, top,
                 "playing... (q in mpv to return)", help_line)
            message = play(video, remember=not review)
            curses.flushinp()
        elif review:
            if key == ord("r") and video:
                if video["reason"] == "blocked channel":
                    if ask(screen, f"unblock {video['channel']}? (y/n) ") != "y":
                        continue
                    unblock(video["channel_id"])
                    forget_rejections(video["channel"])
                    back = [v for v in hidden
                            if v.get("channel_id") == video["channel_id"]]
                else:
                    back = [video]
                for v in back:
                    allow(v)
                ids = {v["id"] for v in back}
                hidden = [v for v in hidden if v["id"] not in ids]
                videos += [{k: x for k, x in v.items() if k != "reason"} for v in back]
                message = f"restored {len(back)}"
        elif key == ord("/"):
            pending = ask(screen, "search: ")
        elif key == ord("s"):
            pending = SUBS
        elif key == ord("H"):
            pending = HISTORY
        elif key == ord("o"):
            only_approved = not only_approved
            message = "approved only: " + ("on" if only_approved else "off")
            if title.startswith("search"):
                pending = last  # reload from the cache
        elif video and key in (ord("a"), ord("u"), ord("x"), ord("b")):
            channel = video.get("channel_id")
            if key == ord("x"):
                reject(video)
                videos = [v for v in videos if v["id"] != video["id"]]
                hidden.append({**video, "reason": "rejected"})
                message = "noted: not for you"
            elif not channel:
                message = "no channel ID for this video"
            elif key == ord("a"):
                approve(video)
                message = f"approved: {video['channel']}"
            elif key == ord("u"):
                unapprove(video)
                message = f"removed from subs: {video['channel']}"
                if title == "subscriptions":
                    videos = [v for v in videos if v.get("channel_id") != channel]
            elif ask(screen, f"block {video['channel']}? (y/n) ") == "y":
                block(video)
                gone = [v for v in videos if v.get("channel_id") == channel]
                for v in gone:
                    reject(v)
                    hidden.append({**v, "reason": "blocked channel"})
                videos = [v for v in videos if v.get("channel_id") != channel]
                message = f"blocked: {video['channel']}"

curses.wrapper(main, " ".join(sys.argv[1:]))
