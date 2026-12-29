# TorqueTube
 
A terminal YouTube client for Linux, built for focused watching: no ads, no Shorts,
no home feed, no autoplay, and filters for the videos you don't want.
 
> **Note:** TorqueTube gets videos through yt-dlp, which goes against YouTube's
> Terms of Service. It is a personal project. Use it at your own risk, and don't
> sign in with your Google account.
 
## Features
 
- Search, and play in mpv
- Shorts removed (anything of 3 minutes or less is dropped from search)
- Built-in word filter, channel blocking and per-video rejection
- Review hidden videos and restore them
- Approved channels, with their latest videos in one list
- Watch history, stored only on your computer
- Results cached for one hour, to make fewer requests
 
## Install (Arch and Arch-based distros)
 
```sh
sudo pacman -Syu --needed git python mpv yt-dlp yt-dlp-ejs deno
git clone https://github.com/YOUR_USERNAME/torquetube.git ~/torquetube
```
 
For a private repository, you need to be a collaborator. Log in first with
`gh auth login` (package `github-cli`), then clone with
`gh repo clone YOUR_USERNAME/torquetube ~/torquetube`.
 
Add the `torquetube` command:
 
```sh
mkdir -p ~/.local/bin
cp ~/torquetube/torquetube ~/.local/bin/
chmod +x ~/.local/bin/torquetube
```
 
If your shell says `command not found` (bash):
 
```sh
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```
 
Keep the code in `~/torquetube`, because the command looks for it there.
 
## Usage
 
```sh
torquetube                 # start empty
torquetube linux kernel    # start with a search
```
 
| Key | Action |
|---|---|
| `/` | Search (`Esc` cancels) |
| `Enter` | Play (`q` in mpv returns to the list) |
| `j` / `k` or arrows | Move |
| `s` | Latest videos from approved channels |
| `H` | Watch history |
| `h` | Show hidden videos (`h` or `Esc` goes back) |
| `r` | In the hidden list: restore a video, or unblock its channel |
| `o` | Approved channels only, on or off (search) |
| `a` | Approve the channel |
| `u` | Remove the channel from approved |
| `x` | Reject this video |
| `b` | Block the channel (asks first) |
| `q` | Quit |
 
`a`, `u` and `b` don't work in the history list.
 
### First steps
 
1. Press `/` and search for something.
2. Press `a` on channels you like, then `s` to see their newest videos.
3. Press `x` or `b` on anything you don't want.
4. Press `h` now and then, to check nothing good was hidden.
 
## Filtering
 
- **Words:** edit `BLOCKED_WORDS` in `filters.py`.
- **Shorts:** never shown, not even in the hidden list. Some short regular videos
  are lost too.
- **Learning filter (experimental):** `python learn.py <search words>` scores
  results from what you watch and reject (0 = likely wanted, 1 = likely not).
  It does not hide anything yet.
 
## Your data
 
| What | Where |
|---|---|
| History, approved and rejected videos | `~/.local/share/torquetube/torquetube.db` |
| Blocked channels | `~/.local/share/torquetube/blocked.txt` |
| Cache | `$XDG_RUNTIME_DIR/torquetube` |
 
None of this is part of the repository. Cached entries expire after an hour, and
the cache is cleared at reboot.
 
## Troubleshooting
 
- **Videos stop playing or search fails:** update with `sudo pacman -Syu`. YouTube
  changes often, and a fix may take a while to reach yt-dlp.
- **"YouTube is limiting requests":** stop and try again later.
- **Choppy video on older graphics hardware:** add to `~/.config/mpv/mpv.conf`:
 
  ```
  ytdl-format=bestvideo[vcodec^=avc1][height<=?1080]+bestaudio/best
  hwdec=auto-safe
  ```
 
