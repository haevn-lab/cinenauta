"""Read the public TMDB snapshot distributed with Cinenauta."""
from functools import lru_cache
import json
from pathlib import Path
from threading import Lock
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
CATALOG_NAME = "catalogo-tmdb.json"
CATALOG_URL = "https://github.com/haevn-lab/cinenauta/releases/download/tmdb-catalog/catalogo-tmdb.json"
MAX_CATALOG_BYTES = 8 * 1024 * 1024
_lock = Lock()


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


@lru_cache(maxsize=1)
def _catalog():
    try:
        return _read((ROOT / CATALOG_NAME).read_bytes())
    except (OSError, ValueError):
        pass
    try:
        with urlopen(CATALOG_URL, timeout=3) as response:
            return _read(response.read(MAX_CATALOG_BYTES + 1))
    except (OSError, ValueError):
        pass
    try:
        return _read((ROOT / "assets" / "tmdb-seed.json").read_bytes())
    except (OSError, ValueError):
        return {"movie": {}, "tv": {}, "trending": {}}
