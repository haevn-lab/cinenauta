# Cinenauta for Windows

[Leia em português](README.md)

Cinenauta is a free, open-source media player for your own local videos, M3U playlists and Xtream Codes sources. Browse live TV, movies and series, and resume playback across sessions on the same Windows profile.

## Run from source

1. Install 64-bit Python 3.10 or later and [VLC 3 for Windows, 64-bit](https://www.videolan.org/vlc/download-windows.html).
2. Ensure Microsoft Edge WebView2 is installed, then run `python -m pip install -r requirements.txt`.
3. Open `Abrir IPTV.cmd` or run `python cinenauta.py`.

Open **Settings → Sources** to connect to Xtream Codes or to import an M3U file or URL. Saved connections are encrypted for the current Windows user via DPAPI. Your watch history stays in a local database.

Movies and series have independent category and catalog scrolling, adjustable grid density, favorites, watched status, and playback progress. Cast search uses the metadata supplied by your source and can match TMDB filmographies to your catalog when you configure a TMDB read token in `CINENAUTA_TMDB_TOKEN`.

The project distributes the player code. It does not include subscriptions or playlists. Use sources you are authorized to access. The code is released under the [MIT license](LICENSE). See [SECURITY.md](SECURITY.md) to report a security issue.
