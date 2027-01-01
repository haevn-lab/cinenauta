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
import zlib
from threading import Lock, Thread
from time import monotonic
from unicodedata import normalize
from urllib.error import HTTPError
from urllib.parse import quote, unquote, urlsplit
from urllib.request import Request, urlopen
from xml.etree.ElementTree import parse as parse_xml

ROOT = Path(__file__).parent
if (ROOT / "runtime" / "python").is_dir():
    sys.path.append(str(ROOT / "runtime" / "python"))

import webview

from catalog_metadata import actor_credits, cast_portraits, metadata, poster_accent, search_key, season_stills, tmdb_available, trending_titles
from m3u import M3U
from player import MediaOpenError, Player, State
from tmdb_catalog import catalog_status
from video_overlay import VideoOverlay, win_function
from watch_history import WatchHistory, WatchSession, account_key
from windows_update import RELEASES, WindowsUpdate
from xtream import Channel, Title, Xtream, XtreamAccountError
from xtream_profile import SOURCE_LABELS, SourceProfiles, XtreamProfile, source_client, source_record

NETWORK_ERRORS = (OSError, ValueError, HTTPException)
VERSION = "0.3.6"
HOME_NETWORKS = ("globo", "sbt", "record", "band", "sportv", "cnn brasil", "hbo",
                 "cartoon network", "espn", "discovery channel", "telecine premium", "gnt",
                 "multishow", "globonews", "warner channel", "megapix")
HOME_CATALOGS = ("Filmes", "Séries")
TRACK_NAMES = {
    "pt-BR": {"portuguese", "portugues", "por", "pt", "pob"},
    "en-US": {"english", "ingles", "eng", "en"},
    "es-ES": {"spanish", "espanol", "espanhol", "spa", "es"},
    "fr-FR": {"french", "francais", "frances", "fre", "fra", "fr"},
    "de-DE": {"german", "deutsch", "alemao", "ger", "deu", "de"},
    "it-IT": {"italian", "italiano", "ita", "it"},
}


def pip_size(aspect, preferred_width, available_width, available_height):
    upper = max(1, min(available_width, int(available_height * aspect)))
    lower = min(upper, max(152, round(130 * aspect)))
    width = max(lower, min(upper, round(preferred_width)))
    return width, max(1, round(width / aspect))


def resize_pip(box, work, aspect, edges, dx, dy):
    left, top, width, height = box
    work_left, work_top, work_width, work_height = work
    horizontal, vertical = edges
    # Project a corner's motion onto the video diagonal and keep the opposite corner fixed.
    change_x = horizontal * dx
    change_y = vertical * dy * aspect
    if horizontal and vertical:
        change = (change_x * aspect ** 2 + change_y) / (aspect ** 2 + 1)
    else:
        change = change_x + change_y
    available_width = (work_left + work_width - left if horizontal > 0 else
                       left + width - work_left if horizontal < 0 else work_width)
    available_height = (work_top + work_height - top if vertical > 0 else
                        top + height - work_top if vertical < 0 else work_height)
    new_width, new_height = pip_size(aspect, width + change, available_width, available_height)
    x = left if horizontal > 0 else left + width - new_width if horizontal < 0 else left + (width - new_width) // 2
    y = top if vertical > 0 else top + height - new_height if vertical < 0 else top + (height - new_height) // 2
    x = max(work_left, min(x, work_left + work_width - new_width))
    y = max(work_top, min(y, work_top + work_height - new_height))
    return x, y, new_width, new_height


def error_message(error):
    if isinstance(error, HTTPError):
        return f"O servidor respondeu com HTTP {error.code}."
    return "Não foi possível concluir a solicitação ao provedor."


def provider_error(error):
    if isinstance(error, HTTPError):
        if error.code in (401, 403):
            return {"error": "O servidor recusou o acesso. Confira os dados da fonte."}
        unavailable = error.code in (404, 408, 429) or 500 <= error.code < 600
    else:
        unavailable = isinstance(error, (OSError, HTTPException, json.JSONDecodeError))
    if unavailable:
        return {"error": "Não conseguimos baixar as informações.", "providerUnavailable": True}
    return {"error": error_message(error)}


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
        self.updater = WindowsUpdate(ROOT, VERSION)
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
        self.playback_network = ThreadPoolExecutor(max_workers=2, thread_name_prefix="media-address")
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
        self.credits_minutes = None
        self.track_preferences = ("", "")
        self.pending_tracks = set()
        self.vod_fullscreen_restore = None
        self.live = None
        self.attempts = []
        self.pending_media = None
        self.reconnect_at = 0
        self.reconnections = 0
        self.buffering_since = 0
        self.requested_at = 0
        self.first_play_ms = None
        self.buffer_events = 0
        self.deadline = 0
        self.playing_since = 0
        self.hwnd = 0
        self.bounds = None
        self.panel = None
        self.pip = None
        self.pip_active = False
        self.pip_aspect = None
        self.pip_probe_after = 0
        self.video_overlay = None

    def restore(self):
        try:
            stored = self.source_profiles.load()
            record = next((entry for entry in stored["entries"] if entry["id"] == stored["active"]), None)
            return self._open_saved_source(record, restore=True) if record else {"connected": False}
        except NETWORK_ERRORS as error:
            return {"connected": False, "error": error_message(error)}

    def installed_version(self):
        return {"version": VERSION, "upgraded": self.updater.was_upgraded()}

    def check_update(self):
        return self.updater.check()

    def update_status(self):
        return self.updater.status

    def install_update(self):
        if self.closing or not self.updater.install():
            return {"state": "failed", "version": self.updater.status.get("version")}
        self._close()
        return self.updater.status

    def open_update(self, version):
        if isinstance(version, str) and re.fullmatch(r"\d{1,5}\.\d{1,5}\.\d{1,5}", version):
            try:
                os.startfile(f"{RELEASES}/tag/v{version}")
                return {}
            except OSError:
                pass
        return {"error": "Não foi possível abrir a versão no navegador."}

    def connect(self, server, user, password, remember, name=""):
        if not user.strip() or not password:
            return {"error": "Preencha o usuário e a senha.", "field": "user" if not user.strip() else "password"}
        try:
            client = Xtream(server, user.strip(), password)
        except ValueError:
            return {"error": "Informe um endereço HTTP ou HTTPS válido para o servidor.", "field": "server"}
        try:
            return self._add_source(client, remember, name)
        except XtreamAccountError as error:
            return {"error": str(error)}
        except NETWORK_ERRORS as error:
            return {"error": error_message(error)}

    def _connect(self, client, defer_channels=False):
        account = account_key(client)
        cached = set()
        if defer_channels:
            catalogs = {}
            if self.history:
                try:
                    for section, rows in self.history.cached_catalogs(account).items():
                        item_type = Channel if section == "TV ao vivo" else Title
                        catalogs[section] = {entry["stream_id"]: item_type(**entry) for entry in rows}
                except (sqlite3.Error, TypeError, ValueError, KeyError):
                    catalogs = {}
            cached = set(catalogs)
            preferred = "m3u8" if cached else client.preferred_output()
        else:
            channels, preferred = client.live_catalog()
            catalogs = {"TV ao vivo": {item.stream_id: item for item in channels}}
        self.stop()
        with self.lock:
            self.client = client
            self.account = account
            self.catalogs = catalogs
            self.details_cache.clear()
            self.episodes.clear()
            self.live_formats.clear()
            self.preferred = preferred
        if not defer_channels:
            self._cache_catalog(client, account, "TV ao vivo", catalogs["TV ao vivo"])
        return {"connected": True, "channels": len(catalogs.get("TV ao vivo", {})), "profile": account,
                "cachedSections": sorted(cached),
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
        result = self._launch_source(client, record["name"], cache=False)
        if remember and result.get("connected"):
            try:
                self._write_source(record)
            except NETWORK_ERRORS:
                result["notice"] = "Fonte aberta. Não foi possível salvá-la."
        if result.get("connected"):
            self._cache_playlist(client, record["id"])
        return result

    def _launch_source(self, client, name, restore=False, cache=True):
        cached = None
        if isinstance(client, M3U):
            if restore and client.mode == "url":
                try:
                    cached = self.source_profiles.read_playlist(account_key(client))
                    if cached:
                        client.load(cached)
                except (OSError, ValueError, zlib.error):
                    cached = None
                    client = M3U(client.mode, client.location, client.explicit_guide)
        try:
            if isinstance(client, M3U) and not cached:
                client.load()
            result = self._connect(client, defer_channels=restore and isinstance(client, Xtream))
        except (OSError, HTTPException, json.JSONDecodeError) as error:
            if isinstance(client, M3U) and client.mode == "file":
                raise
            return {"connected": False, **provider_error(error)}
        if cached:
            result["cachedSections"] = ["TV ao vivo", *HOME_CATALOGS]
        elif cache:
            self._cache_playlist(client, result["profile"])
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
            if not result.get("connected"):
                return result
            try:
                self._write_source(record)
            except NETWORK_ERRORS:
                result["notice"] = "Fonte aberta. Não foi possível guardar a seleção."
            return result
        except NETWORK_ERRORS as error:
            return {"error": error_message(error)}

    def _add_playlist(self, mode, location, remember, name, guide_url=""):
        try:
            return self._add_source(M3U(mode, location, guide_url), remember, name)
        except ValueError as error:
            return {"error": str(error)}
        except NETWORK_ERRORS as error:
            return {"error": error_message(error)}

    def add_playlist_url(self, location, remember, name="", guide_url=""):
        return self._add_playlist("url", location.strip(), remember, name, guide_url)

    def add_playlist_file(self, remember, name="", guide_url=""):
        selected = self.window.create_file_dialog(webview.FileDialog.OPEN,
                                                  file_types=("Listas M3U (*.m3u;*.m3u8)", "Todos (*.*)"))
        return self._add_playlist("file", selected[0], remember, name, guide_url) if selected else {}

    def reload_source(self):
        with self.lock:
            client, name = self.client, self.source_name
        if client is None:
            return {"error": "Adicione uma fonte primeiro."}
        try:
            if isinstance(client, M3U):
                client = M3U(client.mode, client.location, client.explicit_guide)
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
        if self.history:
            try:
                self.history.forget_catalog(identifier)
            except sqlite3.Error:
                pass
        try:
            self.source_profiles.playlist_cache_path(identifier).unlink(missing_ok=True)
        except (OSError, ValueError):
            pass
        return {"notice": "Fonte removida das fontes salvas."}

    def _cache_playlist(self, client, account):
        snapshot = getattr(client, "snapshot", None)
        if not isinstance(client, M3U) or not snapshot:
            return
        del client.snapshot
        try:
            with self.source_lock:
                if any(record["id"] == account for record in self.source_profiles.load()["entries"]):
                    self.source_profiles.remember_playlist(account, snapshot)
        except (OSError, ValueError):
            pass

    def _cache_catalog(self, client, account, section, items):
        if not self.history or not isinstance(client, Xtream):
            return
        try:
            with self.source_lock:
                if not any(record["id"] == account for record in self.source_profiles.load()["entries"]):
                    return
        except (OSError, ValueError):
            return
        rows = []
        for item in items.values():
            # Channel and Title contain only scalar fields.
            row = vars(item).copy()
            for field in ("cover", "backdrop"):
                if not row.get(field):
                    continue
                try:
                    url = urlsplit(row[field])
                    parts = set(unquote(url.path).split("/"))
                    if (url.query or url.fragment or url.username or not image_url(row[field])
                            or client.username in parts or client.password in parts):
                        row[field] = ""
                except ValueError:
                    row[field] = ""
            rows.append(row)
        try:
            with self.source_lock:
                if not any(record["id"] == account for record in self.source_profiles.load()["entries"]):
                    return
                self.history.save_catalog(account, section, rows)
        except (OSError, sqlite3.Error, ValueError):
            pass

    def _catalog(self, section, refresh=False):
        with self.lock:
            client = self.client
            account = self.account
            existing = self.catalogs.get(section)
        if client is None:
            return client, account, {}
        if existing is None or refresh:
            if section == "TV ao vivo":
                loaded, preferred = client.live_catalog()
            else:
                loaded, preferred = client.on_demand_catalog(section), None
            entries = {item.stream_id: item for item in loaded}
            with self.lock:
                if client is not self.client:
                    raise ValueError("A fonte mudou.")
                if existing is not None:
                    for key in tuple(self.details_cache):
                        if key[0] == section and existing.get(key[1]) != entries.get(key[1]):
                            self.details_cache.pop(key, None)
                self.catalogs[section] = existing = entries
                if preferred:
                    self.preferred = preferred
            self._cache_catalog(client, account, section, entries)
        return client, account, existing

    def _history(self, account, section):
        if self.history is not None and account:
            try:
                return self.history.snapshot(account, section)
            except (OSError, sqlite3.Error):
                pass
        return set(), {}

    def catalog(self, section, refresh=False):
        if section not in ("TV ao vivo", "Filmes", "Séries"):
            return {"items": []}
        try:
            _, account, catalog = self._catalog(section, bool(refresh))
            favorites, progress = self._history(account, section)
        except NETWORK_ERRORS as error:
            return {"items": [], **provider_error(error)}
        return {"items": self._catalog_rows(catalog, favorites, progress, account, section)}

    def catalog_item(self, section, identifier):
        with self.lock:
            item = self.catalogs.get(section, {}).get(identifier)
            account = self.account
        if item is None or section not in HOME_CATALOGS:
            return {}
        return self._catalog_rows({identifier: item}, *self._history(account, section), account, section)[0]

    def _catalog_rows(self, catalog, favorites, progress, account, section):
        try:
            watched = self.history.watched_titles(account, section) if self.history and account else {}
            series = self.history.series_baselines(account) if self.history and account and section == "Séries" else {}
        except (OSError, sqlite3.Error):
            watched, series = {}, {}
        items = []
        for item in catalog.values():
            positions = progress.get(item.stream_id, {})
            media, latest = next(iter(positions.items()), (None, None))
            if section == "Séries" and item.stream_id not in watched:
                media, latest = next(((key, position) for key, position in positions.items() if position.resume),
                                     (media, latest))
            episode = (self.episodes.get(item.stream_id, {}).get(media)
                       if section == "Séries" and self.account == account else None)
            if (episode is None and media and section == "Séries" and self.account == account
                    and isinstance(self.client, M3U)):
                # The playlist already contains episode numbers before the first details request.
                episode = next((entry for _, _, entry in self.client.episodes.get(item.stream_id, ())
                                if entry.stream_id == media), None)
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
                          "remaining": max(0, latest.length - latest.time) if latest else 0,
                          "resumeEpisode": {"season": episode.season_number, "number": episode.episode_number}
                          if episode and episode.episode_number > 0 else None})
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
                refreshed_client = M3U(client.mode, client.location, client.explicit_guide)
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
        self._cache_playlist(refreshed_client, account)
        for section, items in refreshed.items():
            self._cache_catalog(refreshed_client, account, section, items)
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

    def mark_season_watched(self, identifier, season):
        if not isinstance(identifier, str) or type(season) is not int:
            return {"error": "Temporada ou histórico indisponível."}
        with self.lock:
            account = self.account
            title = self.catalogs.get("Séries", {}).get(identifier)
            episodes = tuple(self.episodes.get(identifier, {}).values())
        selected = tuple((episode.stream_id, episode.duration) for episode in episodes if episode.season_number == season)
        if not self.history or not account or not title or not selected:
            return {"error": "Temporada ou histórico indisponível."}
        episode_ids = {episode.stream_id for episode in episodes}
        selected_ids = {media for media, _ in selected}

        def mark():
            self.history.mark_season_watched(account, identifier, selected, episode_ids, title.added)
            watch = self.watch
            if (watch and (watch.account, watch.section, watch.title) == (account, "Séries", identifier)
                    and watch.media in selected_ids):
                watch.completed = True

        try:
            self.worker.submit(mark).result()
            if self.account != account:
                return {}
            item = self._catalog_rows({identifier: title}, *self._history(account, "Séries"), account, "Séries")[0]
            return {"details": self.details("Séries", identifier), "item": item}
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

    def set_playback_preferences(self, credits, audio, subtitles):
        self.credits_minutes = int(credits) if credits in ("0", "2", "5", "10") else None
        self.track_preferences = (audio if audio in TRACK_NAMES else "",
                                  subtitles if subtitles in (*TRACK_NAMES, "off") else "")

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
            return provider_error(error)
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
        if not cached or not cached[0][5]:
            return {}
        if not any(episode.season_number == season for episode in cached[1]):
            return {}
        try:
            return season_stills(cached[0][5], season)
        except NETWORK_ERRORS:
            return {"error": "Falha ao carregar"}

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
        return catalog_status()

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

    def guide(self, identifier, limit=2):
        with self.lock:
            client = self.client
            available = identifier in self.catalogs.get("TV ao vivo", {})
        if not available or not client:
            return []
        return self._read_guide(client, identifier, min(12, max(1, int(limit))))

    def guide_overview(self, identifier):
        with self.lock:
            client, account = self.client, self.account
            catalog = dict(self.catalogs.get("TV ao vivo", {}))
        if not client or not catalog:
            return []
        favorites, _ = self._history(account, "TV ao vivo")
        shortlist = shortlist_home_channels(catalog.values(), favorites)
        if identifier in catalog:
            shortlist = [catalog[identifier], *(item for item in shortlist if item.stream_id != identifier)]

        def read(channel):
            return {"name": channel.name, "programs": self._read_guide(client, channel.stream_id, 12)}

        with ThreadPoolExecutor(max_workers=4, thread_name_prefix="schedule") as pool:
            return list(pool.map(read, shortlist[:8]))

    @staticmethod
    def _read_guide(client, identifier, limit=2):
        try:
            current_time = datetime.now().timestamp()
            if isinstance(client, M3U):
                return [{**item, "current": item["start"] <= current_time < item["end"]}
                        for item in client.guide_programs(identifier, limit)]
            response = client.request("get_short_epg", stream_id=identifier, limit=max(4, limit))
            entries = response.get("epg_listings", [])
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
            return result[:limit]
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
            self.requested_at = monotonic()
        self.worker.submit(self._start, revision, *args)
        return {"revision": revision}

    def retry_playback(self, previous_revision, position=0):
        position = max(0, int(position))
        with self.lock:
            if self.closing or self.revision != previous_revision or self.playback_request is None:
                return {"error": "A reprodução não está mais disponível."}
            self.revision += 1
            revision = self.revision
            self.requested_at = monotonic()
            client, channel, location, watch, local = self.playback_request
            if watch is not None:
                watch = WatchSession(watch.account, watch.section, watch.title, watch.media, position or watch.resume)
            self.playback_request = (client, channel, location, watch, local)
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
                return self._new_reproduction(client, item, source, None, local)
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
        if self.pending_media:
            self.pending_media[0].cancel()
            self.pending_media = None
        if self.player:
            self._save_watch()
            self.player.media_player_stop(self.player.handle)
        self.watch = None
        self.live = None
        self.attempts = []
        self.reconnect_at = 0
        self.reconnections = 0
        self.buffering_since = 0
        self.first_play_ms = None
        self.buffer_events = 0
        self.playback = {"state": "idle", "revision": revision}

    def _start(self, revision, client, channel, location, watch, local):
        if revision != self.revision or self.closing:
            return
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
            if isinstance(client, M3U):
                candidates = [(location, local, "direct")]
            else:
                preferred = self.live_format_preference
                if preferred == "auto":
                    preferred = self.live_formats.get(channel.stream_id, self.preferred)
                alternate = "ts" if preferred == "m3u8" else "m3u8"
                candidates = [(client.live_url(channel, fmt), False, fmt) for fmt in (preferred, alternate)]
            self.live = (channel.stream_id, candidates)
            self.attempts = candidates.copy()
            self._next_live(revision)
        elif watch is not None and client is not None and watch.section != "Séries":
            self._resolve_video(client, location)
        elif revision == self.revision:
            self._open_video(revision, location, local)

    def _resolve_video(self, client, location):
        self.pending_media = (self.playback_network.submit(client.resolve_on_demand_url, location), location)
        self.deadline = monotonic() + 8

    def _open_video(self, revision, location, local=False):
        if not self._open(revision, location, local=local) and not self._recover_video(revision):
            self.playback = {"state": "error", "revision": revision, "message": "Não foi possível abrir este vídeo."}

    def _recover_video(self, revision):
        # Allow a single recovery per request. A new title or manual retry resets it.
        if self.reconnections or not self.watch or self.live or self.closing or revision != self.revision:
            return False
        if self.playback_request is None:
            return False
        client, _, location, _, local = self.playback_request
        if local:
            return False
        self.reconnections += 1
        self._save_watch(final=False)
        self.player.media_player_stop(self.player.handle)
        watch = self.watch
        self.watch = WatchSession(watch.account, watch.section, watch.title, watch.media,
                                  watch.position or watch.resume)
        self.playing_since = 0
        self.playback = {"state": "loading", "revision": revision}
        if client is not None and watch.section == "Séries" and not watch.position:
            # Some providers only redirect the initial HTTP range request.
            self._resolve_video(client, location)
        else:
            self._open_video(revision, location)
        return True

    def _open(self, revision, location, local=False, output=None):
        try:
            if self.watch and not local:
                self.player.open(location, on_demand=True)
            else:
                self.player.open(location, local)
        except (MediaOpenError, OSError):
            return False
        self.player.audio_set_volume(self.player.handle, self.volume)
        self.volume_pending = True
        self.deadline = monotonic() + (10 if output else 25)
        self.last_video_time = -1
        self.last_video_progress = 0
        self.playing_since = 0
        self.buffering_since = 0
        self.pending_tracks = {index for index, value in enumerate(self.track_preferences) if value}
        self.playback = {"state": "loading", "revision": revision, "format": output}
        return True

    def _next_live(self, revision):
        while revision == self.revision and self.attempts:
            location, local, output = self.attempts.pop(0)
            if self._open(revision, location, local, output):
                return
        if revision != self.revision:
            return
        if self.reconnections < 2:
            self.reconnections += 1
            self.reconnect_at = monotonic() + self.reconnections
            self.playback = {"state": "reconnecting", "revision": revision, "attempt": self.reconnections}
        else:
            self.playback = {"state": "error", "revision": revision, "message": "Não foi possível abrir este canal."}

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
        if self.pending_media:
            future, location = self.pending_media
            if not future.done() and monotonic() < self.deadline:
                return playback
            self.pending_media = None
            if future.done():
                try:
                    location = future.result()
                except NETWORK_ERRORS:
                    pass
            else:
                future.cancel()
            if playback["revision"] == self.revision:
                self._open_video(playback["revision"], location)
            return self.playback.copy()
        now = monotonic()
        if self.reconnect_at:
            if now >= self.reconnect_at:
                self.reconnect_at = 0
                self.attempts = self.live[1][:1]
                self._next_live(playback["revision"])
            return self.playback.copy()
        handle = self.player.handle
        state = self.player.media_player_get_state(handle)
        if self.pip_active and now >= self.pip_probe_after and state in (State.PLAYING, State.PAUSED):
            self.pip_probe_after = now + 1
            aspect = self.player.video_aspect()
            if aspect and aspect != self.pip_aspect:
                from System import Action
                revision = playback["revision"]

                def refresh_pip_aspect():
                    if self.pip_active and self.revision == revision:
                        self.fit_pip_aspect(aspect)

                self.window.native.BeginInvoke(Action(refresh_pip_aspect))
        if self.watch:
            self.watch.sample(self.player, state)
            if state == State.PAUSED or self.watch.position != self.last_video_time:
                self.last_video_time = self.watch.position
                self.last_video_progress = now
            if not self.watch.completed and (abs(self.watch.position - self.watch.saved_position) >= 5000
                                             or self.auto_watched and self.watch.at_credits(self.credits_minutes)):
                self._save_watch(final=False)
            playback.update(position=self.watch.position, duration=self.watch.duration,
                            seekable=bool(self.player.media_player_is_seekable(handle)))
        elif not self.live:
            playback.update(position=max(0, self.player.media_player_get_time(handle)),
                            duration=max(0, self.player.media_player_get_length(handle)),
                            seekable=bool(self.player.media_player_is_seekable(handle)))
        stalled = (self.watch and self.playing_since and state in (State.PLAYING, State.BUFFERING)
                   and now - self.last_video_progress > 25)
        if stalled:
            if self._recover_video(playback["revision"]):
                return self.playback.copy()
            self._save_watch(final=False)
            self.player.media_player_stop(handle)
            playback.update(state="error", message="A reprodução foi interrompida.")
        elif state == State.PLAYING:
            self.buffering_since = 0
            if self.volume_pending:
                self.volume_pending = self.player.audio_set_volume(handle, self.volume) != 0
            if not self.playing_since:
                self.playing_since = monotonic()
            if self.first_play_ms is None:
                self.first_play_ms = max(0, round((now - self.requested_at)*1000))
            elif self.live and now - self.playing_since >= 2:
                if playback["format"] in ("m3u8", "ts"):
                    self.live_formats[self.live[0]] = playback["format"]
                    self.live[1].sort(key=lambda item: item[2] != playback["format"])
                self.attempts.clear()
            if self.pending_tracks and now - self.playing_since < 6:
                self._apply_track_preferences()
            playback["state"] = "playing"
        elif state == State.PAUSED:
            playback["state"] = "paused"
        elif (state in (State.ERROR, State.ENDED) or not self.playing_since and now > self.deadline
              or self.live and self.buffering_since and now - self.buffering_since > 10):
            if self.live:
                self._next_live(playback["revision"])
                return self.playback.copy()
            completed = state == State.ENDED and self.playing_since
            # A truncated response may look like a normal EOF to VLC.
            interrupted = (completed and self.watch and self.watch.duration - self.watch.position > 3000
                           and not self.watch.at_credits(self.credits_minutes))
            if interrupted:
                completed = False
            if not completed and self._recover_video(playback["revision"]):
                return self.playback.copy()
            if completed and self.watch and 0 < self.watch.duration - self.watch.position <= 3000:
                self.watch.position = self.watch.duration
            self._save_watch(final=False)
            if completed and self.auto_watched and self.watch and self.history:
                self._auto_mark_completed()
            playback.update(state="ended" if completed else "error", message="A transmissão encerrou." if completed
                            else "A reprodução foi interrompida." if self.playing_since
                            else "Não foi possível iniciar a reprodução.")
        elif state == State.BUFFERING:
            if self.playing_since and not self.buffering_since:
                self.buffer_events += 1
            self.buffering_since = self.buffering_since or now
            playback["state"] = "buffering" if self.playing_since else "loading"
        if self.first_play_ms is not None:
            playback.update(firstPlayMs=self.first_play_ms, bufferEvents=self.buffer_events)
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
        complete = self.auto_watched and watch.at_credits(self.credits_minutes)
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

    def pause(self, paused=None, revision=None):
        if paused is None:
            self.worker.submit(self._control, "media_player_pause")
            return

        def apply():
            if revision != self.revision or self.playback.get("revision") != revision or not self.player:
                return False
            self._control("media_player_set_pause", int(bool(paused)))
            return True

        return self.worker.submit(apply).result()

    def seek(self, milliseconds):
        def seek_current():
            if self.watch:
                self.watch.seek_quiet_until = monotonic() + 3
            self._control("media_player_set_time", max(0, int(milliseconds)))
        self.worker.submit(seek_current)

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
        def apply():
            result = self._control("video_set_spu" if subtitles else "audio_set_track", int(identifier))
            if result == 0:
                self.pending_tracks.discard(int(bool(subtitles)))
            return result
        result = self.worker.submit(apply).result()
        return result == 0

    def _apply_track_preferences(self):
        for kind in tuple(self.pending_tracks):
            language = self.track_preferences[kind]
            operation = "video_set_spu" if kind else "audio_set_track"
            if language == "off":
                matched = -1
            else:
                aliases = TRACK_NAMES.get(language, set())
                matched = next((identifier for identifier, name in self.player.tracks(bool(kind)) if identifier >= 0
                                and aliases.intersection(channel_words(name).split())), None)
            if matched is not None and self._control(operation, matched) == 0:
                self.pending_tracks.discard(kind)

    def open_subtitle(self):
        revision = self.revision
        selected = self.window.create_file_dialog(webview.FileDialog.OPEN,
                                                  file_types=("Legendas (*.srt;*.ass;*.ssa;*.vtt)",))
        if not selected:
            return {}

        def attach():
            if revision != self.revision or not self.player:
                return False
            source = Path(selected[0]).resolve().as_uri().encode("utf-8")
            result = self._control("media_player_add_slave", 0, source, True) == 0
            if result:
                self.pending_tracks.discard(1)
            return result
        return {"added": self.worker.submit(attach).result()}

    def adjust_track_delay(self, subtitles, delta):
        def adjust():
            current = self._control("video_get_spu_delay" if subtitles else "audio_get_delay") or 0
            value = max(-10_000_000, min(10_000_000, current + max(-500, min(500, int(delta)))*1000))
            operation = "video_set_spu_delay" if subtitles else "audio_set_delay"
            return value//1000 if self._control(operation, value) == 0 else current//1000
        return self.worker.submit(adjust).result()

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
                if self.video_overlay.has_control_at(*pointer[:2]):
                    from System import Action
                    self.window.native.BeginInvoke(Action(self.video_overlay.sync_cursor))
                return pointer
        return None

    def present_video_overlay(self, frames, hit_areas=()):
        if not self.video_overlay or self.closing:
            return
        from System import Action

        def present():
            if not self.bounds or not self.bounds[0] or self.pip and self.pip.Visible:
                self.video_overlay.present([])
            else:
                self.video_overlay.present(frames, hit_areas)

        self.window.native.Invoke(Action(present))

    def set_vod_pip(self, enabled, labels=None):
        from System import Action

        aspect = None
        if enabled:
            def read_aspect():
                return self.player.video_aspect() if self.player else None

            aspect = self.worker.submit(read_aspect).result()

        def update():
            native = self.window.native
            if enabled:
                self.video_overlay.place_input(None)
                self.video_overlay.present([])
                if self.pip is None:
                    self._create_pip()
                self.fit_pip_aspect(aspect or 16 / 9)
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
                self.pip_probe_after = 0
                self.pip_active = True
            elif self.pip and self.pip.Visible:
                self.pip_active = False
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
        for control, label in zip(self.pip_buttons, (*labels[:3], *labels[6:]), strict=True):
            control.AccessibleName = label
            self.pip_tooltips.SetToolTip(control, label)
        self.pip.Text = labels[5]
        self.pip_controls.AccessibleDescription = ". ".join(labels[3:5])

    def update_pip_playback(self, playing, label, labels=None, timeline=None):
        from System import Action

        def update():
            if self.pip and self.pip.Visible:
                if labels:
                    self._label_pip(labels)
                button = self.pip_buttons[0]
                icon = "pause" if playing else "play"
                self.pip_play_icon = icon
                button.AccessibleName = label
                self.pip_tooltips.SetToolTip(button, label)
                if timeline is not None:
                    self.update_pip_timeline(*timeline)

        self.window.native.Invoke(Action(update))

    def _create_pip(self):
        from ctypes import wintypes
        from System import Array, Convert
        from System.Drawing import (
            Bitmap, Color, Font, Graphics, Pen, Point, PointF, Rectangle, RectangleF,
            Size, SolidBrush, StringAlignment, StringFormat,
        )
        from System.Drawing.Drawing2D import LineCap, LineJoin, SmoothingMode
        from System.Drawing.Imaging import ImageFormat, PixelFormat
        from System.Drawing.Text import TextRenderingHint
        from System.IO import MemoryStream
        from System.Windows.Forms import (
            AccessibleRole, Button, Cursors, DockStyle, FlatStyle,
            Form, FormBorderStyle, FormStartPosition, Keys, Panel, Screen, SystemInformation, Timer, ToolTip,
        )

        user = ctypes.WinDLL("user32", use_last_error=True)
        send_message = win_function(user, "SendMessageW", ctypes.c_ssize_t, wintypes.HWND,
                                    wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
        pip = Form()
        pip.Icon = self.window_icon
        pip.TopMost = True
        pip.ShowInTaskbar = False
        pip.FormBorderStyle = getattr(FormBorderStyle, "None")
        pip.StartPosition = FormStartPosition.Manual
        pip.BackColor = Color.Black
        pip.ClientSize = Size(416, 234)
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
        controls.ClientSize = pip.ClientSize
        controls.KeyPreview = True
        transparent = Color.FromArgb(1, 2, 3)
        ink = Color.FromArgb(248, 251, 255)
        highlight = Color.FromArgb(105, 231, 255)
        charcoal = Color.FromArgb(24, 27, 32)
        chip = Color.FromArgb(166, 20, 23, 29)
        chip_hover = Color.FromArgb(224, 35, 45, 56)
        light = Color.FromArgb(232, 240, 245, 249)
        light_hover = Color.FromArgb(191, 236, 246)
        controls_visible = True
        last_activity = monotonic()
        pointer_position = None
        hovered_control = None
        tooltip_at = None
        keyboard_navigation = False
        clock_bounds = Rectangle.Empty
        cached_artwork = {}
        last_presentation = None
        controls.BackColor = transparent
        controls.TransparencyKey = transparent
        self.pip_play_icon = "pause"
        # The PiP controls use the same straight-line SVGs as the main interface.
        artwork = {}
        for name in ("play", "pause", "pip-return", "close", "pip-skip", "pip-sound", "pip-muted"):
            svg = parse_xml(ROOT / "interface" / "icons" / (name + ".svg")).getroot()
            paths = []
            for shape in svg:
                values = [float(value) for value in shape.attrib["points"].split()]
                if shape.tag.endswith("}polygon"):
                    values += values[:2]
                paths.append(Array[PointF]([PointF(x, y) for x, y in zip(values[::2], values[1::2], strict=True)]))
            artwork[name] = paths

        def paint_focus(control, graphics):
            if not keyboard_navigation or not control.Focused:
                return
            with Pen(highlight, 2) as pen:
                y = control.Height - 2
                graphics.DrawLine(pen, control.Width // 2 - 6, y, control.Width // 2 + 6, y)

        def paint_icon(control, graphics, name, mirror=False, caption=None):
            is_play = name in ("play", "pause")
            hovered = control == hovered_control
            background = (light_hover if hovered else light) if is_play else (chip_hover if hovered else chip)
            color = charcoal if is_play else ink if control.Enabled else Color.FromArgb(150, 158, 169)
            with SolidBrush(background) as brush:
                diameter = min(control.Width, control.Height) - 4
                graphics.FillEllipse(brush, (control.Width - diameter) / 2, (control.Height - diameter) / 2,
                                     float(diameter), float(diameter))
            size = min(24 if is_play else 19, control.Height - 8)
            saved = graphics.Save()
            origin_x = (control.Width - size) / 2
            origin_y = (control.Height - size) / 2
            graphics.TranslateTransform(origin_x, origin_y)
            graphics.ScaleTransform(size / 24, size / 24)
            if mirror:
                graphics.TranslateTransform(24, 0)
                graphics.ScaleTransform(-1, 1)
            try:
                with Pen(color, 2.2) as pen:
                    pen.StartCap = pen.EndCap = LineCap.Round
                    pen.LineJoin = LineJoin.Round
                    for path in artwork[name]:
                        graphics.DrawLines(pen, path)
            finally:
                graphics.Restore(saved)
            if caption:
                with StringFormat() as align, SolidBrush(color) as brush:
                    align.Alignment = align.LineAlignment = StringAlignment.Center
                    graphics.DrawString(caption, small_font, brush,
                                        RectangleF(0, 0, control.Width, control.Height), align)
            paint_focus(control, graphics)

        def notify(action, value=None):
            script = ("window.dispatchEvent(new CustomEvent('cinenauta-pip-" + action
                      + "', {detail: " + json.dumps(value) + "}))")
            Thread(target=self.window.run_js, args=(script,), daemon=True).start()

        def closing(_sender, event):
            if not self.closing:
                event.Cancel = True
                notify("close")

        def keyboard(_sender, event):
            if event.KeyCode == Keys.Escape:
                notify("return")
            elif event.KeyCode == Keys.K:
                notify("pause")
            elif event.KeyCode in (Keys.J, Keys.L):
                notify("skip", -10000 if event.KeyCode == Keys.J else 10000)
            elif event.KeyCode == Keys.M:
                notify("mute")
            elif timeline.Focused and not event.Control and event.KeyCode in (Keys.Left, Keys.Right):
                position = timeline_state["position"] + (-5000 if event.KeyCode == Keys.Left else 5000)
                notify("seek", max(0, min(timeline_state["duration"], position)))
            elif event.Control and event.KeyCode in (Keys.Left, Keys.Right, Keys.Up, Keys.Down):
                dx = -16 if event.KeyCode == Keys.Left else 16 if event.KeyCode == Keys.Right else 0
                dy = -16 if event.KeyCode == Keys.Up else 16 if event.KeyCode == Keys.Down else 0
                work = Screen.FromControl(pip).WorkingArea
                if event.Shift:
                    aspect = self.pip_aspect
                    width, height = pip_size(aspect, pip.Width + dx + dy * aspect, work.Width, work.Height)
                    pip.Bounds = Rectangle(min(pip.Left, work.Right - width), min(pip.Top, work.Bottom - height),
                                           width, height)
                else:
                    pip.Location = Point(max(work.Left, min(pip.Left + dx, work.Right - pip.Width)),
                                         max(work.Top, min(pip.Top + dy, work.Bottom - pip.Height)))
            else:
                return
            reveal_controls()
            event.SuppressKeyPress = True

        self.pip_tooltips = ToolTip()
        self.pip_buttons = []
        small_font = Font("Segoe UI", 6)
        clock_font = Font("Segoe UI", 8)
        timeline_state = {"position": 0, "duration": 0, "preview": None, "muted": False, "label": ""}
        bindings = (("pause", "pause", None), ("pip-return", "return", None), ("close", "close", None),
                    ("pip-skip", "skip", -10000), ("pip-skip", "skip", 10000), ("pip-sound", "mute", None),
                    (None, "seek", None))
        for index, (icon, action, value) in enumerate(bindings):
            button = Button()
            button.AccessibleRole = AccessibleRole.Slider if action == "seek" else AccessibleRole.PushButton
            button.Cursor = Cursors.Hand
            button.TabIndex = (3, 0, 1, 2, 4, 6, 5)[index]
            button.ForeColor = ink
            button.BackColor = transparent
            button.FlatStyle = FlatStyle.Flat
            button.FlatAppearance.BorderSize = 0
            button.FlatAppearance.MouseOverBackColor = transparent
            button.FlatAppearance.MouseDownBackColor = transparent
            button.Paint += lambda _control, event: event.Graphics.Clear(transparent)
            def focus(control, _event):
                # Keep the focus cue inside the control as a line, without the system frame.
                send_message(control.Handle.ToInt64(), 0x0128, 0x00010001, 0)
            button.GotFocus += focus
            if action != "seek":
                button.Click += lambda _sender, _event, command=action, detail=value: notify(command, detail)
            controls.Controls.Add(button)
            self.pip_buttons.append(button)

        rewind, forward, audio, timeline = self.pip_buttons[3:]

        def draw_timeline(control, graphics):
            y = control.Height // 2
            left, right = 6, max(7, control.Width - 6)
            position = timeline_state["preview"]
            if position is None:
                position = timeline_state["position"]
            fraction = position / max(1, timeline_state["duration"])
            marker = left + (right - left) * min(1, max(0, fraction))
            for color, end in ((Color.FromArgb(170, 242, 246, 250), right), (highlight, marker)):
                with Pen(color, 2.5) as pen:
                    pen.StartCap = pen.EndCap = LineCap.Round
                    graphics.DrawLine(pen, float(left), float(y), float(end), float(y))
            if control.Enabled:
                with SolidBrush(highlight) as brush:
                    radius = 4 if control == hovered_control or keyboard_navigation and control.Focused else 3
                    graphics.FillEllipse(brush, float(marker - radius), float(y - radius), 2.0 * radius, 2.0 * radius)
            paint_focus(control, graphics)

        def draw_clock(graphics):
            with StringFormat() as align, SolidBrush(Color.FromArgb(180, 0, 0, 0)) as shade, SolidBrush(ink) as brush:
                align.Alignment = StringAlignment.Far
                align.LineAlignment = StringAlignment.Center
                box = RectangleF(0, 1, clock_bounds.Width - 1, clock_bounds.Height)
                graphics.DrawString(timeline_state["label"], clock_font, shade, box, align)
                box.Y = 0
                graphics.DrawString(timeline_state["label"], clock_font, brush, box, align)

        def render_layer(index, bounds, appearance, draw):
            signature = (bounds.Width, bounds.Height, appearance)
            cached = cached_artwork.get(index)
            if cached is None or cached[0] != signature:
                # An ARGB bitmap preserves fractional coverage at the edge of each glyph.
                with Bitmap(bounds.Width, bounds.Height, PixelFormat.Format32bppArgb) as bitmap, MemoryStream() as stream:
                    with Graphics.FromImage(bitmap) as graphics:
                        graphics.SmoothingMode = SmoothingMode.AntiAlias
                        graphics.TextRenderingHint = TextRenderingHint.AntiAliasGridFit
                        draw(graphics)
                    bitmap.Save(stream, ImageFormat.Png)
                    cached = signature, Convert.ToBase64String(stream.ToArray())
                cached_artwork[index] = cached
            return index, bounds.Left, bounds.Top, cached[1]

        def refresh_controls():
            nonlocal last_presentation
            frames = []
            if controls_visible and pip.Visible and not clock_bounds.IsEmpty:
                for index, (control, (name, _, step)) in enumerate(zip(self.pip_buttons, bindings, strict=True)):
                    if control.Width <= 0 or control.Height <= 0:
                        continue
                    focus = keyboard_navigation and control.Focused
                    hovered = hovered_control == control
                    appearance = (focus, hovered, control.Enabled)
                    if name is None:
                        appearance += (timeline_state["position"], timeline_state["duration"], timeline_state["preview"])
                        draw = lambda graphics: draw_timeline(control, graphics)
                    else:
                        if name == "pause":
                            name = self.pip_play_icon
                        elif name == "pip-sound" and timeline_state["muted"]:
                            name = "pip-muted"
                        appearance += (name,)
                        draw = lambda graphics: paint_icon(control, graphics, name,
                                                           mirror=step == 10000, caption="10" if step is not None else None)
                    frames.append(render_layer(index, control.Bounds, appearance, draw))
                frames.append(render_layer(len(bindings), clock_bounds, timeline_state["label"], draw_clock))
            presentation = (pip.Location, frames) if frames else None
            if last_presentation != presentation:
                self.pip_control_input.present(frames)
                last_presentation = presentation

        def scrub_timeline(x, complete=False):
            if not timeline.Enabled:
                return
            fraction = min(1, max(0, (x - 6) / max(1, timeline.Width - 12)))
            position = round(timeline_state["duration"] * fraction)
            timeline_state["preview"] = None if complete else position
            if complete:
                timeline_state["position"] = position
                reveal_controls()
                notify("seek", position)

        timeline.MouseDown += lambda _sender, event: scrub_timeline(event.X)
        timeline.MouseMove += lambda _sender, event: scrub_timeline(event.X) if timeline_state["preview"] is not None else None
        timeline.MouseUp += lambda _sender, event: scrub_timeline(event.X, True)
        def preview_keys(control, event):
            nonlocal keyboard_navigation
            if event.KeyCode == Keys.Tab:
                keyboard_navigation = True
                reveal_controls()
            elif control == timeline and event.KeyCode in (Keys.Left, Keys.Right):
                event.IsInputKey = True
        for button in self.pip_buttons:
            button.PreviewKeyDown += preview_keys
        timeline.Enabled = rewind.Enabled = forward.Enabled = False

        def update_timeline(position, duration, seekable, muted, time_label):
            timeline_state.update(position=position, duration=duration, muted=muted, label=time_label)
            timeline.Enabled = rewind.Enabled = forward.Enabled = bool(seekable and duration)
            if timeline.AccessibleDescription != time_label:
                timeline.AccessibleDescription = time_label

        self.update_pip_timeline = update_timeline

        pip.Controls.Add(surface)
        pip.FormClosing += closing
        pip.KeyDown += keyboard
        controls.KeyDown += keyboard
        self.pip = pip
        self.pip_surface = surface
        self.pip_controls = controls

        def set_controls_visible(visible):
            nonlocal controls_visible
            if controls_visible == visible:
                return
            controls_visible = visible
            self.pip_tooltips.Active = visible
            refresh_controls()

        def reveal_controls():
            nonlocal last_activity
            last_activity = monotonic()
            set_controls_visible(True)

        def control_at(x, y):
            if not controls_visible:
                return None
            point = Point(x, y)
            return next((control for control in self.pip_buttons
                         if control.Enabled and control.Bounds.Contains(point)), None)

        def edges_at(x, y):
            inset = max(7, round(7 * pip.DeviceDpi / 96))
            width, height = pip.ClientSize.Width, pip.ClientSize.Height
            horizontal = -1 if x < inset else 1 if x >= width - inset else 0
            vertical = -1 if y < inset else 1 if y >= height - inset else 0
            return horizontal, vertical

        def cursor_at(x, y):
            horizontal, vertical = gesture[2] if moving_window else edges_at(x, y)
            if horizontal and vertical:
                return "resize-nwse" if horizontal == vertical else "resize-nesw"
            if horizontal:
                return "resize-x"
            if vertical:
                return "resize-y"
            return "move" if dragging else "hand" if control_at(x, y) else "arrow"

        gesture = None
        dragging = False
        moving_window = False
        layout_pending = False
        drag_threshold = SystemInformation.DragSize

        def finish_gesture(show_controls=False):
            nonlocal gesture, dragging, moving_window
            moved = moving_window
            gesture = None
            dragging = moving_window = False
            timeline_state["preview"] = None
            hover_timer.Interval = 30
            if moved and self.pip_active:
                position_controls()
            if show_controls and self.pip_active:
                reveal_controls()

        def gesture_input(action, x, y):
            nonlocal gesture, dragging, moving_window
            if action == "down":
                controls.Activate()
                edges = edges_at(x, y)
                button = control_at(x, y) if edges == (0, 0) else None
                leave_keyboard_navigation()
                reveal_controls()
                box = pip.Bounds
                gesture = (pip.PointToScreen(Point(x, y)), box, edges, button,
                           Screen.FromRectangle(box).WorkingArea if edges != (0, 0) else None)
                hover_timer.Interval = 16
                if button == timeline:
                    scrub_timeline(x - timeline.Left)
                return
            if gesture is None:
                return
            if action == "cancel":
                finish_gesture()
                return
            start, box, (horizontal, vertical), button, resize_area = gesture
            if button == timeline:
                scrub_timeline(x - timeline.Left, action == "up")
                if action == "up":
                    finish_gesture()
                return
            cursor = pip.PointToScreen(Point(x, y))
            dx, dy = cursor.X - start.X, cursor.Y - start.Y
            dragging |= (abs(dx) >= max(3, drag_threshold.Width // 2)
                         or abs(dy) >= max(3, drag_threshold.Height // 2))
            if dragging and button is None:
                if not moving_window:
                    moving_window = True
                    # Capture stays on the input window while the video moves independently.
                    set_controls_visible(False)
                    self.pip_control_input.sync_cursor()
                if resize_area is not None:
                    work = resize_area
                    bounds = Rectangle(*resize_pip((box.X, box.Y, box.Width, box.Height),
                                                   (work.X, work.Y, work.Width, work.Height),
                                                   self.pip_aspect, (horizontal, vertical), dx, dy))
                    if bounds != pip.Bounds:
                        pip.Bounds = bounds
                else:
                    work = Screen.FromPoint(cursor).WorkingArea
                    location = Point(max(work.Left, min(box.Left + dx, work.Right - box.Width)),
                                     max(work.Top, min(box.Top + dy, work.Bottom - box.Height)))
                    if location != pip.Location:
                        pip.Location = location
            if action == "up":
                if not dragging and not horizontal and not vertical:
                    if button is None:
                        notify("pause")
                    elif button == control_at(x, y):
                        button.PerformClick()
                finish_gesture(show_controls=True)

        self.pip_control_input = VideoOverlay(pip.Handle.ToInt64(), cursor_at=cursor_at, on_gesture=gesture_input)
        hover_timer = Timer()
        hover_timer.Interval = 30

        def update_hover(_sender, _event):
            nonlocal pointer_position, hovered_control, tooltip_at
            # Sample captured motion once per tick instead of relaying each WM_MOUSEMOVE.
            pointer = self.pip_control_input.pointer(captured=True)
            if gesture is not None and pointer:
                gesture_input("move" if pointer[2] else "up", *pointer[:2])
                if not pointer[2]:
                    self.pip_control_input.release_input()
            if moving_window:
                return
            if layout_pending:
                position_controls()
            position = (pointer[:2] if pointer and 0 <= pointer[0] < pip.ClientSize.Width
                        and 0 <= pointer[1] < pip.ClientSize.Height else None)
            if position != pointer_position:
                pointer_position = position
                if position is not None:
                    leave_keyboard_navigation()
                    reveal_controls()
                elif gesture is None and not keyboard_navigation:
                    set_controls_visible(False)
            if (gesture is None and not (pointer and pointer[2]) and not keyboard_navigation
                    and monotonic() - last_activity >= 1.0):
                set_controls_visible(False)
            hovered = control_at(*position) if position else None
            if hovered != hovered_control:
                hovered_control = hovered
                self.pip_tooltips.Hide(controls)
                tooltip_at = monotonic() + .45 if hovered is not None and hovered != timeline else None
            if tooltip_at is not None and monotonic() >= tooltip_at:
                tooltip_at = None
                x = max(4, min(hovered.Left, pip.ClientSize.Width - 126))
                y = hovered.Bottom + 4 if hovered.Top < 40 else hovered.Top - 24
                self.pip_tooltips.Show(hovered.AccessibleName, controls, x, y, 550)
            refresh_controls()
            self.pip_control_input.sync_cursor()

        def toggle_hover_timer(_sender, _event):
            nonlocal pointer_position, keyboard_navigation
            if pip.Visible:
                reveal_controls()
                hover_timer.Start()
            else:
                hover_timer.Stop()
                gesture_input("cancel", 0, 0)
                pointer_position = None
                keyboard_navigation = False
                set_controls_visible(False)

        def leave_keyboard_navigation(*_):
            nonlocal keyboard_navigation
            keyboard_navigation = False

        hover_timer.Tick += update_hover
        controls.Deactivate += leave_keyboard_navigation
        pip.VisibleChanged += toggle_hover_timer
        pip.Disposed += lambda _sender, _event: hover_timer.Dispose()

        def dispose_fonts(_sender, _event):
            small_font.Dispose()
            clock_font.Dispose()

        controls.Disposed += dispose_fonts

        def position_controls(*_):
            nonlocal clock_bounds, layout_pending
            layout_pending = False
            controls.ClientSize = pip.ClientSize
            width, height = pip.ClientSize.Width, pip.ClientSize.Height
            play, restore, close = self.pip_buttons[:3]
            inset = max(9, round(8 * pip.DeviceDpi / 96))
            top_size = 28 if height < 170 else 34
            play_size = 36 if height < 170 else 46
            skip_size = 30 if height < 170 else 34
            gap = 6
            center_x = width // 2
            center_y = height // 2
            play_left = center_x - play_size // 2
            play.SetBounds(play_left, center_y - play_size // 2, play_size, play_size)
            rewind.SetBounds(play_left - gap - skip_size, center_y - skip_size // 2, skip_size, skip_size)
            forward.SetBounds(play_left + play_size + gap, center_y - skip_size // 2, skip_size, skip_size)
            close.SetBounds(width - inset - top_size, inset, top_size, top_size)
            restore.SetBounds(close.Left - gap - top_size, inset, top_size, top_size)
            audio.SetBounds(inset, height - inset - 26, 26, 26)
            clock_width = 75 if width < 265 else 90
            clock_bounds = Rectangle(width - inset - clock_width, audio.Top, clock_width, audio.Height)
            timeline.SetBounds(audio.Right + 3, audio.Top, max(1, clock_bounds.Left - audio.Right - 6), audio.Height)
            if not pip.Visible:
                return
            controls.Location = pip.PointToScreen(Point(0, 0))
            self.pip_control_input.place_input((0, 0, pip.ClientSize.Width, pip.ClientSize.Height))
            controls.BringToFront()
            refresh_controls()

        self.position_pip_controls = position_controls

        def queue_position_controls(*_):
            nonlocal layout_pending
            layout_pending = True

        def fit_aspect(aspect):
            if moving_window:
                return
            area = Screen.FromRectangle(pip.Bounds).WorkingArea
            preferred = min(416, round(300 * aspect)) if self.pip_aspect != aspect else pip.Width
            width, height = pip_size(aspect, preferred, area.Width, area.Height)
            self.pip_aspect = aspect
            pip.Bounds = Rectangle(max(area.Left, min(pip.Right - width, area.Right - width)),
                                   max(area.Top, min(pip.Bottom - height, area.Bottom - height)), width, height)

        self.fit_pip_aspect = fit_aspect
        pip.LocationChanged += queue_position_controls
        pip.ClientSizeChanged += queue_position_controls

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
        window.expose(self.restore, self.connect, self.catalog, self.catalog_item, self.details, self.favorite,
                      self.set_language, self.guide, self.guide_overview, self.home_guide, self.play, self.open_file, self.open_link, self.stop,
                      self.status, self.pause, self.seek, self.set_volume, self.tracks, self.set_track, self.retry_playback,
                      self.set_playback_preferences, self.open_subtitle, self.adjust_track_delay,
                      self.fullscreen, self.set_vod_fullscreen, self.set_vod_pip, self.update_pip_playback, self.place_video,
                      self.video_pointer, self.present_video_overlay, self.highlight_accent, self.refresh_home_catalogs,
                      self.home_trending, self.mark_watched, self.mark_episode_watched, self.mark_season_watched,
                      self.set_auto_watched, self.search_cast,
                      self.refresh_series_updates, self.watch_queue, self.change_queue, self.organize_queue,
                      self.metadata_settings, self.open_letterboxd, self.episode_artwork, self.portraits)
        window.expose(self.sources, self.use_saved_source, self.add_playlist_url, self.add_playlist_file,
                      self.reload_source, self.rename_source, self.forget_source, self.set_live_format,
                      self.installed_version, self.check_update, self.update_status, self.install_update, self.open_update)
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
            self.playback_network.shutdown(wait=False, cancel_futures=True)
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
