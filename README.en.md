# Cinenauta for Windows

[Leia em português](README.md)

Cinenauta is a free, open-source media player for your own local videos, M3U playlists and Xtream Codes sources. Browse live TV, movies and series, and resume playback across sessions on the same Windows profile.

## Run from source

1. Install 64-bit Python 3.10 or later and [VLC 3 for Windows, 64-bit](https://www.videolan.org/vlc/download-windows.html).
2. Ensure Microsoft Edge WebView2 is installed, then run `python -m pip install -r requirements.txt`.
3. To build the Windows launcher, run `powershell -NoProfile -ExecutionPolicy Bypass -File .\build-launcher.ps1` in the project folder, then open `Cinenauta.exe` from that folder. You can also open `Abrir IPTV.cmd` or run `python cinenauta.py` during development.

Open **Settings → Sources** to connect to Xtream Codes or to import an M3U file or URL. Saved connections are encrypted for the current Windows user via DPAPI. Your watch history stays in a local database.

Movies and series show six covers per row and scroll independently of the category list. The title and actor search shares a toolbar with the filters. Select a season and browse episodes horizontally. Episode stills and cast portraits appear when available. Add a TMDB read token in **Settings → Language** or use `CINENAUTA_TMDB_TOKEN` to match TMDB filmographies to your catalog.

The **Favorites** tab appears when the current section has saved favorites. Add titles from their detail page to **Queue**, which holds movies and series together in a custom order. Use the arrows in the queue to reorder titles. Each source has its own locally saved queue.

The project distributes the player code. It does not include subscriptions or playlists. Use sources you are authorized to access. The code is released under the [MIT license](LICENSE). See [SECURITY.md](SECURITY.md) to report a security issue.
