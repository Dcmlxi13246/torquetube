# TorqueTube: design (27 December 2026)

## Goal
A personal, Linux, YouTube-like app with access to YouTube, without ads, Shorts, cringe or meme videos, and without addictive features.

## Stack
- Language: Python
- Data: yt-dlp (unmodified, replaceable; needs Deno and yt-dlp-ejs for YouTube)
- Player: mpv
- Interface: terminal, curses
- Terminals: kitty for real thumbnails; Alacritty (main terminal) has no image support, so chafa or text only there
- Storage: SQLite

## Structure
UI -> our logic (filters, cache, database) -> yt-dlp -> YouTube; playback in mpv.
Keep filters, database and yt-dlp code separate from screen code, so a graphical UI can be added later.

## Behaviour
- No home feed, autoplay or endless scroll.
- Shorts removed completely: hide /shorts/ links and everything of 3 minutes or less (search and pasted links). Subscriptions use the UULF playlist feed (UC -> UULF in the channel ID; undocumented).
- Filtering: built-in word list, Naive Bayes classifier on titles and channel names (watched = good, blocked = bad), one-key block channel, optional approved-channels-only mode with one-key approve, "hidden: N" line with review (never Shorts).
- Optional: import subscriptions from Google Takeout.
- Cache: in $XDG_RUNTIME_DIR, entries deleted after 1 hour; wiped at reboot (and logout).
- Subscriptions, block/approve lists, filter data and history persist on disk.
- Requests only on user action. No preloading, background refresh or retry loops. On a bot check or rate limit: stop, tell the user, wait. No detection-evasion (fingerprint faking, CAPTCHA solving).
- No Google account sign-in.

## Later ideas (suggested 27 December 2026)
- Categories, editable by the user:
  - Linux development
  - Creative/DIY making (e.g. Plasma Channel, ElectroBOOM)
  - Minecraft, with subcategories Hermitcraft, Life series, and Lifesteal (SB737)
- A way to edit and change preferences.
- Open question: should chosen category channels skip the word filter?

## Progress (29 December 2026)
- Working and confirmed: play, search, Shorts/word/channel filters, history, approved channels and subscriptions, one-hour cache, terminal UI (search, approve, unsubscribe, block, reject, history, approved-only, hidden review with restore). Code is in ~/torquetube.
- Learning filter (learn.py) collects examples and scores, but does not hide anything yet.
- Next: `torquetube` launch command, then turn on the learning filter once there are about 10 watched and 10 rejected examples.
- Later: thumbnails, categories, Google Takeout import.

## Known risks
- Against YouTube's Terms of Service; personal use does not change that.
- Playback can break when YouTube changes, until yt-dlp updates.

## Build stages (learn by doing, verify each)
1. Play one video with mpv
2. Search and list results
3. Shorts and word/channel filters
4. Subscriptions, history, database
5. Terminal interface
6. Learning filter, thumbnails
