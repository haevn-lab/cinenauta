"""Catalog client for Xtream Codes-compatible providers."""
from concurrent.futures import ThreadPoolExecutor
import json
from dataclasses import dataclass
from http.client import IncompleteRead, RemoteDisconnected
from math import isfinite
from urllib.error import HTTPError
from urllib.parse import quote, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class Channel:
    name: str
    category: str
    stream_id: str
    cover: str = ""


@dataclass(frozen=True)
class Title:
    name: str
    category: str
    stream_id: str
    extension: str
    cover: str = ""
    duration: int = 0
    added: int = 0
    year: int = 0
    backdrop: str = ""
    released: str = ""
    rating: float = 0
    popularity: float = 0
    tmdb_id: str = ""
    cast: str = ""
    season_number: int = 0
    episode_number: int = 0


def numeric_id(value):
    value = str(value)
    return value if value.isascii() and value.isdecimal() else ""


def positive_number(value):
    try:
        number = float(str(value).strip().replace(",", "."))
        return number if isfinite(number) and number > 0 else 0
    except ValueError:
        return 0


def episode_duration(details, item):
    for source in (details, item):
        seconds = positive_number(source.get("duration_secs"))
        if not seconds:
            value = str(source.get("duration") or "").strip()
            parts = value.split(":")
            if len(parts) in (2, 3) and all(numeric_id(part) for part in parts):
                try:
                    units = [int(part) for part in parts]
                    if all(unit < 60 for unit in units[1:]):
                        seconds = sum(unit * 60 ** power for power, unit in enumerate(reversed(units)))
                except ValueError:
                    continue
            elif len(parts) == 1:
                seconds = positive_number(value)
        if seconds:
            return round(seconds * 1000)
    return 0


def media_extension(item):
    value = str(item.get("container_extension") or "").lower().lstrip(".")
    return value if value.isascii() and value.isalnum() else "mp4"


class XtreamAccountError(ValueError):
    """The provider returned an account that cannot connect."""


class Xtream:
    def __init__(self, server, username, password):
        parts = urlsplit(server.strip())
        if (parts.scheme not in ("http", "https") or not parts.hostname
                or parts.username is not None or parts.query or parts.fragment):
            raise ValueError("Informe o endereço do servidor com http:// ou https://.")
        _ = parts.port
        if not username or not password:
            raise ValueError("Preencha o usuário e a senha.")
        path = parts.path.rstrip("/").removesuffix("/player_api.php")
        self.server = urlunsplit((parts.scheme, parts.netloc, path, "", ""))
        self.username = username
        self.password = password

    def request(self, action=None, **params):
        query = {"username": self.username, "password": self.password}
        if action:
            query["action"] = action
        query.update(params)
        request = Request(f"{self.server}/player_api.php?{urlencode(query)}",
                          headers={"Accept": "application/json", "User-Agent": "IPTV-Windows"})
        with urlopen(request, timeout=12) as response:
            data = response.read(32 * 1024 * 1024 + 1)
        if len(data) > 32 * 1024 * 1024:
            raise ValueError("O catálogo excede o limite deste protótipo.")
        return json.loads(data)

    def preferred_output(self):
        account = self.request()
        profile = account.get("user_info") if isinstance(account, dict) else None
        if not isinstance(profile, dict):
            raise ValueError("O servidor não aceitou a conexão. Confira os dados.")
        if str(profile.get("auth")).lower() not in ("1", "true"):
            raise XtreamAccountError("O servidor não aceitou o usuário ou a senha. Confira os dados.")
        if str(profile.get("status", "Active")).lower() != "active":
            raise XtreamAccountError("A conta está inativa no servidor.")
        formats = profile.get("allowed_output_formats")
        return "ts" if isinstance(formats, list) and "m3u8" not in formats and "ts" in formats else "m3u8"

    def live_catalog(self):
        output = self.preferred_output()
        return self.live_channels(), output

    def catalog_data(self, category_action, list_action):
        with ThreadPoolExecutor(max_workers=2) as pool:
            categories = pool.submit(self.categories, category_action)
            items = self.request(list_action)
            return categories.result(), items

    def live_channels(self):
        names, streams = self.catalog_data("get_live_categories", "get_live_streams")
        if not isinstance(streams, list):
            raise ValueError("O servidor não retornou uma lista de canais.")
        channels = []
        for item in streams:
            if not isinstance(item, dict):
                continue
            stream_id = numeric_id(item.get("stream_id"))
            if stream_id:
                category = names.get(str(item.get("category_id")), "Outros")
                channels.append(Channel(str(item.get("name") or stream_id), category, stream_id,
                                        str(item.get("stream_icon") or "")))
        return channels

    def categories(self, action):
        categories = self.request(action)
        if not isinstance(categories, list):
            return {}
        return {str(item.get("category_id")): str(item.get("category_name") or "Outros")
                for item in categories if isinstance(item, dict)}

    def on_demand_catalog(self, section):
        category_action, list_action, id_key = {
            "Filmes": ("get_vod_categories", "get_vod_streams", "stream_id"),
            "Séries": ("get_series_categories", "get_series", "series_id"),
        }[section]
        categories, items = self.catalog_data(category_action, list_action)
        if not isinstance(items, list):
            raise ValueError("O servidor não retornou um catálogo válido.")
        titles = []
        for item in items:
            if not isinstance(item, dict) or not (stream_id := numeric_id(item.get(id_key))):
                continue
            name = str(item.get("name") or item.get("title") or stream_id)
            category = categories.get(str(item.get("category_id")), "Outros")
            cover = str(item.get("cover") or item.get("stream_icon") or "")
            added = numeric_id(item.get("added") or item.get("last_modified"))
            released = str(item.get("release_date") or item.get("releaseDate") or "")
            year = numeric_id(str(item.get("year") or released)[:4])
            rating = positive_number(item.get("rating")) or positive_number(item.get("rating_5based")) * 2
            backdrop = item.get("backdrop_path")
            if isinstance(backdrop, list):
                backdrop = next((path for path in backdrop if isinstance(path, str) and path), "")
            titles.append(Title(name, category, stream_id, media_extension(item), cover,
                                added=int(added or 0), year=int(year or 0),
                                backdrop=backdrop if isinstance(backdrop, str) else "", released=released[:10],
                                rating=min(10, rating), popularity=positive_number(item.get("popularity")),
                                tmdb_id=numeric_id(item.get("tmdb_id") or item.get("tmdb")),
                                cast=str(item.get("cast") or item.get("actors") or "")))
        return titles

    def series_episodes(self, series):
        return self.title_details("Séries", series)[1]

    def title_details(self, section, title):
        if section == "Filmes":
            data = self.request("get_vod_info", vod_id=title.stream_id)
            return (data.get("info") or {}, []) if isinstance(data, dict) else ({}, [])
        try:
            data = self.request("get_series_info", series_id=title.stream_id)
        except (HTTPError, ConnectionResetError, RemoteDisconnected, IncompleteRead) as error:
            if isinstance(error, HTTPError) and error.code not in (502, 503, 504):
                raise
            data = self.request("get_series_info", series_id=title.stream_id)
        info = data.get("info") or {} if isinstance(data, dict) else {}
        groups = data.get("episodes") if isinstance(data, dict) else None
        if isinstance(groups, dict):
            groups = groups.items()
        elif isinstance(groups, list):
            groups = enumerate(groups)
        else:
            raise ValueError("O servidor não retornou uma lista de episódios.")
        episodes = []
        for group, items in groups:
            if not isinstance(items, list):
                continue
            for item in items:
                if not isinstance(item, dict) or not (stream_id := numeric_id(item.get("id"))):
                    continue
                season = numeric_id(item.get("season", group)) or "0"
                number = numeric_id(item.get("episode_num")) or str(len(episodes) + 1)
                name = str(item.get("title") or f"Episódio {number}")
                details = item.get("info")
                details = details if isinstance(details, dict) else {}
                cover = details.get("movie_image") or details.get("cover") or item.get("image") or ""
                episode = Title(f"{number}. {name}", f"Temporada {season}", stream_id,
                                media_extension(item), cover=str(cover), duration=episode_duration(details, item),
                                season_number=int(season), episode_number=int(number))
                episodes.append((int(season), int(number), episode))
        return info, [episode for _, _, episode in sorted(episodes, key=lambda item: item[:2])]

    def live_url(self, channel, output):
        return self.media_url("live", channel.stream_id, output)

    def media_url(self, kind, stream_id, extension):
        user = quote(self.username, safe="")
        password = quote(self.password, safe="")
        return f"{self.server}/{kind}/{user}/{password}/{stream_id}.{extension}"

    @staticmethod
    def resolve_on_demand_url(source):
        # Some providers redirect VOD to a separate server. Resolve the media
        # address before passing it to the player, without downloading the file.
        request = Request(source, headers={"Range": "bytes=0-1023"})
        with urlopen(request, timeout=8) as response:
            return response.url
