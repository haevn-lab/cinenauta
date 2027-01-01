"""Small Windows binding for the LibVLC 3 functions used by the prototype."""
import ctypes as c
from enum import IntEnum
import os
from pathlib import Path


class State(IntEnum):
    BUFFERING = 2
    PLAYING = 3
    PAUSED = 4
    ENDED = 6
    ERROR = 7


class MediaOpenError(RuntimeError):
    pass


class Track(c.Structure):
    pass


Track._fields_ = [("id", c.c_int), ("name", c.c_char_p), ("next", c.POINTER(Track))]


class Chapter(c.Structure):
    _fields_ = [("offset", c.c_int64), ("duration", c.c_int64), ("name", c.c_char_p)]


class VideoTrack(c.Structure):
    _fields_ = [(name, c.c_uint) for name in
                ("height", "width", "sar_num", "sar_den", "frame_rate_num", "frame_rate_den", "orientation")]


class MediaTrack(c.Structure):
    _fields_ = [("codec", c.c_uint32), ("original_codec", c.c_uint32), ("id", c.c_int), ("type", c.c_int),
                ("profile", c.c_int), ("level", c.c_int), ("video", c.POINTER(VideoTrack))]


class Player:
    def __init__(self, hwnd):
        candidates = [os.environ.get("IPTV_VLC_DIR"), str(Path(__file__).parent / "runtime" / "vlc")]
        for variable in ("ProgramFiles", "ProgramFiles(x86)"):
            if os.environ.get(variable):
                candidates.append(str(Path(os.environ[variable]) / "VideoLAN" / "VLC"))
        self.library = None
        for candidate in filter(None, candidates):
            directory = Path(candidate).resolve()
            if not (directory / "libvlc.dll").is_file():
                continue
            try:
                with os.add_dll_directory(str(directory)):
                    self.library = c.CDLL(str(directory / "libvlc.dll"))
            except OSError:
                continue
            break
        if self.library is None:
            raise RuntimeError("Instale o VLC 3 de 64 bits para reproduzir vídeos.")
        ptr, integer, string = c.c_void_p, c.c_int, c.c_char_p
        tracks = c.POINTER(Track)
        chapters = c.POINTER(c.POINTER(Chapter))
        media_tracks = c.POINTER(c.POINTER(MediaTrack))
        signatures = {
            "media_player_get_full_chapter_descriptions": (integer, ptr, integer, c.POINTER(chapters)),
            "chapter_descriptions_release": (None, chapters, c.c_uint),
            "new": (ptr, integer, c.POINTER(string)),
            "release": (None, ptr),
            "media_player_new": (ptr, ptr),
            "media_player_release": (None, ptr),
            "media_player_set_hwnd": (None, ptr, ptr),
            "media_new_path": (ptr, ptr, string),
            "media_new_location": (ptr, ptr, string),
            "media_release": (None, ptr),
            "media_player_set_media": (None, ptr, ptr),
            "media_player_get_media": (ptr, ptr),
            "media_tracks_get": (c.c_uint, ptr, c.POINTER(media_tracks)),
            "media_tracks_release": (None, media_tracks, c.c_uint),
            "media_player_play": (integer, ptr),
            "media_add_option": (None, ptr, string),
            "media_player_pause": (None, ptr),
            "media_player_set_pause": (None, ptr, integer),
            "media_player_stop": (None, ptr),
            "media_player_get_state": (integer, ptr),
            "media_player_get_time": (c.c_int64, ptr),
            "media_player_get_length": (c.c_int64, ptr),
            "media_player_set_time": (None, ptr, c.c_int64),
            "media_player_is_seekable": (integer, ptr),
            "audio_set_volume": (integer, ptr, integer),
            "video_set_mouse_input": (None, ptr, c.c_uint),
            "video_set_key_input": (None, ptr, c.c_uint),
            "video_get_track": (integer, ptr),
            "audio_get_track_description": (tracks, ptr),
            "audio_get_track": (integer, ptr),
            "audio_set_track": (integer, ptr, integer),
            "audio_get_delay": (c.c_int64, ptr),
            "audio_set_delay": (integer, ptr, c.c_int64),
            "video_get_spu_description": (tracks, ptr),
            "video_get_spu": (integer, ptr),
            "video_set_spu": (integer, ptr, integer),
            "video_get_spu_delay": (c.c_int64, ptr),
            "video_set_spu_delay": (integer, ptr, c.c_int64),
            "media_player_add_slave": (integer, ptr, integer, string, c.c_bool),
            "track_description_list_release": (None, tracks),
        }
        for name, (result, *arguments) in signatures.items():
            function = getattr(self.library, f"libvlc_{name}")
            function.restype = result
            function.argtypes = arguments
            setattr(self, name, function)
        options = (string * 2)(b"--no-video-title-show", b"--quiet")
        self.instance = self.new(len(options), options)
        if not self.instance:
            raise RuntimeError("O VLC não conseguiu iniciar.")
        self.handle = self.media_player_new(self.instance)
        if not self.handle:
            self.release(self.instance)
            raise RuntimeError("O VLC não conseguiu criar o player.")
        self.media_player_set_hwnd(self.handle, hwnd)
        self.video_set_mouse_input(self.handle, 0)
        self.video_set_key_input(self.handle, 0)

    def open(self, source, local=False, *, on_demand=False):
        create_media = self.media_new_path if local else self.media_new_location
        media = create_media(self.instance, source.encode("utf-8"))
        if not media:
            raise MediaOpenError("Não foi possível abrir a mídia.")
        self.media_player_stop(self.handle)
        try:
            if on_demand and not local:
                # Allow short interruptions in delivery without adding latency to live TV.
                self.media_add_option(media, b":network-caching=5000")
            self.media_player_set_media(self.handle, media)
            if self.media_player_play(self.handle) == -1:
                raise MediaOpenError("Não foi possível iniciar a reprodução.")
        finally:
            self.media_release(media)

    def credits_start(self, duration):
        chapters = c.POINTER(c.POINTER(Chapter))()
        count = self.media_player_get_full_chapter_descriptions(self.handle, -1, c.byref(chapters))
        if count <= 0:
            return 0
        try:
            for index in range(count):
                chapter = chapters[index].contents
                name = (chapter.name or b"").decode("utf8", "replace").casefold()
                if duration / 2 < chapter.offset < duration and any(
                        word in name for word in ("credits", "créditos", "générique", "abspann")):
                    return chapter.offset
        finally:
            self.chapter_descriptions_release(chapters, count)
        return 0

    def video_aspect(self):
        media = self.media_player_get_media(self.handle)
        if not media:
            return None
        tracks = c.POINTER(c.POINTER(MediaTrack))()
        try:
            count = self.media_tracks_get(media, c.byref(tracks))
            active = self.video_get_track(self.handle)
            fallback = None
            try:
                for index in range(count):
                    track = tracks[index].contents
                    if track.type != 1 or not track.video:  # libvlc_track_video
                        continue
                    video = track.video.contents
                    if not video.width or not video.height:
                        continue
                    aspect = video.width / video.height
                    if video.sar_num and video.sar_den:
                        aspect *= video.sar_num / video.sar_den
                    if 4 <= video.orientation <= 7:  # Transposed image axes.
                        aspect = 1 / aspect
                    if track.id == active:
                        return aspect
                    if fallback is None:
                        fallback = aspect
                return fallback
            finally:
                if tracks:
                    self.media_tracks_release(tracks, count)
        finally:
            self.media_release(media)

    def tracks(self, subtitles=False):
        get_tracks = self.video_get_spu_description if subtitles else self.audio_get_track_description
        first = current = get_tracks(self.handle)
        result = []
        try:
            while current:
                track = current.contents
                name = (track.name or b"").decode("utf-8", errors="replace")
                result.append((track.id, name or str(track.id)))
                current = track.next
        finally:
            if first:
                self.track_description_list_release(first)
        return result

    def close(self):
        self.media_player_stop(self.handle)
        self.media_player_release(self.handle)
        self.release(self.instance)
