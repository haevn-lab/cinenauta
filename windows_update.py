"""Download and verify Windows releases independently of the playback workers."""
from hashlib import sha256
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from threading import Lock, Thread
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


RELEASES = "https://github.com/haevn-lab/cinenauta/releases"
LATEST_RELEASE = "https://api.github.com/repos/haevn-lab/cinenauta/releases/latest"
MAX_INSTALLER_SIZE = 512 * 1024 * 1024
CHUNK_SIZE = 256 * 1024
UPDATE_ERRORS = (OSError, ValueError, HTTPException)


def version_key(version):
    return tuple(map(int, version.split(".")))


class WindowsUpdate:
    def __init__(self, root, version):
        self.root = root.resolve()
        self.version = version
        self.directory = Path(os.environ["LOCALAPPDATA"]) / "Player IPTV" / "updates"
        self.setup = self.directory / "setup.exe"
        self.launcher = self.root / "Cinenauta.exe"
        bundled_python = self.root / "runtime" / "python" / "pythonw.exe"
        self.installed = (Path(sys.executable).resolve() == bundled_python
                          and self.launcher.is_file() and any(self.root.glob("unins*.exe")))
        self.lock = Lock()
        self.status = {"state": "idle"}
        self.asset = None

    def was_upgraded(self):
        try:
            return (self.root / "updated-version.txt").read_text(encoding="ascii") == self.version
        except (OSError, UnicodeError):
            return False

    def check(self):
        with self.lock:
            if self.status["state"] in ("checking", "downloading", "ready", "installing"):
                return self.status
            self.status = {"state": "checking"}
        try:
            result = self._latest()
        except HTTPError as error:
            result = {"state": "unpublished" if error.code == 404 else "unavailable"}
        except UPDATE_ERRORS:
            result = {"state": "unavailable"}
        with self.lock:
            self.status = result
            if result["state"] == "downloading":
                Thread(target=self._download, args=(result["version"],), daemon=True).start()
            return result

    def _latest(self):
        request = Request(LATEST_RELEASE, headers={"Accept": "application/vnd.github+json",
                                                   "User-Agent": f"Cinenauta/{self.version}"})
        with urlopen(request, timeout=8) as response:
            release = json.loads(response.read(1024 * 1024))
        if not isinstance(release, dict) or release.get("draft") or release.get("prerelease"):
            return {"state": "unavailable"}
        tag = release.get("tag_name")
        match = re.fullmatch(r"v?(\d{1,5}\.\d{1,5}\.\d{1,5})", tag) if isinstance(tag, str) else None
        if not match:
            return {"state": "unavailable"}
        version = match[1]
        if version_key(version) <= version_key(self.version):
            if self.installed:
                try:
                    self.setup.unlink(missing_ok=True)
                except OSError:
                    pass
            return {"state": "current"}

        name = f"Cinenauta-v{version}-Windows-Setup.exe"
        url = f"{RELEASES}/download/{tag}/{name}"
        assets = release.get("assets")
        if not self.installed or not isinstance(assets, list):
            return {"state": "available", "version": version}
        for asset in assets:
            if not isinstance(asset, dict) or asset.get("name") != name or asset.get("state") != "uploaded":
                continue
            size, digest = asset.get("size"), asset.get("digest")
            if (asset.get("browser_download_url") == url
                    and type(size) is int and 0 < size <= MAX_INSTALLER_SIZE
                    and isinstance(digest, str) and re.fullmatch(r"sha256:[0-9a-f]{64}", digest)):
                self.asset = (url, size, digest[7:])
                return {"state": "downloading", "version": version, "percent": 0}
        return {"state": "available", "version": version}

    def _download(self, version):
        url, size, expected = self.asset
        partial = self.setup.with_suffix(".part")
        result = {"state": "failed", "version": version}
        try:
            self.directory.mkdir(parents=True, exist_ok=True)
            if not self._verified(size, expected):
                request = Request(url, headers={"User-Agent": f"Cinenauta/{self.version}"})
                with urlopen(request, timeout=30) as response, partial.open("wb") as output:
                    target = urlsplit(response.geturl())
                    if target.scheme != "https" or target.hostname not in (
                            "github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com"):
                        raise ValueError("Unexpected download host")
                    received = 0
                    digest = sha256()
                    while chunk := response.read(CHUNK_SIZE):
                        received += len(chunk)
                        if received > size:
                            raise ValueError("Invalid installer size")
                        digest.update(chunk)
                        output.write(chunk)
                        self.status = {"state": "downloading", "version": version, "percent": received * 100 // size}
                if received != size or digest.hexdigest() != expected:
                    raise ValueError("Invalid installer")
                partial.replace(self.setup)
            result = {"state": "ready", "version": version}
        except UPDATE_ERRORS:
            pass
        finally:
            try:
                partial.unlink(missing_ok=True)
            except OSError:
                pass
            self.status = result

    def _verified(self, size, expected):
        if not self.setup.is_file() or self.setup.stat().st_size != size:
            return False
        digest = sha256()
        with self.setup.open("rb") as file:
            while chunk := file.read(CHUNK_SIZE):
                digest.update(chunk)
        return digest.hexdigest() == expected

    def install(self):
        with self.lock:
            if self.status["state"] != "ready":
                return False
            helper = self.directory / "restart.exe"
            try:
                shutil.copyfile(self.launcher, helper)
                subprocess.Popen([str(helper), "--update", str(os.getpid()), str(self.root), self.asset[2]],
                                 cwd=self.directory, creationflags=subprocess.CREATE_NO_WINDOW)
            except OSError:
                self.status = {**self.status, "state": "failed"}
                return False
            self.status = {**self.status, "state": "installing"}
            return True
