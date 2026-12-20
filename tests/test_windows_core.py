import gzip
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import time
import unittest
from unittest.mock import patch

import cinenauta
from m3u import M3U
from player import State
import tmdb_catalog
from watch_history import WatchHistory, WatchSession, account_key
from xtream import Channel, Xtream
from xtream_profile import XtreamProfile


class FakePlayer:
    handle = 1

    def __init__(self):
        self.opened = []
        self.state = State.ERROR
        self.pauses = 0
        self.pause_requests = []

    def open(self, location, local):
        self.opened.append((location, local))

    def media_player_stop(self, handle):
        pass

    def media_player_pause(self, handle):
        self.pauses += 1

    def media_player_set_pause(self, handle, paused):
        self.pause_requests.append(paused)

    def media_player_get_state(self, handle):
        return self.state

    def audio_set_volume(self, handle, volume):
        return 0


class PipGeometryTests(unittest.TestCase):
    def test_resize_preserves_video_aspect_and_opposite_corner(self):
        work = (0, 0, 1920, 1040)
        for width, height in ((416, 234), (180, 320), (500, 210), (320, 240)):
            aspect = width / height
            box = (400, 370, width, height)
            for edges, motion in (((1, 0), (240, 0)), ((0, -1), (0, -200)), ((-1, -1), (-330, -280))):
                with self.subTest(aspect=aspect, edges=edges):
                    x, y, w, h = cinenauta.resize_pip(box, work, aspect, edges, *motion)
                    self.assertLessEqual(abs(h - w / aspect), 1)
                    self.assertGreater(w, width)
                    self.assertGreater(h, height)
                    self.assertTrue(0 <= x < x + w <= 1920 and 0 <= y < y + h <= 1040)
                    if edges[0] < 0:
                        self.assertEqual(x + w, box[0] + width)
                    if edges[1] < 0:
                        self.assertEqual(y + h, box[1] + height)


class WindowsCoreTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.history = WatchHistory(self.directory / "history.sqlite3")
        self.desktop = cinenauta.Desktop(XtreamProfile(self.directory / "xtream.dpapi"), self.history)
        self.addCleanup(self.desktop.playback_network.shutdown, cancel_futures=True)
        self.addCleanup(self.desktop.worker.shutdown, cancel_futures=True)

    def test_pause_requests_cannot_affect_a_replaced_video(self):
        desktop = self.desktop
        desktop.player = FakePlayer()
        desktop.revision = 3
        desktop.playback = {"state": "playing", "revision": 3}
        self.assertFalse(desktop.pause(True, 2))
        self.assertTrue(desktop.pause(True, 3))
        self.assertTrue(desktop.pause(False, 3))
        self.assertEqual(desktop.player.pause_requests, [1, 0])

    def test_live_fallback_then_limited_reconnect(self):
        player = FakePlayer()
        self.desktop.player = player
        client = Xtream("https://example.org", "person", "secret")
        channel = Channel("Channel", "News", "1")
        self.desktop._start(0, client, channel, None, None, False)
        self.assertTrue(player.opened[-1][0].endswith(".m3u8"))
        self.desktop.status()
        self.assertTrue(player.opened[-1][0].endswith(".ts"))
        for interval in (1, 2):
            self.assertEqual(self.desktop.status()["state"], "reconnecting")
            self.assertEqual(self.desktop.reconnections, interval)
            self.desktop.reconnect_at = time.monotonic() - 1
            self.assertEqual(self.desktop.status()["state"], "loading")
        self.assertEqual(self.desktop.status()["state"], "error")
        self.assertEqual(len(player.opened), 4)

    def test_network_resolution_does_not_hold_controls_or_open_stale_media(self):
        player = FakePlayer()
        self.desktop.player = player
        client = Xtream("https://example.org", "person", "secret")
        release = Event()
        started = Event()

        def resolve(location):
            started.set()
            release.wait(3)
            return "https://example.org/old"

        client.resolve_on_demand_url = resolve
        watch = WatchSession("account", "Filmes", "title", "media")
        self.desktop._new_reproduction(client, None, "https://example.org/start", watch, False)
        try:
            self.assertTrue(started.wait(1))
            self.desktop.pause()
            self.desktop.worker.submit(lambda: None).result(timeout=1)
            self.assertEqual(player.pauses, 1)
            self.desktop._new_reproduction(None, None, "replacement.mp4", None, True)
            self.desktop.worker.submit(lambda: None).result(timeout=1)
            self.assertEqual(player.opened, [("replacement.mp4", True)])
        finally:
            release.set()

    def test_configurable_credits_and_seek_grace_period(self):
        movie = WatchSession("account", "Filmes", "title", "media", position=6_660_000, duration=7_200_000)
        self.assertFalse(movie.at_credits())
        self.assertTrue(movie.at_credits(10))
        self.assertFalse(movie.at_credits(5))
        movie.credits_start = 6_500_000
        self.assertTrue(movie.at_credits(0))
        movie.seek_quiet_until = time.monotonic() + 3
        self.assertFalse(movie.at_credits(10))

    def test_cached_source_restores_without_network_and_omits_private_art(self):
        client = Xtream("https://example.org", "person", "secret")
        account = account_key(client)
        self.desktop._write_source({"id": account, "kind": "xtream", "name": "Test",
                                    "server": client.server, "username": client.username, "password": client.password})
        channels = {"1": Channel("One", "TV", "1", "https://example.org/person/secret/logo.png"),
                    "2": Channel("Two", "TV", "2", "https://example.org/static/logo.png")}
        self.desktop._cache_catalog(client, account, "TV ao vivo", channels)
        with patch.object(Xtream, "preferred_output", side_effect=AssertionError("unexpected network")):
            restored = self.desktop.restore()
        self.assertEqual(restored["cachedSections"], ["TV ao vivo"])
        self.assertEqual(self.desktop.catalog("TV ao vivo")["items"][0]["cover"], "")
        self.assertEqual(self.desktop.catalog("TV ao vivo")["items"][1]["cover"], channels["2"].cover)
        self.desktop.forget_source(account)
        self.assertEqual(self.history.cached_catalogs(account), {})

    def test_xmltv_gzip_maps_tvg_id_and_keeps_schedule_after_network_failure(self):
        now = int(time.time())
        stamp = lambda offset: time.strftime("%Y%m%d%H%M%S +0000", time.gmtime(now + offset))
        playlist = self.directory / "sample.m3u"
        playlist.write_text('#EXTM3U x-tvg-url="https://example.org/guide.xml.gz"\n'
                            '#EXTINF:-1 tvg-id="news",Test\nhttps://example.org/live.m3u8\n', encoding="utf-8")
        source = M3U("file", str(playlist))
        source.load()
        data = gzip.compress(f'<tv><channel id="news"/><programme channel="news" start="{stamp(-60)}" '
                             f'stop="{stamp(60)}"><title>News</title></programme></tv>'.encode())
        identifier = source.live_catalog()[0][0].stream_id
        with patch("m3u.urlopen", return_value=io.BytesIO(data)):
            self.assertEqual(source.guide_programs(identifier, 2)[0]["title"], "News")
        source.guide_until = 0
        with patch("m3u.urlopen", side_effect=OSError):
            self.assertTrue(source.guide_programs(identifier, 2))

    def test_saved_remote_playlist_restores_its_encrypted_snapshot_offline(self):
        location = "https://example.org/list.m3u"
        playlist = b"#EXTM3U\n#EXTINF:-1,Test\nhttps://example.org/secret/live.m3u8\n"
        class Response(io.BytesIO):
            url = location
        with patch("m3u.urlopen", return_value=Response(playlist)):
            first = self.desktop.add_playlist_url(location, True, "Test")
        self.assertTrue(first["connected"])
        cache = self.desktop.source_profiles.playlist_cache_path(first["profile"])
        self.assertNotIn(b"secret", cache.read_bytes())
        with patch("m3u.urlopen", side_effect=AssertionError("unexpected network")):
            restored = self.desktop.restore()
        self.assertIn("TV ao vivo", restored["cachedSections"])
        self.assertEqual(self.desktop.catalog("TV ao vivo")["items"][0]["name"], "Test")
        self.desktop.forget_source(first["profile"])
        self.assertFalse(cache.exists())

    def test_tmdb_retains_last_valid_snapshot_offline(self):
        cache = self.directory / "Player IPTV" / "metadata" / tmdb_catalog.CATALOG_NAME
        cache.parent.mkdir(parents=True)
        previous = {"version": 1, "movie": {"1": {}}, "tv": {}, "trending": {}}
        cache.write_text(json.dumps(previous), encoding="utf-8")
        os.utime(cache, (1, 1))
        with patch.dict(os.environ, {"LOCALAPPDATA": str(self.directory)}), patch.multiple(
            tmdb_catalog, ROOT=self.directory, _snapshot=None, _retry_after=0
        ), patch("tmdb_catalog.urlopen", side_effect=OSError):
            self.assertEqual(tmdb_catalog.catalog(), previous)


if __name__ == "__main__":
    unittest.main()
