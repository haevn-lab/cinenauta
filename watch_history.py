"""Private, per-account favorites, viewing queue and playback history."""
from contextlib import closing
from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import time

from player import State


def account_key(client):
    return sha256(f"{client.server}\0{client.username}".encode()).hexdigest()


def timecode(milliseconds):
    seconds = max(0, milliseconds // 1000)
    hours, remainder = divmod(seconds, 3600)
    minutes, seconds = divmod(remainder, 60)
    return f"{hours}:{minutes:02}:{seconds:02}" if hours else f"{minutes:02}:{seconds:02}"


@dataclass(frozen=True)
class Position:
    time: int
    length: int
    watched_at: int

    @property
    def resume(self):
        return self.time if not self.length or self.time < self.length else 0

    @property
    def fraction(self):
        return min(1, self.time / self.length) if self.length else 0


class WatchHistory:
    def __init__(self, path=None):
        self.path = path or Path(os.environ["LOCALAPPDATA"]) / "Player IPTV" / "catalog.sqlite3"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as database, database:
            database.executescript("""
                CREATE TABLE IF NOT EXISTS favorites (
                    account TEXT, section TEXT, title TEXT,
                    PRIMARY KEY (account, section, title)
                );
                CREATE TABLE IF NOT EXISTS progress (
                    account TEXT, section TEXT, title TEXT, media TEXT,
                    position INTEGER, duration INTEGER, watched_at INTEGER,
                    PRIMARY KEY (account, section, media)
                );
                CREATE TABLE IF NOT EXISTS watched_titles (
                    account TEXT, section TEXT, title TEXT, added INTEGER NOT NULL,
                    PRIMARY KEY (account, section, title)
                );
                CREATE TABLE IF NOT EXISTS watched_series (
                    account TEXT, title TEXT, episodes TEXT NOT NULL, checked_version INTEGER NOT NULL,
                    has_new INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY (account, title)
                );
                CREATE TABLE IF NOT EXISTS watch_folders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, account TEXT NOT NULL,
                    name TEXT NOT NULL COLLATE NOCASE, UNIQUE(account, name)
                );
                CREATE TABLE IF NOT EXISTS watch_queue (
                    account TEXT, section TEXT, title TEXT, name TEXT NOT NULL, position INTEGER NOT NULL,
                    PRIMARY KEY (account, section, title)
                );
                CREATE TABLE IF NOT EXISTS catalog_cache (
                    account TEXT NOT NULL, section TEXT NOT NULL, saved INTEGER NOT NULL, entries TEXT NOT NULL,
                    PRIMARY KEY (account, section)
                );
                CREATE INDEX IF NOT EXISTS progress_watch_order ON progress (account, section, watched_at DESC);
            """)
            database.execute("BEGIN IMMEDIATE")
            folder_columns = {row[1] for row in database.execute("PRAGMA table_info(watch_folders)")}
            if "icon" not in folder_columns:
                database.execute("ALTER TABLE watch_folders ADD COLUMN icon TEXT NOT NULL DEFAULT 'folder'")
            if "color" not in folder_columns:
                database.execute("ALTER TABLE watch_folders ADD COLUMN color TEXT NOT NULL DEFAULT 'default'")
            columns = {row[1] for row in database.execute("PRAGMA table_info(watch_queue)")}
            if "folder" not in columns:
                database.execute("ALTER TABLE watch_queue ADD COLUMN folder INTEGER")
            database.execute("""
                INSERT OR IGNORE INTO watch_queue (account, section, title, name, position)
                SELECT f.account, f.section, f.title, '', COALESCE((
                    SELECT MAX(q.position) FROM watch_queue q WHERE q.account=f.account
                ), 0) + ROW_NUMBER() OVER (PARTITION BY f.account ORDER BY f.section, f.title)
                FROM favorites f WHERE f.section IN ('Filmes', 'Séries')
            """)
            database.execute("DELETE FROM favorites WHERE section IN ('Filmes', 'Séries')")

    def connect(self):
        return sqlite3.connect(self.path, timeout=1)

    def cached_catalogs(self, account):
        with closing(self.connect()) as database:
            return {section: json.loads(entries) for section, entries in database.execute(
                "SELECT section, entries FROM catalog_cache WHERE account=? AND saved>=?",
                (account, int(time.time()) - 30*86400))}

    def save_catalog(self, account, section, entries):
        snapshot = json.dumps(entries, ensure_ascii=False, separators=(",", ":"))
        if len(snapshot.encode("utf-8")) > 16*1024*1024:
            return
        with closing(self.connect()) as database, database:
            database.execute("INSERT OR REPLACE INTO catalog_cache VALUES (?, ?, ?, ?)",
                             (account, section, int(time.time()), snapshot))
            database.execute("DELETE FROM catalog_cache WHERE saved<?", (int(time.time()) - 30*86400,))

    def forget_catalog(self, account):
        with closing(self.connect()) as database, database:
            database.execute("DELETE FROM catalog_cache WHERE account=?", (account,))

    def snapshot(self, account, section):
        with closing(self.connect()) as database:
            saved_table = "watch_queue" if section in ("Filmes", "Séries") else "favorites"
            favorites = {row[0] for row in database.execute(
                f"SELECT title FROM {saved_table} WHERE account=? AND section=?", (account, section))}
            rows = database.execute(
                "SELECT title, media, position, duration, watched_at FROM progress "
                "WHERE account=? AND section=? ORDER BY watched_at DESC", (account, section))
            progress = {}
            for title, media, position, duration, watched_at in rows:
                progress.setdefault(title, {})[media] = Position(position, duration, watched_at)
        return favorites, progress

    def favorite(self, account, section, title, enabled, name=""):
        if section in ("Filmes", "Séries"):
            self.change_queue(account, section, title, "add" if enabled else "remove", name)
            return
        with closing(self.connect()) as database, database:
            if enabled:
                database.execute("INSERT OR IGNORE INTO favorites VALUES (?, ?, ?)", (account, section, title))
            else:
                database.execute("DELETE FROM favorites WHERE account=? AND section=? AND title=?",
                                 (account, section, title))

    def watched_titles(self, account, section):
        with closing(self.connect()) as database, database:
            return dict(database.execute("SELECT title, added FROM watched_titles WHERE account=? AND section=?",
                                         (account, section)))

    @staticmethod
    def _queue_rows(database, account):
        return [{"section": section, "id": title, "name": name, "position": position, "folder": folder}
                for section, title, name, position, folder in database.execute(
                    """SELECT section, title, name, position, folder FROM watch_queue
                    WHERE account=? ORDER BY position, section, title""",
                    (account,))]

    def watch_queue(self, account):
        with closing(self.connect()) as database:
            return self._queue_rows(database, account)

    def change_queue(self, account, section, title, action, name=""):
        with closing(self.connect()) as database, database:
            database.execute("BEGIN IMMEDIATE")
            if action == "add":
                database.execute("""INSERT OR IGNORE INTO watch_queue (account, section, title, name, position)
                    SELECT ?, ?, ?, ?, COALESCE(MAX(position), 0) + 1 FROM watch_queue WHERE account=?""",
                    (account, section, title, name, account))
            elif action == "remove":
                database.execute("DELETE FROM watch_queue WHERE account=? AND section=? AND title=?",
                                 (account, section, title))
            else:
                rows = self._queue_rows(database, account)
                at = next((index for index, row in enumerate(rows)
                           if row["section"] == section and row["id"] == title), None)
                step = -1 if action == "up" else 1
                if at is not None and 0 <= at + step < len(rows):
                    other = rows[at + step]
                    database.executemany("UPDATE watch_queue SET position=? WHERE account=? AND section=? AND title=?", (
                        (other["position"], account, section, title),
                        (rows[at]["position"], account, other["section"], other["id"]),
                    ))
            return self._queue_rows(database, account)

    @staticmethod
    def _folder_rows(database, account):
        return [{"id": folder_id, "name": name, "icon": icon, "color": color}
                for folder_id, name, icon, color in database.execute(
                    "SELECT id, name, icon, color FROM watch_folders WHERE account=? ORDER BY id", (account,))]

    def queue_contents(self, account):
        with closing(self.connect()) as database, database:
            return {"items": self._queue_rows(database, account), "folders": self._folder_rows(database, account)}

    def organize_queue(self, account, action, data):
        with closing(self.connect()) as database, database:
            database.execute("BEGIN IMMEDIATE")
            if action in ("create", "rename"):
                name = data.get("name")
                if not isinstance(name, str) or not 1 <= len(name.strip()) <= 60:
                    raise ValueError("Digite um nome de até 60 caracteres para a pasta.")
                icon = data.get("icon", "folder")
                color = data.get("color", "default")
                if icon not in ("folder", "clapperboard", "star", "tv-minimal", "library-big",
                                "skull", "home", "smile", "heart", "masks", "bolt", "rocket", "ghost",
                                "music", "mountain", "sparkles", "paw", "magnifier") or color not in (
                        "default", "cyan", "purple", "rose", "amber", "green"):
                    raise ValueError("Ícone ou cor inválidos.")
                if action == "create":
                    changed = database.execute(
                        "INSERT OR IGNORE INTO watch_folders (account, name, icon, color) VALUES (?, ?, ?, ?)",
                        (account, name.strip(), icon, color))
                else:
                    folder = data.get("folder")
                    if type(folder) is not int or not database.execute(
                            "SELECT 1 FROM watch_folders WHERE account=? AND id=?", (account, folder)).fetchone():
                        raise ValueError("Pasta indisponível.")
                    changed = database.execute(
                        "UPDATE OR IGNORE watch_folders SET name=?, icon=?, color=? WHERE account=? AND id=?",
                        (name.strip(), icon, color, account, folder))
                if not changed.rowcount:
                    raise ValueError("Já existe uma pasta com esse nome.")
            elif action == "delete":
                folder = data.get("folder")
                if type(folder) is not int or not database.execute(
                        "SELECT 1 FROM watch_folders WHERE account=? AND id=?", (account, folder)).fetchone():
                    raise ValueError("Pasta indisponível.")
                database.execute("UPDATE watch_queue SET folder=NULL WHERE account=? AND folder=?", (account, folder))
                database.execute("DELETE FROM watch_folders WHERE account=? AND id=?", (account, folder))
            elif action in ("remove_titles", "folder"):
                titles = data.get("titles")
                if titles is None and action == "folder":
                    titles = [[data.get("section"), data.get("id")]]
                if not isinstance(titles, list) or not titles or any(
                        not isinstance(key, list) or len(key) != 2 or
                        any(not isinstance(part, str) for part in key) for key in titles):
                    raise ValueError("Selecione os títulos que deseja organizar.")
                if action == "remove_titles":
                    database.executemany("DELETE FROM watch_queue WHERE account=? AND section=? AND title=?",
                                         ((account, section, title) for section, title in titles))
                else:
                    folder = data.get("folder")
                    if folder is not None and (type(folder) is not int or not database.execute(
                            "SELECT 1 FROM watch_folders WHERE account=? AND id=?", (account, folder)).fetchone()):
                        raise ValueError("Pasta indisponível.")
                    available = {(section, title) for section, title in database.execute(
                        "SELECT section, title FROM watch_queue WHERE account=?", (account,))}
                    if any(tuple(key) not in available for key in titles):
                        raise ValueError("Um dos títulos saiu da lista.")
                    database.executemany("UPDATE watch_queue SET folder=? WHERE account=? AND section=? AND title=?",
                                         ((folder, account, section, title) for section, title in titles))
            elif action == "move":
                rows = self._queue_rows(database, account)
                keys = [(row["section"], row["id"]) for row in rows]
                source = (data.get("section"), data.get("id"))
                if source not in keys:
                    raise ValueError("Este título saiu da lista.")
                target = (data.get("targetSection"), data.get("targetId"))
                if target not in keys or source == target or type(data.get("after")) is not bool:
                    raise ValueError("Destino indisponível.")
                keys.remove(source)
                keys.insert(keys.index(target) + int(data["after"]), source)
                database.executemany("UPDATE watch_queue SET position=? WHERE account=? AND section=? AND title=?",
                                     ((index, account, *key) for index, key in enumerate(keys, 1)))
            else:
                raise ValueError("Operação de lista inválida.")
            return {"items": self._queue_rows(database, account), "folders": self._folder_rows(database, account)}

    def mark_watched(self, account, section, title, enabled, added=0, episodes=()):
        with closing(self.connect()) as database, database:
            if enabled:
                self._record_watched(database, account, section, title, added, episodes)
            else:
                database.execute("DELETE FROM watched_titles WHERE account=? AND section=? AND title=?",
                                 (account, section, title))
                if section == "Séries":
                    database.execute("DELETE FROM watched_series WHERE account=? AND title=?", (account, title))

    @staticmethod
    def _record_watched(database, account, section, title, added, episodes):
        database.execute("INSERT OR REPLACE INTO watched_titles VALUES (?, ?, ?, ?)",
                         (account, section, title, added))
        if section == "Séries":
            database.execute("INSERT OR REPLACE INTO watched_series VALUES (?, ?, ?, ?, 0)",
                             (account, title, json.dumps(sorted(set(episodes))), added))

    def mark_season_watched(self, account, title, selected, episode_ids, added):
        with closing(self.connect()) as database, database:
            database.execute("BEGIN IMMEDIATE")
            positions = {media: (position, length) for media, position, length in database.execute(
                "SELECT media, position, duration FROM progress WHERE account=? AND section='Séries' AND title=?",
                (account, title))}
            completed = {media for media, (position, length) in positions.items() if length and position >= length}
            rows = []
            for media, duration in selected:
                if media not in completed:
                    length = positions.get(media, (0, 0))[1] or duration or 1
                    rows.append((account, title, media, length, length))
                    completed.add(media)
            # A manual batch should preserve the order of actual playback in the history.
            database.executemany("""
                INSERT INTO progress VALUES (?, 'Séries', ?, ?, ?, ?, 0)
                ON CONFLICT(account, section, media) DO UPDATE SET
                    title=excluded.title, position=excluded.position, duration=excluded.duration
            """, rows)
            if completed.issuperset(episode_ids):
                self._record_watched(database, account, "Séries", title, added, episode_ids)

    def series_baselines(self, account):
        with closing(self.connect()) as database, database:
            return {title: (serialized, version, bool(updates)) for title, serialized, version, updates in database.execute(
                "SELECT title, episodes, checked_version, has_new FROM watched_series WHERE account=?", (account,))}

    def record_series_updates(self, account, title, baseline, version, episode_ids):
        with closing(self.connect()) as database, database:
            database.execute("""UPDATE watched_series SET checked_version=?, has_new=?
                WHERE account=? AND title=? AND episodes=?""",
                (version, bool(set(episode_ids).difference(json.loads(baseline))), account, title, baseline))

    def mark_episode_watched(self, account, title, media, duration, enabled):
        if enabled:
            _, positions = self.snapshot(account, "Séries")
            previous = positions.get(title, {}).get(media)
            length = (previous.length if previous else 0) or duration or 1
            self.save(account, "Séries", title, media, length, length)
        else:
            with closing(self.connect()) as database, database:
                database.execute("DELETE FROM progress WHERE account=? AND section='Séries' AND title=? AND media=?",
                                 (account, title, media))
                database.execute("DELETE FROM watched_titles WHERE account=? AND section='Séries' AND title=?",
                                 (account, title))
                database.execute("DELETE FROM watched_series WHERE account=? AND title=?", (account, title))

    def save(self, account, section, title, media, position, duration):
        with closing(self.connect()) as database, database:
            database.execute("""
                INSERT INTO progress VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(account, section, media) DO UPDATE SET
                    title=excluded.title, position=excluded.position,
                    duration=excluded.duration, watched_at=excluded.watched_at
            """, (account, section, title, media, position, duration, time.time_ns()))


@dataclass
class WatchSession:
    account: str
    section: str
    title: str
    media: str
    resume: int = 0
    position: int = 0
    duration: int = 0
    saved_position: int = 0
    seek_sent_at: float = 0
    resume_attempts: int = 0

    completed: bool = False
    credits_start: int = -1
    seek_quiet_until: float = 0

    def at_credits(self, movie_minutes=None):
        if self.duration <= 0 or time.monotonic() < self.seek_quiet_until:
            return False
        if self.credits_start > 0:
            return self.position >= self.credits_start
        if self.section == "Filmes" and movie_minutes is not None:
            allowance = min(movie_minutes * 60000, self.duration // 4)
        else:
            limit = 600000 if self.section == "Filmes" else 90000
            allowance = min(limit, self.duration // 20)
        threshold = self.duration - allowance
        return self.position >= threshold

    def sample(self, player, state):
        if state not in (State.PLAYING, State.PAUSED):
            return
        handle = player.handle
        duration = player.media_player_get_length(handle)
        if duration > 0:
            self.duration = duration
            if self.credits_start < 0 and state == State.PLAYING:
                self.credits_start = player.credits_start(duration)
        now = time.monotonic()
        if self.resume and state == State.PLAYING and self.resume_attempts < 2 and now - self.seek_sent_at >= 2:
            if player.media_player_is_seekable(handle):
                player.media_player_set_time(handle, self.resume)
                self.seek_sent_at = now
                self.resume_attempts += 1
        position = player.media_player_get_time(handle)
        if self.resume:
            if position < self.resume - 1500:
                return
            self.resume = 0
        if position >= 0:
            self.position = position
