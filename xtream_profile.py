"""Store one Xtream connection in the current user's Windows profile."""
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from xtream import Xtream


class DataBlob(ctypes.Structure):
    _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_char))]


def protect(data, *, decrypt=False):
    buffer = ctypes.create_string_buffer(data)
    source = DataBlob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)))
    result = DataBlob()
    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    transform = crypt32.CryptUnprotectData if decrypt else crypt32.CryptProtectData
    transform.argtypes = [ctypes.POINTER(DataBlob), ctypes.c_void_p, ctypes.POINTER(DataBlob),
                          ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(DataBlob)]
    transform.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    ui_forbidden = 1
    if not transform(ctypes.byref(source), None, None, None, None, ui_forbidden, ctypes.byref(result)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(result.data, result.size)
    finally:
        kernel32.LocalFree(result.data)


class XtreamProfile:
    def __init__(self, path=None):
        self.path = path if path is not None else Path(os.environ["LOCALAPPDATA"]) / "Player IPTV" / "xtream.dpapi"

    def read(self):
        try:
            data = self.path.read_bytes()
        except FileNotFoundError:
            return None
        return json.loads(protect(data, decrypt=True))

    def load(self):
        try:
            record = self.read()
            if record is None:
                return None
            server, username, password = record
            if not all(isinstance(value, str) for value in (server, username, password)):
                raise ValueError
            return Xtream(server, username, password)
        except (TypeError, ValueError) as error:
            raise ValueError("O perfil Xtream salvo está inválido.") from error

    def save(self, client):
        self.write([client.server, client.username, client.password])

    def write(self, value):
        data = json.dumps(value).encode("utf-8")
        encrypted = protect(data)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with NamedTemporaryFile(dir=self.path.parent, delete=False) as file:
                temporary = Path(file.name)
                file.write(encrypted)
            temporary.replace(self.path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def forget(self):
        self.path.unlink(missing_ok=True)


class PlaylistProfile(XtreamProfile):
    def load(self):
        record = self.read()
        if record is None:
            return None
        if (not isinstance(record, dict) or record.get("mode") not in ("url", "file")
                or not isinstance(record.get("location"), str)):
            raise ValueError("A lista M3U salva está inválida.")
        return record
