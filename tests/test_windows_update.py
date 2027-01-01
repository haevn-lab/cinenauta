from hashlib import sha256
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from windows_update import RELEASES, WindowsUpdate


class UpdateTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        self.update = WindowsUpdate(root, "0.3.5")
        self.update.installed = True
        self.update.directory = root / "updates"
        self.update.setup = self.update.directory / "setup.exe"
        self.update.launcher.write_bytes(b"test launcher")
        self.content = b"test installer"
        name = "Cinenauta-v0.3.6-Windows-Setup.exe"
        self.asset = {"name": name, "state": "uploaded", "size": len(self.content),
                      "browser_download_url": f"{RELEASES}/download/v0.3.6/{name}",
                      "digest": "sha256:" + sha256(self.content).hexdigest()}
        self.release = {"tag_name": "v0.3.6", "assets": [self.asset]}

    def check(self, data=None):
        response = io.BytesIO(json.dumps(self.release).encode())
        responses = [response]
        if data is not None:
            installer = io.BytesIO(data)
            installer.geturl = lambda: self.asset["browser_download_url"]
            responses.append(installer)
        with patch("windows_update.urlopen", side_effect=responses) as download:
            with patch("windows_update.Thread") as thread:
                result = self.update.check()
                if result["state"] == "downloading":
                    thread.return_value.start.assert_called_once()
                    self.update._download(result["version"])
            self.assertEqual(download.call_count, len(responses))
        return self.update.status["state"]

    def test_upgrade_marker_matches_only_the_installed_version(self):
        marker = self.update.root / "updated-version.txt"
        self.assertFalse(self.update.was_upgraded())
        marker.write_text("0.3.6", encoding="ascii")
        self.assertFalse(self.update.was_upgraded())
        self.update.version = "0.3.6"
        self.assertTrue(self.update.was_upgraded())

    def test_only_new_stable_windows_installers_are_downloaded(self):
        for tag in ("v0.3.4", "v0.3.5"):
            self.release["tag_name"] = tag
            self.assertEqual(self.check(), "current")
        self.release.update(tag_name="v0.3.6", prerelease=True)
        self.assertEqual(self.check(), "unavailable")
        self.release["prerelease"] = False
        self.update.installed = False
        self.assertEqual(self.check(), "available")
        self.update.installed = True
        self.asset["browser_download_url"] = "https://example.org/setup.exe"
        self.assertEqual(self.check(), "available")

    def test_invalid_downloads_cannot_be_installed_and_retry_works(self):
        for data in (self.content[:-1], b"x" * len(self.content), self.content + b"x"):
            self.assertEqual(self.check(data), "failed")
            self.assertFalse(self.update.setup.exists())
            self.assertFalse(self.update.setup.with_suffix(".part").exists())
            self.assertFalse(self.update.install())
        self.assertEqual(self.check(self.content), "ready")
        self.assertEqual(self.update.setup.read_bytes(), self.content)

    def test_reuses_verified_download_and_only_starts_installation_once(self):
        self.assertEqual(self.check(self.content), "ready")
        self.update.status = {"state": "idle"}
        self.assertEqual(self.check(), "ready")
        with patch("windows_update.subprocess.Popen") as launch:
            self.assertTrue(self.update.install())
            self.assertFalse(self.update.install())
            launch.assert_called_once()
            self.assertEqual(launch.call_args.args[0][-1], sha256(self.content).hexdigest())
