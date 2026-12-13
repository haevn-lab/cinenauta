"""Windows host for the approved Cinenauta interface."""
from base64 import b64decode
from concurrent.futures import ThreadPoolExecutor
import ctypes
from datetime import datetime
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
from threading import Lock, Thread
from time import monotonic
from unicodedata import normalize
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).parent
if (ROOT / "runtime" / "python").is_dir():
    sys.path.append(str(ROOT / "runtime" / "python"))

import webview

from catalog_metadata import actor_credits, cast_portraits, metadata, poster_accent, search_key, season_stills, tmdb_available, trending_titles
from m3u import M3U
from player import MediaOpenError, Player, State
from testar_xtream import probe_channel
from video_overlay import VideoOverlay, win_function
from watch_history import WatchHistory, WatchSession, account_key
from xtream import Xtream
from xtream_profile import SOURCE_LABELS, SourceProfiles, XtreamProfile, source_client, source_record

NETWORK_ERRORS = (OSError, ValueError, HTTPException)
VERSION = "0.2.1"
RELEASES = "https://github.com/haevn-lab/cinenauta/releases"
LATEST_RELEASE = "https://api.github.com/repos/haevn-lab/cinenauta/releases/latest"
HOME_NETWORKS = ("globo", "sbt", "record", "band", "sportv", "cnn brasil", "hbo",
                 "cartoon network", "espn", "discovery channel", "telecine premium", "gnt",
                 "multishow", "globonews", "warner channel", "megapix")
HOME_CATALOGS = ("Filmes", "Séries")


def error_message(error):
    if isinstance(error, HTTPError):
        return f"O servidor respondeu com HTTP {error.code}."
    return "Não foi possível concluir a solicitação ao provedor."


def letterboxd_url(title, info=None, matched_tmdb=""):
    info = info if isinstance(info, dict) else {}
    for candidate in (matched_tmdb, info.get("tmdb_id"), info.get("tmdb"), title.tmdb_id):
        value = str(candidate).strip()
        if re.fullmatch(r"[1-9][0-9]{0,11}", value):
            return f"https://letterboxd.com/tmdb/{value}/"
    imdb = str(info.get("imdb_id") or info.get("imdb") or "").strip()
    if re.fullmatch(r"tt[0-9]{7,12}", imdb):
        return f"https://letterboxd.com/imdb/{imdb}/"
    name = re.sub(r"\s*\[[^\]]+\]", "", title.name).strip()
    suffix = re.search(r"\s*\(((?:19|20)\d{2})\)$", name)
    year = suffix[1] if suffix else str(title.year or "")
    if suffix:
        name = name[:suffix.start()].strip()
    query = f"{name} year:{year}" if re.fullmatch(r"\d{4}", year) else name
    return "https://letterboxd.com/search/films/" + quote(query, safe="") + "/"


def image_url(value):
    try:
        parts = urlsplit(value)
        return value if parts.scheme in ("http", "https") and parts.hostname and parts.username is None else ""
    except ValueError:
        return ""


def channel_words(value):
    plain = normalize("NFKD", value.casefold()).encode("ascii", "ignore").decode()
    return " " + " ".join(re.findall(r"[a-z0-9]+", plain)) + " "


def shortlist_home_channels(channels, favorites):
    ranked = []
    for item in channels:
        name = channel_words(item.name)
        pinned = item.stream_id in favorites
        if not pinned and any(word in name + channel_words(item.category)
                              for word in (" adulto ", " adult ", " 18 ", " 24h ", " evento ")):
            continue
        clean = re.sub(r"\b(?:sd|hd|fhd|uhd|4k|hevc|h265|leg|backup)\d*\b", "", name).strip()
        network = next((brand for brand in HOME_NETWORKS if f" {brand} " in name), "")
        if " intertv " in name or " inter tv " in name:
            network = "globo"
        key = network or " ".join(clean.split())
        rank = HOME_NETWORKS.index(network) if network else len(HOME_NETWORKS)
        ranked.append(((not pinned, rank, clean != network, len(clean), " hd " not in name, name), key, item))
    selected = {}
    for _, key, item in sorted(ranked, key=lambda entry: entry[0]):
        selected.setdefault(key, item)
        if len(selected) == 8:
            break
    return list(selected.values())


def epg_time(entry, field, fallback):
    stamp = entry.get(field + "_timestamp")
    if stamp not in (None, ""):
        try:
            return float(stamp)
        except (ValueError, TypeError):
            pass
    value = entry.get(fallback)
    if isinstance(value, str):
        try:
            return datetime.fromisoformat(value).timestamp()
        except (ValueError, OverflowError):
            pass
    return None


class Desktop:
    def __init__(self, profile=None, history=None):
        self.source_profiles = SourceProfiles(profile if profile is not None else XtreamProfile())
        self.source_lock = Lock()
        self.source_name = ""
        self.metadata_revision = 0
        try:
            self.history = history if history is not None else WatchHistory()
        except (OSError, sqlite3.Error):
            self.history = None
        self.client = None
        self.account = ""
        self.catalogs = {}
        self.episodes = {}
        self.details_cache = {}
        self.preferred = "m3u8"
        self.live_format_preference = "auto"
        self.language = os.environ.get("CINENAUTA_LANGUAGE", "pt-BR")
        self.live_formats = {}
        self.worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="vlc")
        self.lock = Lock()
        self.revision = 0
        self.closing = False
        self.finalized = False
        self.player = None
        self.watch = None
        self.playback = {"state": "idle"}
        self.playback_request = None
        self.volume = 75
        self.volume_pending = False
        self.auto_watched = True
        self.vod_fullscreen_restore = None
        self.live = None
        self.attempts = []
        self.recovery = []
        self.deadline = 0
        self.playing_since = 0
        self.hwnd = 0
        self.bounds = None
        self.panel = None
        self.pip = None
        self.video_overlay = None

    def restore(self):
        try:
            stored = self.source_profiles.load()
            record = next((entry for entry in stored["entries"] if entry["id"] == stored["active"]), None)
            return self._open_saved_source(record, restore=True) if record else {"connected": False}
        except NETWORK_ERRORS as error:
            return {"connected": False, "error": error_message(error)}

    def installed_version(self):
        return VERSION

    def check_update(self):
        request = Request(LATEST_RELEASE, headers={"Accept": "application/vnd.github+json",
                                                   "User-Agent": f"Cinenauta/{VERSION}"})
        try:
            with urlopen(request, timeout=5) as response:
                release = json.loads(response.read(1024 * 1024))
        except HTTPError as error:
            return {"state": "unpublished" if error.code == 404 else "unavailable"}
        except NETWORK_ERRORS:
            return {"state": "unavailable"}
        tag = release.get("tag_name", "") if isinstance(release, dict) else ""
        match = re.fullmatch(r"v?(\d{1,5}\.\d{1,5}\.\d{1,5})", tag)
        if not match or release.get("draft") or release.get("prerelease"):
            return {"state": "unavailable"}
        version = match[1]
        if tuple(map(int, version.split("."))) <= tuple(map(int, VERSION.split("."))):
            return {"state": "current"}
        return {"state": "available", "version": version}

    def open_update(self, version):
        if isinstance(version, str) and re.fullmatch(r"\d{1,5}\.\d{1,5}\.\d{1,5}", version):
            try:
                os.startfile(f"{RELEASES}/latest")
                return {}
            except OSError:
                pass
        return {"error": "Não foi possível abrir a versão no navegador."}

    def connect(self, server, user, password, remember, name=""):
        try:
            client = Xtream(server, user.strip(), password)
            return self._add_source(client, remember, name)
        except NETWORK_ERRORS as error:
            return {"error": error_message(error)}

    def _connect(self, client, defer_channels=False):
        if defer_channels:
            preferred = client.preferred_output()
            catalogs = {}
        else:
            channels, preferred = client.live_catalog()
            catalogs = {"TV ao vivo": {item.stream_id: item for item in channels}}
        self.stop()
        with self.lock:
            self.client = client
            self.account = account_key(client)
            self.catalogs = catalogs
            self.details_cache.clear()
            self.episodes.clear()
            self.live_formats.clear()
            self.preferred = preferred
        return {"connected": True, "channels": len(catalogs.get("TV ao vivo", {})), "profile": self.account,
                "source": "m3u" if isinstance(client, M3U) else "xtream"}

    def sources(self):
        try:
            stored = self.source_profiles.load()
        except NETWORK_ERRORS as error:
            return {"error": error_message(error)}
        rows = [{field: record[field] for field in ("id", "kind", "name")}
                for record in stored["entries"]]
        with self.lock:
            active = self.account if self.client is not None else None
            if active and all(record["id"] != active for record in rows):
                kind = "m3u" if isinstance(self.client, M3U) else "xtream"
                rows.insert(0, {"id": active, "kind": kind, "name": self.source_name or SOURCE_LABELS[kind],
                                "temporary": True})
        return {"entries": rows, "active": active}

    def _write_source(self, record):
        with self.source_lock:
            stored = self.source_profiles.load()
            for index, saved in enumerate(stored["entries"]):
                if saved["id"] == record["id"]:
                    stored["entries"][index] = record
                    break
            else:
                stored["entries"].append(record)
            stored["active"] = record["id"]
            self.source_profiles.write(stored)

    def _add_source(self, client, remember, name):
        record = source_record(client, name)
        result = self._launch_source(client, record["name"])
        if remember:
            try:
                self._write_source(record)
            except NETWORK_ERRORS:
                result["notice"] = "Fonte aberta. Não foi possível salvá-la."
        return result

    def _launch_source(self, client, name, restore=False):
        if isinstance(client, M3U):
            client.load()
        result = self._connect(client, defer_channels=restore and isinstance(client, Xtream))
        with self.lock:
            self.source_name = name
        return result

    def _open_saved_source(self, record, restore=False):
        return self._launch_source(source_client(record), record["name"], restore=restore)

    def use_saved_source(self, identifier):
        try:
            stored = self.source_profiles.load()
            record = next((entry for entry in stored["entries"] if entry["id"] == identifier), None)
            if record is None:
                return {"error": "Essa fonte não está salva."}
            result = self._open_saved_source(record)
            try:
                self._write_source(record)
            except NETWORK_ERRORS:
                result["notice"] = "Fonte aberta. Não foi possível guardar a seleção."
            return result
        except NETWORK_ERRORS as error:
            return {"error": error_message(error)}

    def _add_playlist(self, mode, location, remember, name):
        try:
            return self._add_source(M3U(mode, location), remember, name)
        except ValueError as error:
            return {"error": str(error)}
        except NETWORK_ERRORS as error:
            return {"error": error_message(error)}

    def add_playlist_url(self, location, remember, name=""):
        return self._add_playlist("url", location.strip(), remember, name)

    def add_playlist_file(self, remember, name=""):
        selected = self.window.create_file_dialog(webview.FileDialog.OPEN,
                                                  file_types=("Listas M3U (*.m3u;*.m3u8)", "Todos (*.*)"))
        return self._add_playlist("file", selected[0], remember, name) if selected else {}

    def reload_source(self):
        with self.lock:
            client, name = self.client, self.source_name
        if client is None:
            return {"error": "Adicione uma fonte primeiro."}
        try:
            return self._launch_source(client, name)
        except NETWORK_ERRORS as error:
            return {"error": error_message(error)}

    def rename_source(self, identifier, name):
        name = name.strip()[:60]
        if not name:
            return {"error": "Informe um nome para a fonte."}
        try:
            with self.source_lock:
                stored = self.source_profiles.load()
                record = next((entry for entry in stored["entries"] if entry["id"] == identifier), None)
                if record is None:
                    return {"error": "Essa fonte não está salva."}
                record["name"] = name
                self.source_profiles.write(stored)
            with self.lock:
                if self.account == identifier:
                    self.source_name = name
        except NETWORK_ERRORS:
            return {"error": "Não foi possível renomear a fonte."}
        return {"updated": True}

    def forget_source(self, identifier):
        try:
            with self.source_lock:
                stored = self.source_profiles.load()
                entries = [record for record in stored["entries"] if record["id"] != identifier]
                if len(entries) == len(stored["entries"]):
                    return {"error": "Essa fonte não está salva."}
                stored["entries"] = entries
                if stored["active"] == identifier:
                    stored["active"] = None
                self.source_profiles.write(stored)
        except NETWORK_ERRORS:
            return {"error": "Não foi possível remover a fonte salva."}
        return {"notice": "Fonte removida das fontes salvas."}

    def _catalog(self, section):
        with self.lock:
            client = self.client
            account = self.account
            existing = self.catalogs.get(section)
        if client is None:
            return client, account, {}
        if existing is None:
            loaded = client.live_channels() if section == "TV ao vivo" else client.on_demand_catalog(section)
            with self.lock:
                if client is not self.client:
                    raise ValueError("A fonte mudou.")
                existing = self.catalogs.setdefault(section, {item.stream_id: item for item in loaded})
        return client, account, existing

    def _history(self, account, section):
        if self.history is not None and account:
            try:
                return self.history.snapshot(account, section)
            except (OSError, sqlite3.Error):
                pass
        return set(), {}

    def catalog(self, section):
        if section not in ("TV ao vivo", "Filmes", "Séries"):
            return {"items": []}
        try:
            _, account, catalog = self._catalog(section)
            favorites, progress = self._history(account, section)
        except NETWORK_ERRORS as error:
            return {"items": [], "error": error_message(error)}
        return {"items": self._catalog_rows(catalog, favorites, progress, account, section)}

    def _catalog_rows(self, catalog, favorites, progress, account, section):
        try:
            watched = self.history.watched_titles(account, section) if self.history and account else {}
            series = self.history.series_baselines(account) if self.history and account and section == "Séries" else {}
        except (OSError, sqlite3.Error):
            watched, series = {}, {}
        items = []
        for item in catalog.values():
            latest = next(iter(progress.get(item.stream_id, {}).values()), None)
            items.append({"id": item.stream_id, "name": item.name, "category": item.category,
                          "cover": image_url(item.cover), "backdrop": image_url(getattr(item, "backdrop", "")),
                          "year": getattr(item, "year", 0),
                          "released": getattr(item, "released", ""), "rating": getattr(item, "rating", 0),
                          "popularity": getattr(item, "popularity", 0), "tmdbId": getattr(item, "tmdb_id", ""),
                          "cast": getattr(item, "cast", ""),
                          "added": getattr(item, "added", 0), "favorite": item.stream_id in favorites,
                          "watched": item.stream_id in watched,
                          "newEpisodes": series.get(item.stream_id, ("", 0, False))[2],
                          "last": latest.watched_at // 1_000_000 if latest else 0,
                          "progress": latest.fraction if latest else 0,
                          "remaining": max(0, latest.length - latest.time) if latest else 0})
        return items

    def refresh_home_catalogs(self):
        with self.lock:
            client, account = self.client, self.account
        if client is None:
            return {}
        refreshed_client = client
        sections = HOME_CATALOGS
        try:
            if isinstance(client, M3U):
                refreshed_client = M3U(client.mode, client.location)
                refreshed_client.load()
                loaded = [refreshed_client.on_demand_catalog(section) for section in sections]
                sections = (*sections, "TV ao vivo")
                loaded.append(refreshed_client.live_catalog()[0])
            else:
                with ThreadPoolExecutor(max_workers=2, thread_name_prefix="home-catalog") as pool:
                    loaded = list(pool.map(client.on_demand_catalog, sections))
        except NETWORK_ERRORS as error:
            return {"error": error_message(error)}

        refreshed = {section: {item.stream_id: item for item in items} for section, items in zip(sections, loaded)}
        with self.lock:
            if self.client is not client:
                return {}
            for section, items in refreshed.items():
                previous = self.catalogs.get(section, {})
                for key in tuple(self.details_cache):
                    if key[0] == section and previous.get(key[1]) != items.get(key[1]):
                        self.details_cache.pop(key, None)
            self.catalogs.update(refreshed)
            self.client = refreshed_client
        return {section: self._catalog_rows(items, *self._history(account, section), account, section)
                for section, items in refreshed.items()}

    def mark_watched(self, section, identifier, enabled):
        if section not in HOME_CATALOGS or self.history is None:
            return {"error": "Histórico indisponível."}
        try:
            client, account, items = self._catalog(section)
            title = items[identifier]
            episodes = client.title_details(section, title)[1] if section == "Séries" and enabled else ()
            self.history.mark_watched(account, section, identifier, bool(enabled), title.added,
                                      (episode.stream_id for episode in episodes))
            return {"watched": bool(enabled)}
        except (KeyError, sqlite3.Error, *NETWORK_ERRORS):
            return {"error": "Não foi possível atualizar o histórico."}

    def mark_episode_watched(self, identifier, episode_id, enabled):
        with self.lock:
            account = self.account
            episode = self.episodes.get(identifier, {}).get(episode_id)
        if not self.history or not account or episode is None:
            return {"error": "Episódio ou histórico indisponível."}
        try:
            self.history.mark_episode_watched(account, identifier, episode_id, episode.duration, bool(enabled))
            return self.details("Séries", identifier)
        except (OSError, sqlite3.Error):
            return {"error": "Não foi possível atualizar o histórico."}

    def refresh_series_updates(self):
        if self.history is None or self.client is None:
            return []
        try:
            client, account, series = self._catalog("Séries")
            baselines = self.history.series_baselines(account)
            candidates = [item for item in series.values() if item.stream_id in baselines and
                          (not item.added or baselines[item.stream_id][1] != item.added)]

            def check(title):
                try:
                    episodes = client.title_details("Séries", title)[1]
                    old = baselines[title.stream_id][0]
                    episode_ids = {episode.stream_id for episode in episodes}
                    self.history.record_series_updates(account, title.stream_id, old, title.added,
                                                       episode_ids)
                    key = ("Séries", title.stream_id)
                    with self.lock:
                        cached = self.details_cache.get(key) if self.client is client else None
                        if cached and {episode.stream_id for episode in cached[1]} != episode_ids:
                            self.details_cache.pop(key)
                except (sqlite3.Error, *NETWORK_ERRORS):
                    pass

            with ThreadPoolExecutor(max_workers=3, thread_name_prefix="series-updates") as pool:
                list(pool.map(check, candidates))
            return [identifier for identifier, entry in self.history.series_baselines(account).items() if entry[2]]
        except (sqlite3.Error, *NETWORK_ERRORS):
            return []

    def set_auto_watched(self, enabled):
        self.auto_watched = bool(enabled)

    def home_trending(self):
        return {section: trending_titles(kind) for section, kind in zip(HOME_CATALOGS, ("movie", "tv"))}

    def search_cast(self, section, query):
        if section not in HOME_CATALOGS or not isinstance(query, str) or not 3 <= len(query.strip()) <= 100:
            return {"ids": [], "limited": False}
        try:
            _, _, catalog = self._catalog(section)
            with self.lock:
                known_cast = {key[1]: value[0][1] for key, value in self.details_cache.items() if key[0] == section}
            name = search_key(query)
            found = {item.stream_id for item in catalog.values() if name and (
                name in search_key(item.cast) or any(name in search_key(actor) for actor, _ in known_cast.get(item.stream_id, ())))}
            if not tmdb_available():
                return {"ids": list(found), "limited": True}
            kind = "movie" if section == "Filmes" else "tv"
            fields = ("title", "original_title", "release_date") if kind == "movie" else ("name", "original_name", "first_air_date")
            credits = [row for row in actor_credits(query.strip()) if row.get("media_type") == kind]
            ids = {str(row["id"]) for row in credits if row.get("id")}
            names = {(search_key(row.get(field)), str(row.get(fields[2], ""))[:4])
                     for row in credits for field in fields[:2] if row.get(field) and row.get(fields[2])}
            for item in catalog.values():
                plain = re.sub(r"\s*\[[^\]]+\]", "", item.name).strip()
                suffix = re.search(r"\s*\((\d{4})\)$", plain)
                year = str(item.year or (suffix[1] if suffix else ""))
                plain = plain[:suffix.start()] if suffix else plain
                if item.tmdb_id in ids or not item.tmdb_id and (search_key(plain), year) in names:
                    found.add(item.stream_id)
            return {"ids": list(found), "limited": True}
        except (ValueError, HTTPException, OSError):
            return {"ids": list(locals().get("found", ())), "limited": True}

    def details(self, section, identifier):
        if section not in ("Filmes", "Séries"):
            return {}
        try:
            client, account, catalog = self._catalog(section)
            title = catalog[identifier]
            key = (section, identifier)
            with self.lock:
                cached = self.details_cache.get(key)
                metadata_revision = self.metadata_revision
            if cached is None:
                try:
                    info, episodes = client.title_details(section, title)
                except NETWORK_ERRORS:
                    if section == "Séries":
                        raise
                    info, episodes = {}, []
                detail = metadata(title, section, info, self.language)
                genre = str(info.get("genre") or "").strip() if isinstance(info, dict) else ""
                film_link = letterboxd_url(title,info,detail[5]) if section == "Filmes" else ""
                with self.lock:
                    if self.client is not client:
                        return {}
                    self.episodes[identifier] = {episode.stream_id: episode for episode in episodes}
                    if self.metadata_revision == metadata_revision:
                        self.details_cache[key] = (detail, episodes, genre, film_link)
            else:
                detail, episodes, genre, film_link = cached
            favorites, progress = self._history(account, section)
        except (KeyError, *NETWORK_ERRORS) as error:
            return {"error": error_message(error)}
        summary, cast, cover, credits, backdrop, tmdb_id = detail
        watched = progress.get(identifier, {})
        movie = watched.get(identifier)
        baseline = self.history.series_baselines(account).get(identifier) if episodes and self.history and account else None
        known_episodes = set(json.loads(baseline[0])) if baseline and baseline[2] else None
        rows = []
        for episode in episodes:
            position = watched.get(episode.stream_id)
            rows.append({"id": episode.stream_id, "name": episode.name,
                         "seasonNumber": episode.season_number, "number": episode.episode_number,
                         "cover": image_url(episode.cover),
                         "new": known_episodes is not None and episode.stream_id not in known_episodes and not position,
                         "resume": position.resume if position else 0,
                         "duration": (position.length if position else 0) or episode.duration,
                         "watched": position.time if position else 0,
                         "last": position.watched_at // 1_000_000 if position else 0})
        return {"name": title.name, "category": title.category, "genre": genre, "year": title.year, "summary": summary,
                "cover": image_url(cover), "backdrop": image_url(backdrop),
                "cast": [[name, image_url(photo)] for name, photo in cast],
                "favorite": identifier in favorites, "resume": movie.resume if movie else 0,
                "duration": movie.length if movie else 0, "episodes": rows, "credits": credits,
                "episodeArtAvailable": bool(tmdb_id and episodes)}

    def open_letterboxd(self, identifier):
        with self.lock:
            title = self.catalogs.get("Filmes", {}).get(identifier)
            cached = self.details_cache.get(("Filmes", identifier))
        if title is None:
            return {"error": "Filme indisponível."}
        try:
            os.startfile(cached[3] if cached else letterboxd_url(title))
            return {}
        except OSError:
            return {"error": "Não foi possível abrir o Letterboxd no navegador."}

    def episode_artwork(self, identifier, season):
        if not isinstance(identifier, str) or type(season) is not int or not 0 <= season <= 9999:
            return {}
        with self.lock:
            cached = self.details_cache.get(("Séries", identifier))
        if not tmdb_available() or not cached or not cached[0][5]:
            return {}
        if not any(episode.season_number == season for episode in cached[1]):
            return {}
        try:
            return season_stills(cached[0][5], season)
        except NETWORK_ERRORS:
            return {}

    def portraits(self, section, identifier, requested):
        if not isinstance(requested, list):
            return {}
        names = {name for name in requested if isinstance(name, str)}
        with self.lock:
            cached = self.details_cache.get((section, identifier))
        return cast_portraits(name for name, _photo in cached[0][1] if name in names) if cached else {}

    def highlight_accent(self, section, identifier):
        with self.lock:
            title = self.catalogs.get(section, {}).get(identifier)
            cached = self.details_cache.get((section, identifier))
        cover = image_url(cached[0][2] if cached else title.cover if title else "")
        return poster_accent(cover) if cover else ""

    def set_language(self, language):
        if language in ("pt-BR", "pt-PT", "en-US", "es-ES", "fr-FR", "de-DE", "it-IT"):
            with self.lock:
                self.language = language
                self.metadata_revision += 1
                self.details_cache.clear()

    def metadata_settings(self):
        return {"configured": tmdb_available()}

    def set_live_format(self, value):
        if value in ("auto", "m3u8", "ts"):
            self.live_format_preference = value

    def favorite(self, section, identifier, enabled):
        if section not in ("TV ao vivo", "Filmes", "Séries") or identifier not in self.catalogs.get(section, {}):
            return {"error": "Título indisponível."}
        try:
            if self.history is None:
                return {"error": "Histórico local indisponível."}
            self.history.favorite(self.account, section, identifier, bool(enabled))
            return {"favorite": bool(enabled)}
        except (OSError, sqlite3.Error):
            return {"error": "Não foi possível salvar nos favoritos."}

    def watch_queue(self):
        with self.lock:
            account = self.account
        try:
            return self.history.queue_contents(account) if self.history and account else {"items": [], "folders": []}
        except (OSError, sqlite3.Error):
            return {"error": "Não foi possível carregar a fila."}

    def change_queue(self, section, identifier, action):
        if section not in (*HOME_CATALOGS, "Episódios") or action not in ("add", "remove", "up", "down"):
            return {"error": "Operação de fila inválida."}
        with self.lock:
            account = self.account
            title = self.catalogs.get(section, {}).get(identifier)
            if section == "Episódios":
                try:
                    series_id, episode_id = json.loads(identifier)
                    title = self.episodes.get(series_id, {}).get(episode_id)
                except (ValueError, TypeError):
                    return {"error": "Episódio inválido."}
        if not self.history or not account or (action == "add" and title is None):
            return {"error": "Título ou histórico local indisponível."}
        try:
            return {"items": self.history.change_queue(account, section, identifier, action, title.name if title else "")}
        except (OSError, sqlite3.Error):
            return {"error": "Não foi possível atualizar a fila."}

    def organize_queue(self, action, data):
        with self.lock:
            account = self.account
        if not self.history or not account or not isinstance(data, dict):
            return {"error": "Minha lista indisponível."}
        try:
            return self.history.organize_queue(account, action, data)
        except ValueError as error:
            return {"error": str(error)}
        except (OSError, sqlite3.Error):
            return {"error": "Não foi possível organizar a lista."}

    def guide(self, identifier):
        if identifier not in self.catalogs.get("TV ao vivo", {}):
            return []
        return self._read_guide(self.client, identifier)

    @staticmethod
    def _read_guide(client, identifier):
        try:
            response = client.request("get_short_epg", stream_id=identifier, limit=4)
            entries = response.get("epg_listings", [])
            current_time = datetime.now().timestamp()
            result = []
            for entry in entries:
                start = epg_time(entry, "start", "start")
                stop = epg_time(entry, "stop", "end")
                if stop is not None and stop <= current_time:
                    continue
                title = str(entry.get("title") or "")
                try:
                    title = b64decode(title, validate=True).decode("utf-8")
                except (ValueError, UnicodeError):
                    pass
                if title:
                    current = start is not None and stop is not None and start <= current_time < stop
                    if start is None or start > current_time or current:
                        result.append({"title": title, "current": current, "start": start, "end": stop})
            result.sort(key=lambda item: (not item["current"], item["start"] or float("inf")))
            return result[:2]
        except (*NETWORK_ERRORS, AttributeError, TypeError):
            return []

    def home_guide(self):
        client, account, catalog = self._catalog("TV ao vivo")
        if client is None or not catalog:
            return {"favorites": False, "channels": []}
        favorites, _ = self._history(account, "TV ao vivo")
        channels = shortlist_home_channels(catalog.values(), favorites)

        def load(item):
            entries = self._read_guide(client, item.stream_id)
            current = next((entry["title"] for entry in entries if entry["current"]), "")
            return {"id": item.stream_id, "name": item.name, "program": current, "pinned": item.stream_id in favorites, "cover": image_url(item.cover)}

        with ThreadPoolExecutor(max_workers=6, thread_name_prefix="home-guide") as pool:
            rows = list(pool.map(load, channels))
        return {"favorites": any(row["pinned"] for row in rows), "channels": rows}

    def _new_reproduction(self, *args):
        with self.lock:
            self.revision += 1
            revision = self.revision
            self.playback_request = args
        self.worker.submit(self._start, revision, *args)
        return {"revision": revision}

    def retry_playback(self, previous_revision, position=0):
        position = max(0, int(position))
        with self.lock:
            if self.closing or self.revision != previous_revision or self.playback_request is None:
                return {"error": "A reprodução não está mais disponível."}
            self.revision += 1
            revision = self.revision
            client, channel, location, watch, local = self.playback_request
        if watch is not None:
            watch = WatchSession(watch.account, watch.section, watch.title, watch.media, position or watch.resume)
        self.worker.submit(self._start, revision, client, channel, location, watch, local)
        return {"revision": revision, "seek_after_start": watch is None}

    def play(self, section, identifier, episode_id=None):
        client = self.client
        item = self.catalogs.get(section, {}).get(identifier)
        if not client or not item or section not in ("TV ao vivo", "Filmes", "Séries"):
            return {"error": "Selecione um título disponível."}
        if section == "TV ao vivo":
            if isinstance(client, M3U):
                source, local = client.media[identifier]
                return self._new_reproduction(None, None, source, None, local)
            return self._new_reproduction(client, item, None, None, False)
        media = self.episodes.get(identifier, {}).get(episode_id) if section == "Séries" else item
        if media is None:
            return {"error": "Selecione um episódio disponível."}
        _, progress = self._history(account_key(client), section)
        position = progress.get(identifier, {}).get(media.stream_id)
        session = WatchSession(account_key(client), section, identifier, media.stream_id,
                               position.resume if position else 0)
        if isinstance(client, M3U):
            source, local = client.media[media.stream_id]
            return self._new_reproduction(None, None, source, session, local)
        kind = "series" if section == "Séries" else "movie"
        return self._new_reproduction(client, None, client.media_url(kind, media.stream_id, media.extension),
                                      session, False)

    def open_file(self):
        selected = self.window.create_file_dialog(webview.FileDialog.OPEN,
                                                  file_types=("Vídeos (*.mp4;*.mkv;*.webm;*.avi;*.mov)",
                                                              "Todos (*.*)"))
        if not selected:
            return {}
        return {"name": Path(selected[0]).name,
                **self._new_reproduction(None, None, selected[0], None, True)}

    def open_link(self, source):
        if not image_url(source):
            return {"error": "Informe um endereço HTTP ou HTTPS válido."}
        return self._new_reproduction(None, None, source, None, False)

    def stop(self):
        with self.lock:
            if self.closing:
                return
            self.revision += 1
            self.playback_request = None
            revision = self.revision
        self.worker.submit(self._stop, revision).result()

    def _stop(self, revision):
        if self.player:
            self._save_watch()
            self.player.media_player_stop(self.player.handle)
        self.watch = None
        self.live = None
        self.attempts = []
        self.recovery = []
        self.playback = {"state": "idle", "revision": revision}

    def _start(self, revision, client, channel, location, watch, local):
        self._stop(revision)
        if revision != self.revision or self.closing:
            return
        self.playback = {"state": "loading", "revision": revision}
        try:
            if self.player is None:
                self.player = Player(self.hwnd)
        except (OSError, RuntimeError, AttributeError):
            self.playback = {"state": "error", "revision": revision, "message": "Não foi possível iniciar o VLC."}
            return
        self.watch = watch
        if channel is not None:
            preferred = self.live_format_preference
            if preferred == "auto":
                preferred = self.live_formats.get(channel.stream_id, self.preferred)
            alternate = "ts" if preferred == "m3u8" else "m3u8"
            self.live = (client, channel)
            self.attempts = [preferred, alternate]
            self.recovery = self.attempts.copy()
            self._next_live(revision)
        else:
            if watch is not None and client is not None:
                try:
                    location = client.resolve_on_demand_url(location)
                except NETWORK_ERRORS:
                    pass
            if revision == self.revision and not self._open(revision, location, local=local):
                self.playback = {"state": "error", "revision": revision,
                                 "message": "Não foi possível abrir este vídeo."}

    def _open(self, revision, location, local=False, output=None):
        try:
            self.player.open(location, local)
        except (MediaOpenError, OSError):
            return False
        self.player.audio_set_volume(self.player.handle, self.volume)
        self.volume_pending = True
        self.deadline = monotonic() + (14 if output else 25)
        self.playing_since = 0
        self.playback = {"state": "loading", "revision": revision, "format": output}
        return True

    def _next_live(self, revision):
        client, channel = self.live
        while revision == self.revision and (self.attempts or self.recovery):
            if self.attempts:
                output = self.attempts.pop(0)
            else:
                output = self.recovery.pop(0)
                self.player.media_player_stop(self.player.handle)
                valid, _ = probe_channel(client, channel, output)
                if not valid or revision != self.revision:
                    continue
            if self._open(revision, client.live_url(channel, output), output=output):
                return
        self.playback = {"state": "error", "revision": revision,
                         "message": "O canal não abriu em HLS nem TS."}

    def status(self):
        if self.closing:
            return {"state": "idle"}
        return self.worker.submit(self._sample).result()

    def _sample(self):
        playback = self.playback.copy()
        if playback["state"] in ("idle", "error", "ended") or not self.player:
            return playback
        if playback["revision"] != self.revision:
            return {"state": "loading", "revision": self.revision}
        handle = self.player.handle
        state = self.player.media_player_get_state(handle)
        if self.watch:
            self.watch.sample(self.player, state)
            if not self.watch.completed and (abs(self.watch.position - self.watch.saved_position) >= 5000
                                             or self.auto_watched and self.watch.at_credits()):
                self._save_watch(final=False)
            playback.update(position=self.watch.position, duration=self.watch.duration,
                            seekable=bool(self.player.media_player_is_seekable(handle)))
        elif not self.live:
            playback.update(position=max(0, self.player.media_player_get_time(handle)),
                            duration=max(0, self.player.media_player_get_length(handle)),
                            seekable=bool(self.player.media_player_is_seekable(handle)))
        if state == State.PLAYING:
            if self.volume_pending:
                self.volume_pending = self.player.audio_set_volume(handle, self.volume) != 0
            if not self.playing_since:
                self.playing_since = monotonic()
            elif self.live and monotonic() - self.playing_since >= 2:
                self.live_formats[self.live[1].stream_id] = playback["format"]
                self.attempts.clear()
                self.recovery.clear()
            playback["state"] = "playing"
        elif state == State.PAUSED:
            playback["state"] = "paused"
        elif state in (State.ERROR, State.ENDED) or not self.playing_since and monotonic() > self.deadline:
            if self.live and (self.attempts or self.recovery):
                self._next_live(playback["revision"])
                return self.playback.copy()
            completed = state == State.ENDED and self.playing_since
            if completed and self.watch and 0 < self.watch.duration - self.watch.position <= 3000:
                self.watch.position = self.watch.duration
            self._save_watch(final=False)
            if completed and self.auto_watched and self.watch and self.history:
                self._auto_mark_completed()
            playback.update(state="ended" if completed else "error", message="A transmissão encerrou." if completed
                            else "Não foi possível iniciar a reprodução.")
        elif state == State.BUFFERING:
            playback["state"] = "loading"
        self.playback = playback
        return playback

    def _auto_mark_completed(self):
        watch = self.watch
        try:
            if watch.section == "Filmes":
                self.history.mark_watched(watch.account, watch.section, watch.title, True)
            else:
                with self.lock:
                    cached = self.details_cache.get((watch.section, watch.title))
                    title = self.catalogs.get(watch.section, {}).get(watch.title)
                if not cached or not title:
                    return
                positions = self.history.snapshot(watch.account, watch.section)[1].get(watch.title, {})
                if all(episode.stream_id in positions and positions[episode.stream_id].fraction >= 0.95
                       for episode in cached[1]):
                    self.history.mark_watched(watch.account, watch.section, watch.title, True, title.added,
                                              (episode.stream_id for episode in cached[1]))
        except (OSError, sqlite3.Error):
            pass

    def _save_watch(self, final=True):
        if self.watch is None or self.history is None:
            return
        watch = self.watch
        if final:
            watch.sample(self.player, self.player.media_player_get_state(self.player.handle))
        if watch.completed or watch.resume or watch.position <= 0:
            return
        complete = self.auto_watched and watch.at_credits()
        if watch.position == watch.saved_position and not complete:
            return
        try:
            self.history.save(watch.account, watch.section, watch.title, watch.media,
                              watch.duration if complete else watch.position, watch.duration)
            watch.saved_position = watch.position
            if complete:
                watch.completed = True
                self._auto_mark_completed()
        except (OSError, sqlite3.Error):
            pass

    def pause(self):
        self.worker.submit(self._control, "media_player_pause")

    def seek(self, milliseconds):
        self.worker.submit(self._control, "media_player_set_time", max(0, int(milliseconds)))

    def set_volume(self, value):
        self.volume = max(0, min(100, int(value)))
        self.worker.submit(self._control, "audio_set_volume", self.volume)

    def tracks(self, subtitles=False):
        def read():
            if not self.player:
                return {"values": [], "selected": None}
            selected = self._control("video_get_spu" if subtitles else "audio_get_track")
            return {"values": self.player.tracks(bool(subtitles)), "selected": selected}

        return self.worker.submit(read).result()

    def set_track(self, identifier, subtitles=False):
        result = self.worker.submit(self._control, "video_set_spu" if subtitles else "audio_set_track",
                                    int(identifier)).result()
        return result == 0

    def _control(self, method, *args):
        if self.player:
            return getattr(self.player, method)(self.player.handle, *args)

    def fullscreen(self):
        self.window.toggle_fullscreen()

    def set_vod_fullscreen(self, enabled):
        from System import Action

        def update():
            native = self.window.native
            if enabled and self.vod_fullscreen_restore is None:
                self.vod_fullscreen_restore = bool(native.is_fullscreen)
                if not native.is_fullscreen:
                    native.toggle_fullscreen()
            elif not enabled and self.vod_fullscreen_restore is not None:
                restore = self.vod_fullscreen_restore
                self.vod_fullscreen_restore = None
                if bool(native.is_fullscreen) != restore:
                    native.toggle_fullscreen()

        self.window.native.BeginInvoke(Action(update))

    def place_video(self, bounds, overlays=None, fullscreen=False):
        if not self.panel or self.closing:
            return
        from System import Action
        coordinates = tuple(max(0, int(value)) for value in bounds) if bounds else None
        masks = tuple(tuple(max(0, int(value)) for value in rect) for rect in (overlays or ()))
        if (coordinates, masks, fullscreen) == self.bounds:
            return
        self.bounds = (coordinates, masks, fullscreen)

        def move():
            if self.bounds != (coordinates, masks, fullscreen) or self.pip and self.pip.Visible:
                return
            if coordinates is None:
                self.video_overlay.place_input(None)
                self.video_overlay.present([])
                self.panel.Hide()
            else:
                from System.Drawing import Rectangle, Region
                if fullscreen:
                    client = self.window.native.ClientSize
                    self.panel.SetBounds(0, 0, client.Width, client.Height)
                else:
                    self.panel.SetBounds(*coordinates)
                previous = self.panel.Region
                if masks:
                    clip = Region(Rectangle(0, 0, coordinates[2], coordinates[3]))
                    for rect in masks:
                        clip.Exclude(Rectangle(*rect))
                    self.panel.Region = clip
                else:
                    self.panel.Region = None
                if previous:
                    previous.Dispose()
                self.panel.Show()
                self.panel.BringToFront()
                self.video_overlay.place_input(
                    (self.panel.Left, self.panel.Top, self.panel.Width, self.panel.Height) if not masks else None)

        self.window.native.BeginInvoke(Action(move))

    def video_pointer(self):
        if self.video_overlay and self.bounds and self.bounds[0] and not self.closing:
            pointer = self.video_overlay.pointer()
            x, y, width, height = self.bounds[0]
            if pointer and x <= pointer[0] < x + width and y <= pointer[1] < y + height:
                return pointer
        return None

    def present_video_overlay(self, frames):
        if not self.video_overlay or self.closing:
            return
        from System import Action

        def present():
            if not self.bounds or not self.bounds[0] or self.pip and self.pip.Visible:
                self.video_overlay.present([])
            else:
                self.video_overlay.present(frames)

        self.window.native.Invoke(Action(present))

    def set_vod_pip(self, enabled, labels=None):
        from System import Action

        def update():
            native = self.window.native
            if enabled:
                self.video_overlay.place_input(None)
                self.video_overlay.present([])
                if self.pip is None:
                    self._create_pip()
                self._label_pip(labels)
                # WinForms reparents the existing video handle so VLC keeps playing.
                self.panel.Hide()
                previous = self.panel.Region
                self.panel.Region = None
                if previous:
                    previous.Dispose()
                self.panel.Parent = self.pip_surface
                from System.Windows.Forms import DockStyle
                self.panel.Dock = DockStyle.Fill
                self.pip.Show()
                self.panel.Show()
                self.pip_controls.Show(self.pip)
                self.position_pip_controls()
            elif self.pip and self.pip.Visible:
                self.pip_control_input.place_input(None)
                self.pip_controls.Hide()
                self.panel.Hide()
                from System.Windows.Forms import DockStyle
                self.panel.Dock = getattr(DockStyle, "None")
                self.panel.Parent = native
                self.pip.Hide()
            self.bounds = None

        self.window.native.Invoke(Action(update))

    def _label_pip(self, labels):
        controls = (*self.pip_buttons, self.pip_grip, self.pip_resize)
        for control, label in zip(controls, labels[:5], strict=True):
            control.AccessibleName = label
            self.pip_tooltips.SetToolTip(control, label)
        self.pip.Text = labels[5]

    def update_pip_playback(self, playing, label, labels=None):
        from System import Action

        def update():
            if self.pip and self.pip.Visible:
                if labels:
                    self._label_pip(labels)
                button = self.pip_buttons[0]
                button.Text = "Ⅱ" if playing else "▶"
                button.AccessibleName = label
                self.pip_tooltips.SetToolTip(button, label)

        self.window.native.Invoke(Action(update))

    def _create_pip(self):
        from ctypes import wintypes
        from System.Drawing import Brushes, Color, Font, Point, Size
        from System.Windows.Forms import (
            AccessibleRole, AnchorStyles, Button, Cursor, Cursors, DockStyle, FlatStyle,
            Form, FormBorderStyle, FormStartPosition, Keys, Label, MouseButtons, Panel, Screen, ToolTip,
        )

        user = ctypes.WinDLL("user32", use_last_error=True)
        release_capture = win_function(user, "ReleaseCapture", wintypes.BOOL)
        send_message = win_function(user, "SendMessageW", ctypes.c_ssize_t, wintypes.HWND,
                                    wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
        pip = Form()
        pip.Icon = self.window_icon
        pip.TopMost = True
        pip.ShowInTaskbar = False
        pip.FormBorderStyle = getattr(FormBorderStyle, "None")
        pip.StartPosition = FormStartPosition.Manual
        pip.ClientSize = Size(416, 280)
        pip.MinimumSize = Size(290, 190)
        pip.KeyPreview = True
        area = Screen.FromControl(self.window.native).WorkingArea
        pip.Location = Point(area.Right - pip.Width - 20, area.Bottom - pip.Height - 20)
        surface = Panel()
        surface.Dock = DockStyle.Fill
        surface.BackColor = Color.Black
        controls = Form()
        controls.FormBorderStyle = getattr(FormBorderStyle, "None")
        controls.ShowInTaskbar = False
        controls.StartPosition = FormStartPosition.Manual
        controls.ClientSize = Size(pip.ClientSize.Width, 40)
        controls.KeyPreview = True
        transparent = Color.FromArgb(1, 2, 3)
        ink = Color.FromArgb(248, 251, 255)
        controls.BackColor = transparent
        controls.TransparencyKey = transparent

        def notify(action):
            script = "window.dispatchEvent(new Event('cinenauta-pip-" + action + "'))"
            Thread(target=self.window.run_js, args=(script,), daemon=True).start()

        def closing(_sender, event):
            if not self.closing:
                event.Cancel = True
                notify("close")

        def move_window():
            cursor = Cursor.Position
            packed = (cursor.X & 0xffff) | ((cursor.Y & 0xffff) << 16)
            release_capture()
            send_message(pip.Handle.ToInt64(), 0x00A1, 2, ctypes.c_int32(packed).value)  # HTCAPTION

        def drag(_sender, event):
            if event.Button == MouseButtons.Left:
                move_window()

        def keyboard(_sender, event):
            if event.KeyCode == Keys.Escape:
                notify("return")
            elif event.KeyCode == Keys.K:
                notify("pause")
            elif event.Control and event.KeyCode in (Keys.Left, Keys.Right, Keys.Up, Keys.Down):
                dx = -16 if event.KeyCode == Keys.Left else 16 if event.KeyCode == Keys.Right else 0
                dy = -16 if event.KeyCode == Keys.Up else 16 if event.KeyCode == Keys.Down else 0
                work = Screen.FromControl(pip).WorkingArea
                if event.Shift:
                    pip.Size = Size(max(pip.MinimumSize.Width, min(pip.Width + dx, work.Right - pip.Left)),
                                    max(pip.MinimumSize.Height, min(pip.Height + dy, work.Bottom - pip.Top)))
                else:
                    pip.Location = Point(max(work.Left, min(pip.Left + dx, work.Right - pip.Width)),
                                         max(work.Top, min(pip.Top + dy, work.Bottom - pip.Height)))
            else:
                return
            event.SuppressKeyPress = True

        self.pip_tooltips = ToolTip()
        self.pip_buttons = []
        for index, (glyph, action) in enumerate((("▶", "pause"), ("↗", "return"), ("×", "close"))):
            button = Button()
            button.Text = glyph
            button.AccessibleRole = AccessibleRole.PushButton
            button.Font = Font("Segoe UI Symbol", 12)
            button.Size = Size(40, 36)
            button.Location = Point(4 if index == 0 else pip.ClientSize.Width - (105 if index == 1 else 65), 2)
            if index:
                button.Anchor = AnchorStyles.Top | AnchorStyles.Right
            button.TabIndex = index
            button.ForeColor = ink
            button.BackColor = transparent
            button.FlatStyle = FlatStyle.Flat
            button.FlatAppearance.BorderSize = 0
            button.FlatAppearance.MouseOverBackColor = transparent
            button.FlatAppearance.MouseDownBackColor = transparent
            def paint_focus(control, event):
                if control.Focused:
                    event.Graphics.FillRectangle(Brushes.LightSkyBlue, 14, 31, 12, 2)
            button.Paint += paint_focus
            def focus(control, _event):
                # Keep the focus cue inside the control as a line, without the system frame.
                send_message(control.Handle.ToInt64(), 0x0128, 0x00010001, 0)
                control.Invalidate()
            button.GotFocus += focus
            button.LostFocus += lambda control, _event: control.Invalidate()
            button.Click += lambda _sender, _event, value=action: notify(value)
            controls.Controls.Add(button)
            self.pip_buttons.append(button)

        grip = Label()
        grip.Text = "⠿"
        grip.Font = Font("Segoe UI Symbol", 11)
        grip.ForeColor = ink
        grip.Location = Point(pip.ClientSize.Width - 134, 10)
        grip.Size = Size(24, 26)
        grip.Anchor = AnchorStyles.Right | AnchorStyles.Top
        grip.Cursor = Cursors.SizeAll
        grip.MouseDown += drag
        controls.Controls.Add(grip)
        resize = Label()
        resize.Text = "◢"
        resize.ForeColor = ink
        resize.Location = Point(pip.ClientSize.Width - 22, 20)
        resize.Size = Size(22, 20)
        resize.Anchor = AnchorStyles.Bottom | AnchorStyles.Right
        resize.Cursor = Cursors.SizeNWSE
        resize_start = None

        def begin_resize():
            nonlocal resize_start
            resize_start = (Cursor.Position, pip.Size)
            controls.Activate()
            resize.Capture = True

        def start_resize(_control, event):
            if event.Button == MouseButtons.Left:
                begin_resize()

        def resize_from_corner(_control, _event):
            if resize_start is None:
                return
            start, size = resize_start
            current = Cursor.Position
            work = Screen.FromControl(pip).WorkingArea
            pip.Size = Size(max(pip.MinimumSize.Width, min(size.Width + current.X - start.X, work.Right - pip.Left)),
                            max(pip.MinimumSize.Height, min(size.Height + current.Y - start.Y, work.Bottom - pip.Top)))

        def stop_resize(_control, _event):
            nonlocal resize_start
            resize_start = None

        resize.MouseDown += start_resize
        resize.MouseMove += resize_from_corner
        resize.MouseCaptureChanged += stop_resize
        resize.MouseUp += stop_resize
        controls.Controls.Add(resize)
        self.pip_grip, self.pip_resize = grip, resize
        pip.Controls.Add(surface)
        pip.FormClosing += closing
        pip.KeyDown += keyboard
        controls.KeyDown += keyboard
        self.pip = pip
        self.pip_surface = surface
        self.pip_controls = controls

        def click_control(x, y):
            row_top = pip.ClientSize.Height - controls.ClientSize.Height
            point = Point(x, y - row_top)
            for button in self.pip_buttons:
                if button.Bounds.Contains(point):
                    button.PerformClick()
                    return
            if grip.Bounds.Contains(point):
                move_window()
            elif resize.Bounds.Contains(point):
                begin_resize()

        self.pip_control_input = VideoOverlay(pip.Handle.ToInt64(), click_control)

        def position_controls(*_):
            if not pip.Visible:
                return
            y = pip.ClientSize.Height - controls.ClientSize.Height
            controls.ClientSize = Size(pip.ClientSize.Width, controls.ClientSize.Height)
            controls.Location = pip.PointToScreen(Point(0, y))
            self.pip_control_input.place_input((0, y, pip.ClientSize.Width, controls.ClientSize.Height))
            controls.BringToFront()

        self.position_pip_controls = position_controls
        pip.LocationChanged += position_controls
        pip.ClientSizeChanged += position_controls

    def _attach_panel(self):
        from System.Drawing import Color, Icon
        from System.Windows.Forms import Panel
        native = self.window.native
        self.window_icon = Icon(str(ROOT / "interface" / "cinenauta.ico"))
        native.Icon = self.window_icon
        self._suppress_alt_menu(native.Handle.ToInt64())

        def overlay_click(x, y):
            script = f"window.dispatchEvent(new CustomEvent('cinenauta-video-click', {{detail: [{x}, {y}]}}))"
            Thread(target=self.window.run_js, args=(script,), daemon=True).start()

        self.video_overlay = VideoOverlay(native.Handle.ToInt64(), overlay_click)
        panel = Panel()
        panel.BackColor = Color.Black
        panel.Visible = False
        native.Controls.Add(panel)
        self.panel = panel
        self.hwnd = panel.Handle.ToInt64()

        def move_input(_sender, _event):
            if panel.Visible and self.bounds and not self.bounds[1] and not (self.pip and self.pip.Visible):
                self.video_overlay.place_input((panel.Left, panel.Top, panel.Width, panel.Height))

        native.LocationChanged += move_input

    def _suppress_alt_menu(self, handle):
        # Bare Alt requests the caption menu. Alt+Space has a nonzero menu key.
        subclass = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_void_p, ctypes.c_uint,
                                     ctypes.c_size_t, ctypes.c_ssize_t, ctypes.c_size_t, ctypes.c_size_t)
        controls = ctypes.windll.comctl32
        default = controls.DefSubclassProc
        default.argtypes = (ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t)
        default.restype = ctypes.c_ssize_t
        install = controls.SetWindowSubclass
        install.argtypes = (ctypes.c_void_p, subclass, ctypes.c_size_t, ctypes.c_size_t)
        install.restype = ctypes.c_int
        remove = controls.RemoveWindowSubclass
        remove.argtypes = (ctypes.c_void_p, subclass, ctypes.c_size_t)
        remove.restype = ctypes.c_int

        @subclass
        def intercept(hwnd, message, command, key, hook_id, _):
            if message == 0x0112 and command & 0xFFF0 == 0xF100 and key == 0:
                return 0
            if message == 0x0082:  # WM_NCDESTROY
                remove(hwnd, self._alt_subclass, hook_id)
            return default(hwnd, message, command, key)

        self._alt_subclass = intercept
        install(handle, intercept, 1, 0)

    def _bind(self, window):
        self.window = window
        window.expose(self.restore, self.connect, self.catalog, self.details, self.favorite,
                      self.set_language, self.guide, self.home_guide, self.play, self.open_file, self.open_link, self.stop,
                      self.status, self.pause, self.seek, self.set_volume, self.tracks, self.set_track, self.retry_playback,
                      self.fullscreen, self.set_vod_fullscreen, self.set_vod_pip, self.update_pip_playback, self.place_video,
                      self.video_pointer, self.present_video_overlay, self.highlight_accent, self.refresh_home_catalogs,
                      self.home_trending, self.mark_watched, self.mark_episode_watched, self.set_auto_watched, self.search_cast,
                      self.refresh_series_updates, self.watch_queue, self.change_queue, self.organize_queue,
                      self.metadata_settings, self.open_letterboxd, self.episode_artwork, self.portraits)
        window.expose(self.sources, self.use_saved_source, self.add_playlist_url, self.add_playlist_file,
                      self.reload_source, self.rename_source, self.forget_source, self.set_live_format,
                      self.installed_version, self.check_update, self.open_update)
        window.events.before_show += self._attach_panel
        window.events.closing += self._close

    def _recover_interface(self):
        # The native window can load even when WebView2 fails to run app.js.
        self.window.run_js("""
            (() => {
                const root = document.querySelector("#cinenauta-windows");
                if (!root || root.dataset.ready === "true") return;
                const url = new URL(location.href);
                if (!url.searchParams.has("startup-retry")) {
                    url.searchParams.set("startup-retry", Date.now());
                    location.replace(url.href);
                    return;
                }
                root.querySelector("#cinenauta-hero-title").textContent = "Falha ao carregar a interface";
                root.querySelector("[data-highlight-summary]").textContent =
                    "Tente carregar a interface novamente.";
                const retry = root.querySelector("[data-feature]");
                retry.textContent = "Tentar novamente";
                retry.disabled = false;
                retry.hidden = false;
                retry.onclick = () => {
                    url.searchParams.delete("startup-retry");
                    location.replace(url.href);
                };
            })();
        """)

    def _close(self):
        if self.finalized:
            return True
        if not self.closing:
            self.closing = True
            Thread(target=self._finish, daemon=True).start()
        return False

    def _finish(self):
        def finish_player():
            if self.player:
                self._save_watch()
                player = self.player
                self.player = None
                player.close()
        try:
            self.worker.submit(finish_player).result()
        finally:
            self.worker.shutdown(wait=False, cancel_futures=True)
            self.finalized = True
            from System import Action

            def close_video_windows():
                if self.video_overlay:
                    self.video_overlay.close()
                if self.pip and not self.pip.IsDisposed:
                    if not self.pip_controls.IsDisposed:
                        self.pip_controls.Close()
                    self.pip_control_input.close()
                    self.pip.Close()

            self.window.native.Invoke(Action(close_video_windows))
            self.window.destroy()


def focus_existing_window():
    user32 = ctypes.windll.user32
    find_window = user32.FindWindowW
    find_window.argtypes = (ctypes.c_wchar_p, ctypes.c_wchar_p)
    find_window.restype = ctypes.c_void_p
    handle = find_window(None, "Cinenauta")
    if handle:
        user32.ShowWindowAsync(ctypes.c_void_p(handle), 3)  # SW_MAXIMIZE
        user32.SetForegroundWindow(ctypes.c_void_p(handle))


def main():
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    create_mutex = kernel32.CreateMutexW
    create_mutex.argtypes = (ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p)
    create_mutex.restype = ctypes.c_void_p
    handle = create_mutex(None, False, r"Local\Cinenauta.Desktop")
    existing = ctypes.get_last_error() == 183  # ERROR_ALREADY_EXISTS
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        if existing:
            focus_existing_window()
        else:
            open_desktop()
    finally:
        kernel32.CloseHandle(ctypes.c_void_p(handle))


def open_desktop():
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Cinenauta.MediaPlayer.Windows")
    desktop = Desktop()
    interface = ROOT / "interface" / "index.html"
    url = f"{interface}?revision={interface.stat().st_mtime_ns}"
    window = webview.create_window("Cinenauta", url=url,
                                   width=1200, height=790, min_size=(720, 490), maximized=True,
                                   background_color="#090F24")
    desktop._bind(window)
    window.events.loaded += desktop._recover_interface
    storage = Path(os.environ["LOCALAPPDATA"]) / "Player IPTV" / "webview"
    webview.start(gui="edgechromium", private_mode=False, storage_path=str(storage))


if __name__ == "__main__":
    main()
