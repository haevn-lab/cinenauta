"""Read user-supplied M3U catalogs and direct HLS playlists."""
from hashlib import sha256
from datetime import datetime, timezone
from gzip import GzipFile
from io import BytesIO
from pathlib import Path
import re
from threading import Lock
from time import time
from urllib.parse import urljoin, urlsplit
from urllib.request import Request, urlopen
from xml.etree.ElementTree import ParseError, iterparse

from xtream import Channel, Title, numeric_id, positive_number

MAX_BYTES = 32 * 1024 * 1024
TV, MOVIES, SERIES = "TV ao vivo", "Filmes", "Séries"
ATTRIBUTE = re.compile(r'([\w-]+)\s*=\s*"([^"]*)"')
EPISODE = re.compile(r"\bS(\d{1,3})E(\d{1,4})\b", re.I)


def http_url(value):
    parts = urlsplit(value)
    return parts.scheme in ("http", "https") and bool(parts.hostname) and parts.username is None


def split_info(line):
    quoted = False
    for index, character in enumerate(line):
        if character == '"':
            quoted = not quoted
        elif character == "," and not quoted:
            return dict(ATTRIBUTE.findall(line[:index])), line[index + 1:].strip()
    return dict(ATTRIBUTE.findall(line)), ""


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
                data = file.read(MAX_BYTES + 1)
            base = Path(self.location).resolve()
        else:
            request = Request(self.location, headers={"User-Agent": "Cinenauta"})
            with urlopen(request, timeout=12) as response:
                data, base = response.read(MAX_BYTES + 1), response.url
        if len(data) > MAX_BYTES:
            raise ValueError("A lista excede o tamanho aceito.")
        try:
            text = data.decode("utf-16" if data.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
        except UnicodeError:
            text = data.decode("cp1252", errors="replace")
        lines = text.splitlines()
        if any(line.lstrip().upper().startswith("#EXT-X-") for line in lines):
            name = Path(base if isinstance(base, Path) else urlsplit(base).path).stem or "Transmissão HLS"
            self._add(TV, name, "HLS", str(base), self.mode == "file", {}, None)
            return
        if text.lstrip().startswith("<"):
            raise ValueError("O endereço retornou uma página, em vez de uma lista M3U.")
        has_header = text.lstrip().upper().startswith("#EXTM3U")
        if has_header and not self.guide_location:
            header = dict(ATTRIBUTE.findall(text.lstrip().splitlines()[0]))
            for part in (header.get("x-tvg-url") or header.get("url-tvg") or "").split(","):
                candidate = part.strip()
                if not candidate:
                    continue
                if isinstance(base, str):
                    candidate = urljoin(base, candidate)
                if http_url(candidate):
                    self.guide_location = candidate
                    break
        attrs, name = {}, ""
        for raw in lines:
            line = raw.strip()
            if not line:
                continue
            if line.upper().startswith("#EXTINF:"):
                attrs, name = split_info(line)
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
                category = attrs.get("group-title") or "Outros"
                group = category.casefold()
                episode = EPISODE.search(title)
                section = SERIES if episode or "/series/" in path.casefold() or re.search(r"\b(séries?|series?|seriados?)\b", group) else (
                    MOVIES if "/movie/" in path.casefold() or re.search(r"\b(filmes?|movies?|vod)\b", group) else TV)
                self._add(section, title, category, source, local, attrs, episode)
            except (ValueError, OSError):
                pass
            attrs, name = {}, ""
        if not self.media:
            raise ValueError("A lista não contém endereços de mídia compatíveis.")
        if self.mode == "url":
            self.snapshot = (data, str(base))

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
        base_name = (name[:episode.start()].strip(" -–.:") or name) if episode else name
        series_id = sha256(f"{category}\0{base_name}".encode()).hexdigest()[:24]
        if series_id not in self.episodes:
            self.groups[SERIES].append(Title(base_name, category, series_id, "", cover, **properties))
            self.episodes[series_id] = []
            self.synopses[series_id] = self.synopses[identifier]
        season, number = map(int, episode.groups()) if episode else (1, 1)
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
            data = response.read(MAX_BYTES + 1)
        if data.startswith(b"\x1f\x8b"):
            with GzipFile(fileobj=BytesIO(data)) as archive:
                data = archive.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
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
