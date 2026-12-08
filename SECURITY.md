# Security

Report security issues privately using the repository’s **Security → Report a vulnerability** feature when available. Otherwise, open an issue requesting a private contact channel and omit the reproduction details.

Do not include account credentials, complete playlist URLs or saved profiles. Replace all private material with redacted or synthetic examples.

## Data handling

Saved Xtream connections, M3U locations, and optional TMDB tokens are encrypted locally using Windows DPAPI. Favorites, the viewing queue, and watch history are stored in a local SQLite database. Catalog, playback and artwork requests are sent to the sources added by the user. Configuring TMDB enables lookups for metadata, images, and cast searches.

Prefer HTTPS wherever your provider supports it. The native player and WebView2 process remote media and metadata, so keep Windows, WebView2 and VLC updated.
