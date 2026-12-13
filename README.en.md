![Cinenauta for Windows](assets/github-cinenauta.png)

# Cinenauta for Windows

[Leia em português](README.md)

Cinenauta is a free, open-source media player for your own local videos, M3U playlists and Xtream Codes sources. Browse live TV, movies and series, and resume playback across sessions on the same Windows profile.

## Run from source

1. Install 64-bit Python 3.10 or later and [VLC 3 for Windows, 64-bit](https://www.videolan.org/vlc/download-windows.html).
2. Ensure Microsoft Edge WebView2 is installed, then run `python -m pip install -r requirements.txt`.
3. Extract the ZIP and open `Cinenauta.exe` from the extracted folder. From source, open `Abrir IPTV.cmd` or run `python cinenauta.py`. The repository's `build-release.ps1` builds the preview ZIP from an explicit list of application files.

The first-run tour opens the source picker when it ends. Open **Settings → Sources** anytime to add Xtream Codes accounts or M3U files and URLs. Name, rename, and switch between saved sources. Windows DPAPI encrypts saved connections for the current Windows user. Watch history stays in a local database.

**Settings → About** checks for stable updates on [GitHub Releases](https://github.com/haevn-lab/cinenauta/releases). Extract the new ZIP into a folder and run the new launcher to update. Saved data stays in your local Windows profile.

Movies and series adapt the number of covers per row to the window width. Search and sorting are above the grid, with categories on the left. Select a season to see its episode list. Episode stills and cast portraits appear when available. The app can load TMDB credits when a static catalog is available on GitHub Releases. **Settings → Metadata** shows whether a catalog is available.

**My list** shows saved titles and watch history. Click the star in the catalog or on a title’s detail page to add or remove it. Earlier favorites and queued titles are combined without duplicates. Drag saved titles to reorder them or move them into a folder. Each source has its own local list.

Open a local file or a video URL from **Settings → Sources**. Click the video to pause or resume. In the movies and series player, use `K` for play or pause, `J` or `L` to skip ten seconds, `M` to mute and `F` to toggle fullscreen.

The project distributes the player code. It does not include subscriptions or playlists. Use sources you are authorized to access. The code is released under the [MIT license](LICENSE). See [SECURITY.md](SECURITY.md) to report a security issue.
