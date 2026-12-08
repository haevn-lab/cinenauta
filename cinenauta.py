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
from urllib.parse import urlsplit

ROOT = Path(__file__).parent
if (ROOT / "runtime" / "python").is_dir():
    sys.path.append(str(ROOT / "runtime" / "python"))

import webview

from catalog_metadata import actor_credits, metadata, poster_accent, search_key, season_stills, trending_titles
from m3u import M3U
from player import MediaOpenError, Player, State
from testar_xtream import probe_channel
from watch_history import WatchHistory, WatchSession, account_key
from xtream import Xtream
from xtream_profile import PlaylistProfile, XtreamProfile

NETWORK_ERRORS = (OSError, ValueError, HTTPException)
HOME_CHANNEL_GROUPS = (
    (("cnn brasil", "globonews", "bandnews", "record news", "jovem pan news"), ("noticias", "news", "jornalismo")),
    (("telecine premium", "hbo", "megapix", "cinemax"), ("filmes", "cinema", "movies")),
    (("warner channel", "axn", "sony channel", "universal tv", "fx"), ("series", "seriados")),
    (("gnt", "multishow", "discovery channel", "globo", "sbt"), ("variedades", "entretenimento", "abertos", "documentarios")),
)
HOME_CATALOGS = ("Filmes", "Séries")


def error_message(error):
    if isinstance(error, HTTPError):
        return f"O servidor respondeu com HTTP {error.code}."
    return "Não foi possível concluir a solicitação ao provedor."


def image_url(value):
    try:
        parts = urlsplit(value)
        return value if parts.scheme in ("http", "https") and parts.hostname and parts.username is None else ""
    except ValueError:
        return ""


def channel_words(value):
    plain = normalize("NFKD", value.casefold()).encode("ascii", "ignore").decode()
    return " " + " ".join(re.findall(r"[a-z0-9]+", plain)) + " "


def shortlist_home_channels(channels):
    words = {item.stream_id: (channel_words(item.name), channel_words(item.category)) for item in channels}
    used = set()
    groups = []
    for names, categories in HOME_CHANNEL_GROUPS:
        ranked = []
        for item in channels:
            name, category = words[item.stream_id]
            if item.stream_id in used or any(word in name + category for word in
                                             (" adulto ", " adult ", " 18 ", " 24h ", " evento ")):
                continue
            brand = next((80 - index * 6 for index, label in enumerate(names) if f" {label} " in name), 0)
            group = 20 if any(f" {label} " in category for label in categories) else 0
            if brand or group:
                ranked.append((brand + group + (2 if " hd " in name else 0), item))
        best = sorted(ranked, key=lambda item: item[0], reverse=True)[:2]
        if best:
            group = [item for _, item in best]
            groups.append(group)
            used.update(item.stream_id for item in group)
    return groups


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
        self.profile = profile if profile is not None else XtreamProfile()
        saved_path = getattr(self.profile, "path", None)
        self.playlist_profile = PlaylistProfile(saved_path.with_name("m3u.dpapi")) if saved_path else None
        self.metadata_profile = XtreamProfile(saved_path.with_name("tmdb.dpapi")) if saved_path else None
        self.tmdb_token = ""
        self.metadata_revision = 0
        try:
            record = self.metadata_profile.read() if self.metadata_profile else None
            if isinstance(record, str):
                self.tmdb_token = record
        except (OSError, ValueError):
            pass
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
        self.volume = 75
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

    def restore(self):
        try:
            playlist = self.playlist_profile.load() if self.playlist_profile else None
            if playlist and playlist.get("active"):
                return self._load_playlist(playlist["mode"], playlist["location"])
            client = self.profile.load()
            return self._connect(client) if client else {"connected": False}
        except NETWORK_ERRORS as error:
            return {"connected": False, "error": error_message(error)}

    def connect(self, server, user, password, remember):
        try:
            client = Xtream(server, user.strip(), password)
            result = self._connect(client)
        except NETWORK_ERRORS as error:
            return {"error": error_message(error)}
        try:
            if remember:
                self.profile.save(client)
                self._prefer_playlist(False)
            else:
                self.profile.forget()
        except OSError:
            result["notice"] = "Conectado. Não foi possível atualizar o perfil salvo."
        return result

    def _connect(self, client):
        channels, preferred = client.live_catalog()
        self.stop()
        with self.lock:
            self.client = client
            self.account = account_key(client)
            self.catalogs = {"TV ao vivo": {item.stream_id: item for item in channels}}
            self.details_cache.clear()
            self.episodes.clear()
            self.live_formats.clear()
            self.preferred = preferred
        return {"connected": True, "channels": len(channels), "profile": self.account,
                "source": "m3u" if isinstance(client, M3U) else "xtream"}

    def sources(self):
        xtream_path = getattr(self.profile, "path", None)
        return {"xtream": bool(xtream_path and xtream_path.is_file()),
                "m3u": bool(self.playlist_profile and self.playlist_profile.path.is_file()),
                "active": ("m3u" if isinstance(self.client, M3U) else "xtream") if self.client else None}

    def _prefer_playlist(self, active):
        record = self.playlist_profile.load() if self.playlist_profile else None
        if record and bool(record.get("active")) != active:
            self.playlist_profile.write({**record, "active": active})

    def use_saved_source(self, kind):
        try:
            if kind == "m3u" and self.playlist_profile:
                record = self.playlist_profile.load()
                if record:
                    result = self._load_playlist(record["mode"], record["location"])
                    self._prefer_playlist(True)
                    return result
            elif kind == "xtream":
                client = self.profile.load()
                if client:
                    result = self._connect(client)
                    self._prefer_playlist(False)
                    return result
        except NETWORK_ERRORS as error:
            return {"error": error_message(error)}
        return {"error": "Essa fonte não está salva."}

    def _load_playlist(self, mode, location):
        client = M3U(mode, location)
        client.load()
        return self._connect(client)

    def _add_playlist(self, mode, location, remember):
        try:
            result = self._load_playlist(mode, location)
        except ValueError as error:
            return {"error": str(error)}
        except NETWORK_ERRORS as error:
            return {"error": error_message(error)}
        if remember and self.playlist_profile:
            try:
                self.playlist_profile.write({"mode": mode, "location": location, "active": True})
            except OSError:
                result["notice"] = "Lista aberta. Não foi possível salvá-la."
        return result

    def add_playlist_url(self, location, remember):
        return self._add_playlist("url", location.strip(), remember)

    def add_playlist_file(self, remember):
        selected = self.window.create_file_dialog(webview.FileDialog.OPEN,
                                                  file_types=("Listas M3U (*.m3u;*.m3u8)", "Todos (*.*)"))
        return self._add_playlist("file", selected[0], remember) if selected else {}

    def reload_source(self):
        if self.client is None:
            return {"error": "Adicione uma fonte primeiro."}
        try:
            if isinstance(self.client, M3U):
                return self._load_playlist(self.client.mode, self.client.location)
            return self._connect(self.client)
        except NETWORK_ERRORS as error:
            return {"error": error_message(error)}

    def forget_playlist(self):
        try:
            if self.playlist_profile:
                self.playlist_profile.forget()
        except OSError:
            return {"error": "Não foi possível remover a lista salva."}
        return {"notice": "Lista M3U removida das fontes salvas."}

    def forget(self):
        try:
            self.profile.forget()
        except OSError:
            return {"error": "Não foi possível apagar o perfil salvo."}
        return {"notice": "Perfil salvo removido."}

    def _catalog(self, section):
        with self.lock:
            client = self.client
            account = self.account
            existing = self.catalogs.get(section)
        if client is None:
            return client, account, {}
        if existing is None:
            loaded = client.on_demand_catalog(section)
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
        with ThreadPoolExecutor(max_workers=2, thread_name_prefix="tmdb-trending") as pool:
            results = pool.map(lambda kind: trending_titles(kind, self.language, self.tmdb_token), ("movie", "tv"))
            return dict(zip(HOME_CATALOGS, results))

    def search_cast(self, section, query):
        if section not in HOME_CATALOGS or not isinstance(query, str) or not 3 <= len(query.strip()) <= 100:
            return {"ids": [], "limited": False}
        token = self.tmdb_token or os.environ.get("CINENAUTA_TMDB_TOKEN")
        try:
            _, _, catalog = self._catalog(section)
            with self.lock:
                known_cast = {key[1]: value[0][1] for key, value in self.details_cache.items() if key[0] == section}
            name = search_key(query)
            found = {item.stream_id for item in catalog.values() if name and (
                name in search_key(item.cast) or any(name in search_key(actor) for actor, _ in known_cast.get(item.stream_id, ())))}
            if not token:
                return {"ids": list(found), "limited": True}
            kind = "movie" if section == "Filmes" else "tv"
            fields = ("title", "original_title", "release_date") if kind == "movie" else ("name", "original_name", "first_air_date")
            credits = [row for row in actor_credits(query.strip(), self.language, token) if row.get("media_type") == kind]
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
            return {"ids": list(found), "limited": False}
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
                detail = metadata(title, section, info, self.language, self.tmdb_token)
                genre = str(info.get("genre") or "").strip() if isinstance(info, dict) else ""
                with self.lock:
                    if self.client is not client:
                        return {}
                    self.episodes[identifier] = {episode.stream_id: episode for episode in episodes}
                    if self.metadata_revision == metadata_revision:
                        self.details_cache[key] = (detail, episodes, genre)
            else:
                detail, episodes, genre = cached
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

    def episode_artwork(self, identifier, season):
        if not isinstance(identifier, str) or type(season) is not int or not 0 <= season <= 9999:
            return {}
        with self.lock:
            cached = self.details_cache.get(("Séries", identifier))
            token = self.tmdb_token or os.environ.get("CINENAUTA_TMDB_TOKEN")
            language = self.language
        if not token or not cached or not cached[0][5]:
            return {}
        if not any(episode.season_number == season for episode in cached[1]):
            return {}
        try:
            return season_stills(cached[0][5], season, language, token)
        except NETWORK_ERRORS:
            return {}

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
        return {"configured": bool(self.tmdb_token or os.environ.get("CINENAUTA_TMDB_TOKEN")),
                "saved": bool(self.tmdb_token)}

    def set_tmdb_token(self, token):
        if not isinstance(token, str) or len(token) > 2048 or (token and (not token.isascii() or not re.fullmatch(r"[\w.-]+", token))):
            return {"error": "Use um token de leitura válido do TMDB."}
        try:
            if self.metadata_profile:
                if token:
                    self.metadata_profile.write(token)
                else:
                    self.metadata_profile.forget()
        except OSError:
            return {"error": "Não foi possível atualizar o token salvo."}
        with self.lock:
            self.tmdb_token = token
            self.metadata_revision += 1
            self.details_cache.clear()
        return self.metadata_settings()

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
            return {"items": self.history.watch_queue(account) if self.history and account else []}
        except (OSError, sqlite3.Error):
            return {"error": "Não foi possível carregar a fila."}

    def change_queue(self, section, identifier, action):
        if section not in HOME_CATALOGS or action not in ("add", "remove", "up", "down"):
            return {"error": "Operação de fila inválida."}
        with self.lock:
            account = self.account
            title = self.catalogs.get(section, {}).get(identifier)
        if not self.history or not account or (action == "add" and title is None):
            return {"error": "Título ou histórico local indisponível."}
        try:
            return {"items": self.history.change_queue(account, section, identifier, action, title.name if title else "")}
        except (OSError, sqlite3.Error):
            return {"error": "Não foi possível atualizar a fila."}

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
                        result.append({"title": title, "current": current, "start": start})
            result.sort(key=lambda item: (not item["current"], item["start"] or float("inf")))
            return result[:2]
        except (*NETWORK_ERRORS, AttributeError, TypeError):
            return []

    def home_guide(self):
        client, account, catalog = self._catalog("TV ao vivo")
        if client is None or not catalog:
            return {"favorites": False, "channels": []}
        favorites, _ = self._history(account, "TV ao vivo")
        channels = list(catalog.values())
        pinned = [item for item in channels if item.stream_id in favorites][:6]
        groups = [[item] for item in pinned] if pinned else shortlist_home_channels(channels)
        if not groups:
            return {"favorites": False, "channels": []}

        def load(item):
            entries = self._read_guide(client, item.stream_id)
            current = next((entry["title"] for entry in entries if entry["current"]), "")
            return {"id": item.stream_id, "name": item.name, "program": current, "cover": image_url(item.cover)}

        with ThreadPoolExecutor(max_workers=6, thread_name_prefix="home-guide") as pool:
            jobs = [[pool.submit(load, item) for item in group] for group in groups]
            rows = []
            for group in jobs:
                options = [job.result() for job in group]
                rows.append(next((item for item in options if item["program"]), options[0]))
        return {"favorites": bool(pinned), "channels": rows}

    def _new_reproduction(self, *args):
        with self.lock:
            self.revision += 1
            revision = self.revision
        self.worker.submit(self._start, revision, *args)
        return {"revision": revision}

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
            self.revision += 1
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
            if abs(self.watch.position - self.watch.saved_position) >= 5000:
                self._save_watch(final=False)
            playback.update(position=self.watch.position, duration=self.watch.duration,
                            seekable=bool(self.player.media_player_is_seekable(handle)))
        elif not self.live:
            playback.update(position=max(0, self.player.media_player_get_time(handle)),
                            duration=max(0, self.player.media_player_get_length(handle)),
                            seekable=bool(self.player.media_player_is_seekable(handle)))
        if state == State.PLAYING:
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
        if watch.resume or watch.position <= 0 or watch.position == watch.saved_position:
            return
        try:
            self.history.save(watch.account, watch.section, watch.title, watch.media,
                              watch.position, watch.duration)
            watch.saved_position = watch.position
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
        return self.worker.submit(lambda: self.player.tracks(bool(subtitles)) if self.player else []).result()

    def set_track(self, identifier, subtitles=False):
        self.worker.submit(self._control, "video_set_spu" if subtitles else "audio_set_track", int(identifier))

    def _control(self, method, *args):
        if self.player:
            getattr(self.player, method)(self.player.handle, *args)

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

    def place_video(self, bounds):
        if not self.panel or self.closing:
            return
        from System import Action
        coordinates = tuple(max(0, int(value)) for value in bounds) if bounds else None
        if coordinates == self.bounds:
            return
        self.bounds = coordinates

        def move():
            if coordinates is None:
                self.panel.Hide()
            else:
                self.panel.SetBounds(*coordinates)
                self.panel.Show()
                self.panel.BringToFront()

        self.window.native.BeginInvoke(Action(move))

    def _attach_panel(self):
        from System.Drawing import Color, Icon
        from System.Windows.Forms import Panel
        native = self.window.native
        self.window_icon = Icon(str(ROOT / "interface" / "cinenauta.ico"))
        native.Icon = self.window_icon
        self._suppress_alt_menu(native.Handle.ToInt64())
        panel = Panel()
        panel.BackColor = Color.Black
        panel.Visible = False
        native.Controls.Add(panel)
        self.panel = panel
        self.hwnd = panel.Handle.ToInt64()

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
        window.expose(self.restore, self.connect, self.forget, self.catalog, self.details, self.favorite,
                      self.set_language, self.guide, self.home_guide, self.play, self.open_file, self.open_link, self.stop,
                      self.status, self.pause, self.seek, self.set_volume, self.tracks, self.set_track,
                      self.fullscreen, self.set_vod_fullscreen, self.place_video, self.highlight_accent, self.refresh_home_catalogs,
                      self.home_trending, self.mark_watched, self.set_auto_watched, self.search_cast,
                      self.refresh_series_updates, self.watch_queue, self.change_queue,
                      self.metadata_settings, self.set_tmdb_token, self.episode_artwork)
        window.expose(self.sources, self.use_saved_source, self.add_playlist_url, self.add_playlist_file,
                      self.reload_source, self.forget_playlist, self.set_live_format)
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
                self.player.close()
        try:
            self.worker.submit(finish_player).result()
        finally:
            self.worker.shutdown(wait=False, cancel_futures=True)
            self.finalized = True
            self.window.destroy()


def main():
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Cinenauta.MediaPlayer.Windows")
    desktop = Desktop()
    window = webview.create_window("Cinenauta", url=str(ROOT / "interface" / "index.html"),
                                   width=1200, height=790, min_size=(720, 490),
                                   background_color="#090F24")
    desktop._bind(window)
    window.events.loaded += desktop._recover_interface
    storage = Path(os.environ["LOCALAPPDATA"]) / "Player IPTV" / "webview"
    webview.start(gui="edgechromium", private_mode=False, storage_path=str(storage))


if __name__ == "__main__":
    main()
