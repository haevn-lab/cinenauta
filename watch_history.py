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
                CREATE TABLE IF NOT EXISTS watch_queue (
                    account TEXT, section TEXT, title TEXT, name TEXT NOT NULL, position INTEGER NOT NULL,
                    PRIMARY KEY (account, section, title)
                );
            """)

    def connect(self):
        return sqlite3.connect(self.path, timeout=1)

    def snapshot(self, account, section):
        with closing(self.connect()) as database:
            favorites = {row[0] for row in database.execute(
                "SELECT title FROM favorites WHERE account=? AND section=?", (account, section))}
            rows = database.execute(
                "SELECT title, media, position, duration, watched_at FROM progress "
                "WHERE account=? AND section=? ORDER BY watched_at DESC", (account, section))
            progress = {}
            for title, media, position, duration, watched_at in rows:
                progress.setdefault(title, {})[media] = Position(position, duration, watched_at)
        return favorites, progress

    def favorite(self, account, section, title, enabled):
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
        return [{"section": section, "id": title, "name": name, "position": position}
                for section, title, name, position in database.execute(
                    "SELECT section, title, name, position FROM watch_queue WHERE account=? ORDER BY position",
                    (account,))]

    def watch_queue(self, account):
        with closing(self.connect()) as database:
            return self._queue_rows(database, account)

    def change_queue(self, account, section, title, action, name=""):
        with closing(self.connect()) as database, database:
            database.execute("BEGIN IMMEDIATE")
            if action == "add":
                database.execute("""INSERT OR IGNORE INTO watch_queue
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

    def mark_watched(self, account, section, title, enabled, added=0, episodes=()):
        with closing(self.connect()) as database, database:
            if enabled:
                database.execute("INSERT OR REPLACE INTO watched_titles VALUES (?, ?, ?, ?)",
                                 (account, section, title, added))
                if section == "Séries":
                    database.execute("INSERT OR REPLACE INTO watched_series VALUES (?, ?, ?, ?, 0)",
                                     (account, title, json.dumps(sorted(set(episodes))), added))
            else:
                database.execute("DELETE FROM watched_titles WHERE account=? AND section=? AND title=?",
                                 (account, section, title))
                if section == "Séries":
                    database.execute("DELETE FROM watched_series WHERE account=? AND title=?", (account, title))

    def series_baselines(self, account):
        with closing(self.connect()) as database, database:
            return {title: (serialized, version, bool(updates)) for title, serialized, version, updates in database.execute(
                "SELECT title, episodes, checked_version, has_new FROM watched_series WHERE account=?", (account,))}

    def record_series_updates(self, account, title, baseline, version, episode_ids):
        with closing(self.connect()) as database, database:
            database.execute("""UPDATE watched_series SET checked_version=?, has_new=?
                WHERE account=? AND title=? AND episodes=?""",
                (version, bool(set(episode_ids).difference(json.loads(baseline))), account, title, baseline))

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

    def sample(self, player, state):
        if state not in (State.PLAYING, State.PAUSED):
            return
        handle = player.handle
        duration = player.media_player_get_length(handle)
        if duration > 0:
            self.duration = duration
        now = time.monotonic()
        if self.resume and state == State.PLAYING and now - self.seek_sent_at >= 2:
            if player.media_player_is_seekable(handle):
                player.media_player_set_time(handle, self.resume)
                self.seek_sent_at = now
        position = player.media_player_get_time(handle)
        if self.resume:
            if position < self.resume - 1500:
                return
            self.resume = 0
        if position >= 0:
            self.position = position
