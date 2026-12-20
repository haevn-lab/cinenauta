"""Read the public TMDB snapshot distributed with Cinenauta."""
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock
from time import monotonic, time
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
CATALOG_NAME = "catalogo-tmdb.json"
CATALOG_URL = "https://github.com/haevn-lab/cinenauta/releases/download/tmdb-catalog/catalogo-tmdb.json"
MAX_CATALOG_BYTES = 8 * 1024 * 1024
_lock = Lock()
_snapshot = None
_retry_after = 0
_origin = None


def _read(data):
    if len(data) > MAX_CATALOG_BYTES:
        raise ValueError("Catálogo grande demais.")
    catalog = json.loads(data)
    if not isinstance(catalog, dict) or catalog.get("version") != 1 or not all(
            isinstance(catalog.get(key), dict) for key in ("movie", "tv", "trending")):
        raise ValueError("Formato de catálogo indisponível.")
    return catalog


def catalog():
    with _lock:
        return _catalog()

def catalog_status():
    with _lock:
        current = _catalog()
        return {"configured": any(current.get(kind) for kind in ("movie", "tv", "trending")), "origin": _origin}


def _catalog():
    global _snapshot, _retry_after, _origin
    if _snapshot is not None and monotonic() < _retry_after:
        return _snapshot
    try:
        _snapshot = _read((ROOT / CATALOG_NAME).read_bytes())
        _origin = "bundled"
        _retry_after = monotonic() + 3600
        return _snapshot
    except (OSError, ValueError):
        pass
    cache = Path(os.environ["LOCALAPPDATA"]) / "Player IPTV" / "metadata" / CATALOG_NAME if os.environ.get("LOCALAPPDATA") else None
    cached = None
    if cache:
        try:
            with cache.open("rb") as file:
                cached = _read(file.read(MAX_CATALOG_BYTES + 1))
            if time() - cache.stat().st_mtime < 86400:
                _snapshot = cached
                _origin = "cached"
                _retry_after = monotonic() + 3600
                return _snapshot
        except (OSError, ValueError):
            pass
    try:
        with urlopen(CATALOG_URL, timeout=3) as response:
            data = response.read(MAX_CATALOG_BYTES + 1)
        _snapshot = _read(data)
        _origin = "published"
        _retry_after = monotonic() + 3600
        if cache:
            temporary = None
            try:
                cache.parent.mkdir(parents=True, exist_ok=True)
                with NamedTemporaryFile(dir=cache.parent, delete=False) as file:
                    temporary = Path(file.name)
                    file.write(data)
                temporary.replace(cache)
            except OSError:
                pass
            finally:
                if temporary:
                    temporary.unlink(missing_ok=True)
    except (OSError, ValueError):
        _retry_after = monotonic() + 900
        if _snapshot is None:
            _snapshot = cached or {"movie": {}, "tv": {}, "trending": {}}
            _origin = "cached" if cached else None
    return _snapshot
