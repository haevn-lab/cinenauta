"""Metadata and artwork for the Windows catalog."""
from io import BytesIO
from functools import lru_cache
import json
from pathlib import Path
import re
import sys
from unicodedata import normalize
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from http.client import HTTPException

from tmdb_catalog import catalog as tmdb_catalog

portable = Path(__file__).parent / "runtime" / "python"
if portable.is_dir():
    sys.path.append(str(portable))
try:
    from PIL import Image, ImageOps, ImageTk
except ImportError:
    Image = ImageOps = ImageTk = None


@lru_cache(maxsize=64)
def artwork(url, size):
    if Image is None:
        return None
    try:
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not parts.hostname:
            return None
        request = Request(url, headers={"User-Agent": "Cinenauta"})
        with urlopen(request, timeout=5) as response:
            data = response.read(4 * 1024 * 1024 + 1)
        if len(data) > 4 * 1024 * 1024:
            return None
        with Image.open(BytesIO(data)) as picture:
            if picture.width * picture.height > 16_000_000:
                return None
            return ImageOps.fit(picture.convert("RGB"), size, Image.Resampling.LANCZOS)
    except (HTTPException, OSError, ValueError, SyntaxError, Image.DecompressionBombError):
        return None


def tmdb_available():
    catalog = tmdb_catalog()
    return bool(catalog["movie"] or catalog["tv"])


def search_key(value):
    return " ".join(re.findall(r"\w+", normalize("NFKD", str(value).casefold()).encode("ascii", "ignore").decode()))


@lru_cache(maxsize=32)
def actor_credits(query):
    catalog = tmdb_catalog()
    name = search_key(query)
    matches = [(kind, record, person) for kind in ("movie", "tv") for record in catalog[kind].values()
               for person in record.get("credits", {}).get("cast", []) if search_key(person.get("name")) == name]
    if len({person["id"] for _, _, person in matches if person.get("id")}) > 1:
        return []
    return [{**record, "media_type": kind} for kind, record, _ in matches]


def trending_titles(namespace):
    catalog = tmdb_catalog()
    title_key, original_key, date_key = ("title", "original_title", "release_date") if namespace == "movie" else (
        "name", "original_name", "first_air_date")
    results = []
    for rank, identifier in enumerate(catalog["trending"].get(namespace, []), 1):
        item = catalog[namespace].get(str(identifier))
        if item:
            results.append({"id": str(identifier), "name": item.get(title_key, ""),
                            "original": item.get(original_key, ""), "released": item.get(date_key, ""),
                            "rating": item.get("vote_average") or 0, "votes": item.get("vote_count") or 0,
                            "rank": rank})
    return results


@lru_cache(maxsize=64)
def poster_accent(url):
    picture = artwork(url, (16, 24))
    if picture is None:
        return ""
    colors = picture.quantize(colors=8).convert("RGB").getcolors(8)

    def color_score(entry):
        count, rgb = entry
        brightest = max(rgb)
        return count * (brightest - min(rgb)) * min(brightest, 180)

    _, rgb = max(colors, key=color_score)
    return "#{:02x}{:02x}{:02x}".format(*(round(channel * .52) for channel in rgb))


def cast_photo(person):
    profile = tmdb_image(person.get("profile_path"), "w185")
    if profile:
        return profile
    photo = str(person.get("photo") or person.get("image") or "")
    return photo if photo.startswith(("https://image.tmdb.org/", "https://upload.wikimedia.org/")) else ""


def metadata(title, section, info, language=None):
    if not isinstance(info, dict):
        info = {}
    summary = str(info.get("plot") or info.get("description") or "").strip()
    cast = info.get("actors") if isinstance(info.get("actors"), list) else info.get("cast") or info.get("actors") or title.cast
    if isinstance(cast, str):
        people = [(name.strip(), "") for name in cast.split(",") if name.strip()]
    else:
        people = []
        if isinstance(cast, list):
            for person in cast:
                if isinstance(person, str) and person.strip():
                    people.append((person.strip(), ""))
                elif isinstance(person, dict) and person.get("name"):
                    people.append((str(person["name"]), cast_photo(person)))
    cover = str(info.get("cover_big") or info.get("movie_image") or info.get("cover") or title.cover)
    backdrop = info.get("backdrop_path") or title.backdrop
    if isinstance(backdrop, list):
        backdrop = next((path for path in backdrop if isinstance(path, str) and path), "")
    namespace = "movie" if section == "Filmes" else "tv"
    records = tmdb_catalog()[namespace]
    tmdb_id = str(info.get("tmdb_id") or info.get("tmdb") or title.tmdb_id)
    detail = records.get(tmdb_id)
    if not detail:
        title_name = re.sub(r"\s*\[[^\]]+\]", "", str(info.get("o_name") or info.get("name") or title.name)).strip()
        suffix = re.search(r"\s*\((\d{4})\)\s*$", title_name)
        if suffix:
            title_name = title_name[:suffix.start()].strip()
        wanted = search_key(title_name)
        year = str(info.get("release_date") or info.get("releaseDate") or info.get("year")
                   or title.year or (suffix[1] if suffix else ""))[:4]
        keys = ("title", "original_title") if namespace == "movie" else ("name", "original_name")
        date_key = "release_date" if namespace == "movie" else "first_air_date"
        matches = [record for record in records.values() if wanted
                   and any(search_key(record.get(key, "")) == wanted for key in keys)
                   and (not year.isdecimal() or str(record.get(date_key) or "")[:4] == year)]
        if len(matches) == 1:
            detail = matches[0]
    report = ""
    matched_id = ""
    if detail:
        translations = detail.get("overviews", {})
        summary = translations.get(language) or summary or detail.get("overview") or ""
        cover = tmdb_image(detail.get("poster_path"), "w342") or cover
        backdrop = tmdb_image(detail.get("backdrop_path"), "w1280") or backdrop
        credits = detail.get("credits", {}).get("cast", [])
        if credits:
            provider_photos = {search_key(name): photo for name, photo in people if photo}
            people = [(person["name"], tmdb_image(person.get("profile_path"), "w185")
                       or provider_photos.get(search_key(person["name"]), ""))
                      for person in credits if person.get("name")]
        report = "Este produto usa a API do TMDB, sem endosso ou certificação do TMDB."
        matched_id = str(detail["id"])
    return summary, people, cover, report, backdrop if isinstance(backdrop, str) else "", matched_id


def cast_portraits(names):
    names = tuple(dict.fromkeys(name.strip() for name in names if 2 <= len(name.strip()) <= 100 and "|" not in name))
    found = {}
    for index in range(0, len(names), 50):
        missing = names[index:index + 50]
        for language in ("pt", "en"):
            if not missing:
                break
            try:
                found.update(_wikipedia_portraits(missing, language))
            except (OSError, HTTPException, ValueError):
                continue
            missing = tuple(name for name in missing if name not in found)
    return {"images": found}


@lru_cache(maxsize=128)
def _wikipedia_portraits(names, language):
    query = urlencode({
        "action": "query", "format": "json", "formatversion": 2, "prop": "pageimages|pageterms",
        "titles": "|".join(names), "redirects": 1, "piprop": "thumbnail|name", "pithumbsize": 240,
        "pilimit": len(names), "pilicense": "free", "wbptterms": "description",
    })
    request = Request(f"https://{language}.wikipedia.org/w/api.php?" + query,
                      headers={"User-Agent": "Cinenauta/1.0 (https://github.com/haevn-lab/cinenauta)"})
    with urlopen(request, timeout=5) as response:
        result = json.load(response).get("query", {})
    by_name = {search_key(name): {name} for name in names}
    for alias in [*result.get("normalized", []), *result.get("redirects", [])]:
        original = by_name.get(search_key(alias.get("from", "")))
        if original:
            by_name.setdefault(search_key(alias.get("to", "")), set()).update(original)
    pages = result.get("pages", [])
    found = {}
    for page in pages:
        matching_names = by_name.get(search_key(page.get("title", "")))
        description = " ".join(page.get("terms", {}).get("description", []))
        image_url = page.get("thumbnail", {}).get("source", "")
        if matching_names and image_url.startswith(("https://upload.wikimedia.org/", "https://thumb.wikimedia.org/")) and re.search(
                r"\b(ator|atriz|dublador|dubladora|actor|actress|voice artist|voice performer)\b", description, re.I):
            found.update((name, image_url) for name in matching_names)
    return found


def season_stills(tmdb_id, season):
    record = tmdb_catalog()["tv"].get(str(tmdb_id), {})
    stills = record.get("season_stills", {}).get(str(season), {})
    return {number: url for number, path in stills.items() if (url := tmdb_image(path, "w300"))}


def tmdb_image(path, size):
    return f"https://image.tmdb.org/t/p/{size}{path}" if isinstance(path, str) and path.startswith("/") else ""
