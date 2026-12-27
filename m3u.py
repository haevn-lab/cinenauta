"""Read user-supplied M3U catalogs and direct HLS playlists."""
from hashlib import sha256
from datetime import datetime, timezone
from gzip import GzipFile
from io import BytesIO, TextIOWrapper
from pathlib import Path
import re
from threading import Lock
from time import time
from unicodedata import normalize
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import Request, urlopen
from xml.etree.ElementTree import ParseError, iterparse

from xtream import Channel, Title, numeric_id, positive_number

MAX_PLAYLIST_BYTES = 256 * 1024 * 1024
MAX_GUIDE_BYTES = 32 * 1024 * 1024
TV, MOVIES, SERIES = "TV ao vivo", "Filmes", "Séries"
ATTRIBUTE = re.compile(r"""([\w-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s,]+))""")
ATTRIBUTE_NAMES = {
    "group": "group-title", "category": "group-title", "category-name": "group-title",
    "tvg-group": "group-title", "name": "tvg-name", "logo": "tvg-logo",
    "season-number": "season", "tvg-season": "season", "episode-number": "episode",
    "episode-num": "episode", "tvg-episode": "episode", "series-title": "series-name",
    "season-num": "season", "tvg-series-name": "series-name", "show-name": "series-name",
}
EPISODE = re.compile(
    r"(?<![^\W_])(?:s(?:eason)?|t(?:emporada)?|saison|stagione|staffel)[\s._:#-]*"
    r"([0-9]{1,3})[\s._:/#–—-]*(?:[eé](?:p(?:is[oó]dio|isode|isodio)?)?|cap(?:[ií]tulo)?|folge)"
    r"[\s._:#-]*([0-9]{1,4})(?![^\W_])", re.I)
EPISODE_X = re.compile(r"(?<![^\W_])([0-9]{1,2})\s*[x×]\s*([0-9]{1,3})(?![^\W_])", re.I)
EPISODE_ONLY = re.compile(r"(?<![^\W_])(?:ep(?:is[oó]dio|isode|isodio)?|cap(?:[ií]tulo)?)[\s._:#-]*([0-9]{1,4})(?![^\W_])", re.I)
SERIES_GROUP = re.compile(r"\b(series?|seriados?|tv shows?|shows? de tv|temporadas?|novelas?|doramas?|animes?)\b")
MOVIE_GROUP = re.compile(r"\b(filmes?|movies?|films?|peliculas?|cinema|vod|on demand)\b")
LIVE_GROUP = re.compile(r"\b(ao vivo|live|en vivo|en directo|canais|channels|24 ?h(?:oras?)?|24 7|filmes? e series?|movies? and series?)\b")
CHANNEL_NAME = re.compile(r"^canal\s|\b(?:fhd|uhd|24\s*h)\b", re.I)
VIDEO_EXTENSIONS = {".mp4", ".mkv", ".m4v", ".avi", ".mov", ".webm", ".wmv"}
MOVIE_GROUPS = {
    "acao", "aventura", "animacao", "comedia", "action", "adventure", "comedy",
    "crime", "documentarios", "drama", "familia", "family", "horror", "thriller",
    "fantasia", "faroeste", "ficcao", "guerra", "policiais", "romance",
    "suspense", "terror", "nacionais", "legendados", "marvel", "dc",
    "sessao nostalgia", "lancamentos legendados", "especial de natal", "natal",
    "4k", "religiosos", "reelshort", "dramabox", "novelas de fruta",
}


def http_url(value):
    parts = urlsplit(value)
    return parts.scheme in ("http", "https") and bool(parts.hostname) and parts.username is None


def attributes(text):
    result = {}
    for key, double, single, plain in ATTRIBUTE.findall(text):
        key = key.casefold().replace("_", "-")
        result[ATTRIBUTE_NAMES.get(key, key)] = double or single or plain
    return result


def split_info(line):
    quoted = ""
    for index, character in enumerate(line):
        if quoted:
            if character == quoted:
                quoted = ""
        elif character in "\"'" and line[:index].rstrip().endswith("="):
            quoted = character
        elif character == "," and not quoted:
            attrs = attributes(line[:index])
            # Some providers put unescaped quotes and commas inside tvg-name.
            if "group-title" not in attrs and "group-title" in line[index:].lower():
                group = re.search(r'\bgroup-title\s*=\s*"([^"]*)"\s*,', line[index:], re.I)
                if group:
                    attrs = attributes(line[:index + group.end() - 1])
                    attrs["group-title"] = group[1]
                    index += group.end() - 1
            return attrs, line[index + 1:].strip()
    return attributes(line), ""


def category_key(category):
    text = normalize("NFKD", category.casefold()).encode("ascii", "ignore").decode("ascii")
    return " ".join(re.findall(r"[a-z0-9]+", text))


def episode_info(title, attrs, group):
    match = EPISODE.search(title)
    allow_short = group not in MOVIE_GROUPS and not MOVIE_GROUP.search(group)
    if not match and allow_short:
        match = EPISODE_X.search(title)
        if match and not title[:match.start()].strip(" -–—.:_|[({") and not attrs.get("series-name"):
            match = None
    if match:
        season, number = map(int, match.groups())
    else:
        if allow_short:
            match = EPISODE_ONLY.search(title)
            if match and match[0].lower().startswith("cap") and not SERIES_GROUP.search(group):
                match = None
        season = int(numeric_id(attrs.get("season"))[:3] or 1)
        number = int(match[1] if match else numeric_id(attrs.get("episode"))[:4] or 0)
        if not match and not number:
            return None
    prefix = title[:match.start()].strip(" -–—.:_|[({") if match else ""
    return attrs.get("series-name", "").strip() or prefix or title, season, number


def media_section(path, group, attrs, episode, title):
    path = unquote(path).casefold()
    kind = category_key(attrs.get("tvg-type") or attrs.get("type") or attrs.get("media-type", ""))
    if "/live/" in path or kind in ("live", "channel", "tv", "radio"):
        return TV
    if episode or re.search(r"/(?:series?|tvshows?|episodes?)/", path) or kind in ("series", "episode", "show"):
        return SERIES
    if re.search(r"/(?:movies?|films?|filmes?|peliculas?)/", path) or kind in ("movie", "film", "filme"):
        return MOVIES
    if LIVE_GROUP.search(group):
        return TV
    if attrs.get("series-name") or (group not in MOVIE_GROUPS and SERIES_GROUP.search(group)):
        return SERIES
    if MOVIE_GROUP.search(group) or kind == "vod" or "/vod/" in path:
        return MOVIES
    if attrs.get("tvg-id", "").strip():
        return TV
    extension = Path(path).suffix
    if extension in VIDEO_EXTENSIONS:
        return MOVIES
    if not extension:
        if CHANNEL_NAME.search(title):
            return TV
        if group in MOVIE_GROUPS or group.startswith(("coletania", "coletanea")):
            return MOVIES
        if re.match(r"^https?://image\.tmdb\.org/", attrs.get("tvg-logo", ""), re.I):
            return MOVIES
    return TV


class M3U:
    def __init__(self, mode, location, guide_url=""):
        if mode not in ("url", "file") or not isinstance(location, str) or not location:
            raise ValueError("Informe uma lista M3U válida.")
        if mode == "url" and not http_url(location):
            raise ValueError("Informe uma URL HTTP ou HTTPS para a lista.")
        self.mode, self.location = mode, location
        self.server = "m3u:" + (location if mode == "url" else str(Path(location).resolve()))
        self.username = ""
        self.groups = {TV: [], MOVIES: [], SERIES: []}
        self.media = {}
        self.episodes = {}
        self.synopses = {}
        self.explicit_guide = guide_url.strip()
        if self.explicit_guide and not http_url(self.explicit_guide):
            raise ValueError("Informe uma URL HTTP ou HTTPS para o guia XMLTV.")
        self.guide_location = self.explicit_guide
        self.guide_ids = {}
        self.schedule = {}
        self.guide_until = 0
        self.guide_lock = Lock()

    def load(self, snapshot=None):
        if snapshot:
            data, base = snapshot
            if self.mode == "file":
                base = Path(base)
        elif self.mode == "file":
            with Path(self.location).open("rb") as file:
                data = file.read(MAX_PLAYLIST_BYTES + 1)
            base = Path(self.location).resolve()
        else:
            request = Request(self.location, headers={"User-Agent": "Cinenauta"})
            with urlopen(request, timeout=12) as response:
                data, base = response.read(MAX_PLAYLIST_BYTES + 1), response.url
        if len(data) > MAX_PLAYLIST_BYTES:
            raise ValueError("A lista excede o tamanho aceito.")
        encoding = "utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
        with TextIOWrapper(BytesIO(data), encoding=encoding) as lines:
            # Detect HLS and validate the encoding before adding any catalog entries.
            try:
                hls = any(line.lstrip().upper().startswith("#EXT-X-") for line in lines)
            except UnicodeError:
                lines.seek(0)
                lines.reconfigure(encoding="cp1252", errors="replace")
                hls = any(line.lstrip().upper().startswith("#EXT-X-") for line in lines)
            if hls:
                name = Path(base if isinstance(base, Path) else urlsplit(base).path).stem or "Transmissão HLS"
                self._add(TV, name, "HLS", str(base), self.mode == "file", {}, None)
                return
            lines.seek(0)
            self._read_catalog(lines, base)
        if self.mode == "url" and not snapshot:
            self.snapshot = (data, str(base))

    def _read_catalog(self, lines, base):
        first = next((line.lstrip() for line in lines if line.strip()), "")
        if first.startswith("<"):
            raise ValueError("O endereço retornou uma página, em vez de uma lista M3U.")
        has_header = first.upper().startswith("#EXTM3U")
        if has_header and not self.guide_location:
            header = attributes(first)
            for part in (header.get("x-tvg-url") or header.get("url-tvg") or "").split(","):
                candidate = part.strip()
                if not candidate:
                    continue
                if isinstance(base, str):
                    candidate = urljoin(base, candidate)
                if http_url(candidate):
                    self.guide_location = candidate
                    break
        lines.seek(0)
        attrs, name = {}, ""
        for raw in lines:
            line = raw.strip()
            if not line:
                continue
            if line.upper().startswith("#EXTINF:"):
                previous_group = attrs.get("group-title") if not name else None
                attrs, name = split_info(line)
                if previous_group and not attrs.get("group-title"):
                    attrs["group-title"] = previous_group
                continue
            if line.upper().startswith("#EXTGRP:"):
                if not attrs.get("group-title"):
                    attrs["group-title"] = line.partition(":")[2].strip()
                continue
            if line.startswith("#"):
                continue
            try:
                if http_url(line):
                    source, local = line, False
                elif isinstance(base, Path) and not re.match(r"^[a-zA-Z][\w+.-]*://", line):
                    file = base.parent / Path(line)
                    if not file.is_file():
                        attrs, name = {}, ""
                        continue
                    source, local = str(file.resolve()), True
                else:
                    source = urljoin(base, line) if isinstance(base, str) and (has_header or attrs or name) else ""
                    local = False
                    if not http_url(source):
                        attrs, name = {}, ""
                        continue
                path = source if local else urlsplit(source).path
                title = name or attrs.get("tvg-name") or Path(path).stem or "Sem título"
                category = attrs.get("group-title", "").strip() or "Outros"
                group = category_key(category)
                episode = episode_info(title, attrs, group)
                if not episode and name and attrs.get("tvg-name") and attrs["tvg-name"] != name:
                    episode = episode_info(attrs["tvg-name"], attrs, group)
                section = media_section(path, group, attrs, episode, title)
                self._add(section, title, category, source, local, attrs, episode)
            except (ValueError, OSError):
                pass
            attrs, name = {}, ""
        if not self.media:
            raise ValueError("A lista não contém endereços de mídia compatíveis.")

    def _add(self, section, name, category, source, local, attrs, episode):
        identifier = sha256(f"{section}\0{name}\0{source}".encode()).hexdigest()[:24]
        if identifier in self.media:
            return
        self.media[identifier] = source, local
        if section == TV:
            self.groups[TV].append(Channel(name, category, identifier, attrs.get("tvg-logo", "")))
            self.guide_ids[identifier] = (attrs.get("tvg-id", "").strip(), attrs.get("tvg-name") or name)
            return
        cover = attrs.get("tvg-logo", "")
        self.synopses[identifier] = attrs.get("tvg-description") or attrs.get("description") or ""
        released = attrs.get("tvg-release-date", "")[:10]
        year = numeric_id((attrs.get("tvg-year") or released)[:4])
        properties = {"released": released, "year": int(year or 0),
                      "added": int(numeric_id(attrs.get("tvg-added")) or 0),
                      "rating": min(10, positive_number(attrs.get("tvg-rating"))),
                      "tmdb_id": numeric_id(attrs.get("tvg-tmdb-id")), "cast": attrs.get("tvg-cast", "")}
        if section == MOVIES:
            self.groups[MOVIES].append(Title(name, category, identifier, "", cover, **properties))
            return
        base_name, season, number = episode or (attrs.get("series-name") or name, 1, 1)
        series_id = sha256(f"{category}\0{base_name}".encode()).hexdigest()[:24]
        if series_id not in self.episodes:
            self.groups[SERIES].append(Title(base_name, category, series_id, "", cover, **properties))
            self.episodes[series_id] = []
            self.synopses[series_id] = self.synopses[identifier]
        still = attrs.get("tvg-episode-image") or attrs.get("tvg-still") or ""
        item = Title(name, f"Temporada {season}", identifier, "", cover=still,
                     season_number=season, episode_number=number)
        self.episodes[series_id].append((season, number, item))

    def live_catalog(self):
        return self.groups[TV], None

    def on_demand_catalog(self, section):
        return self.groups[section]

    def title_details(self, section, title):
        episodes = self.episodes.get(title.stream_id, [])
        return {"plot": self.synopses.get(title.stream_id)}, [entry[2] for entry in sorted(episodes, key=lambda item: item[:2])]

    def guide_programs(self, identifier, limit):
        keys = self.guide_ids.get(identifier)
        if not self.guide_location or not keys:
            return []
        with self.guide_lock:
            now = time()
            if self.guide_until < now:
                self.guide_until = now + 60
                try:
                    self.schedule = self._load_guide(now)
                    self.guide_until = now + 900
                except (OSError, EOFError, ValueError, ParseError):
                    pass
            return [item for item in self.schedule.get(identifier, []) if item["end"] > now][:limit]

    def _load_guide(self, now):
        with urlopen(Request(self.guide_location, headers={"User-Agent": "Cinenauta"}), timeout=8) as response:
            data = response.read(MAX_GUIDE_BYTES + 1)
        if data.startswith(b"\x1f\x8b"):
            with GzipFile(fileobj=BytesIO(data)) as archive:
                data = archive.read(MAX_GUIDE_BYTES + 1)
        if len(data) > MAX_GUIDE_BYTES:
            return {}
        by_id, by_name, programs = {}, {}, {}
        ids = {identifier for identifier, _ in self.guide_ids.values() if identifier}
        names = {name.casefold() for _, name in self.guide_ids.values()}
        names_by_channel = {}
        stream = iterparse(BytesIO(data), ("start", "end"))
        _, root = next(stream)
        for event, node in stream:
            if event != "end":
                continue
            if node.tag == "channel":
                channel = node.get("id")
                for alias in node.findall("display-name"):
                    name = (alias.text or "").strip().casefold()
                    if name in names:
                        names_by_channel.setdefault(channel, set()).add(name)
                root.remove(node)
            elif node.tag == "programme":
                channel = node.get("channel")
                if channel in ids or channel in names_by_channel:
                    start = self._xmltv_time(node.get("start", ""))
                    end = self._xmltv_time(node.get("stop", ""))
                    title = (node.findtext("title") or "").strip()
                    if title and start is not None and end is not None and end > max(now, start) and start < now+86400:
                        programs.setdefault(channel, []).append({"title": title, "start": start, "end": end})
                root.remove(node)
        for channel, items in programs.items():
            items.sort(key=lambda item: item["start"])
            by_id[channel] = items
            for name in names_by_channel.get(channel, ()):
                by_name.setdefault(name, items)
        return {key: by_id.get(channel) or by_name.get(name.casefold(), [])
                for key, (channel, name) in self.guide_ids.items()}

    @staticmethod
    def _xmltv_time(value):
        parts = value.split()
        if not parts:
            return None
        try:
            if len(parts) > 1:
                return datetime.strptime(" ".join(parts[:2]), "%Y%m%d%H%M%S %z").timestamp()
            return datetime.strptime(parts[0], "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc).timestamp()
        except ValueError:
            return None

    def request(self, action, **params):
        return {}
