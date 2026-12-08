"""Metadata and artwork for the Windows catalog."""
from io import BytesIO
from functools import lru_cache
import json
import os
from pathlib import Path
import re
import sys
from time import time
from unicodedata import normalize
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen
from http.client import HTTPException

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


def tmdb_request(path, token, **query):
    request = Request("https://api.themoviedb.org/3/" + path + "?" + urlencode(query),
                      headers={"Authorization": "Bearer " + token, "Accept": "application/json"})
    with urlopen(request, timeout=6) as response:
        return json.load(response)


def search_key(value):
    return " ".join(re.findall(r"\w+", normalize("NFKD", str(value).casefold()).encode("ascii", "ignore").decode()))


@lru_cache(maxsize=32)
def actor_credits(query, language, token):
    results = tmdb_request("search/person", token, query=query, language=language).get("results", [])
    matches = [item for item in results if search_key(item.get("name")) == search_key(query) and item.get("id")]
    if len(matches) != 1:
        return []
    data = tmdb_request(f"person/{matches[0]['id']}/combined_credits", token, language=language)
    return data.get("cast") or []


def trending_titles(namespace, language, token=None):
    token = token or os.environ.get("CINENAUTA_TMDB_TOKEN")
    if not token:
        return []
    try:
        return _trending_titles(namespace, language, token, int(time() // (6 * 3600)))
    except (HTTPException, OSError, ValueError):
        return []


@lru_cache(maxsize=8)
def _trending_titles(namespace, language, token, time_bucket):
    response = tmdb_request(f"trending/{namespace}/week", token, language=language)
    if not isinstance(response, dict) or not isinstance(response.get("results"), list):
        return []
    title_key, original_key, date_key = ("title", "original_title", "release_date") if namespace == "movie" else (
        "name", "original_name", "first_air_date")
    return [{"id": str(item.get("id", "")), "name": str(item.get(title_key) or ""),
             "original": str(item.get(original_key) or ""), "released": str(item.get(date_key) or ""),
             "rating": item.get("vote_average") or 0, "votes": item.get("vote_count") or 0,
             "rank": index}
            for index, item in enumerate(response["results"][:20], 1) if isinstance(item, dict) and item.get("id")]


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


def metadata(title, section, info, language=None, token=None):
    if not isinstance(info, dict):
        info = {}
    summary = str(info.get("plot") or info.get("description") or "").strip()
    cast = info.get("actors") if isinstance(info.get("actors"), list) else info.get("cast") or info.get("actors") or title.cast
    if isinstance(cast, str):
        people = [(name.strip(), "") for name in cast.split(",") if name.strip()]
    else:
        people = [(str(person["name"]), str(person.get("photo") or person.get("image") or "")) for person in cast
                  if isinstance(person, dict) and person.get("name")] if isinstance(cast, list) else []
    cover = str(info.get("cover_big") or info.get("movie_image") or info.get("cover") or title.cover)
    backdrop = info.get("backdrop_path") or title.backdrop
    if isinstance(backdrop, list):
        backdrop = next((path for path in backdrop if isinstance(path, str) and path), "")
    token = token or os.environ.get("CINENAUTA_TMDB_TOKEN")
    language = language or os.environ.get("CINENAUTA_LANGUAGE", "pt-BR")
    report = ""
    matched_id = ""
    if token:
        namespace = "movie" if section == "Filmes" else "tv"
        tmdb_id = str(info.get("tmdb_id") or info.get("tmdb") or title.tmdb_id)
        try:
            if not (tmdb_id.isascii() and tmdb_id.isdecimal() and int(tmdb_id) > 0):
                title_name = re.sub(r"\s*\[[^\]]+\]", "", str(info.get("o_name") or info.get("name") or title.name)).strip()
                suffix = re.search(r"\s*\((\d{4})\)\s*$", title_name)
                if suffix:
                    title_name = title_name[:suffix.start()].strip()
                matches = tmdb_request(f"search/{namespace}", token, query=title_name, language=language).get("results", [])
                keys = ("title", "original_title") if namespace == "movie" else ("name", "original_name")
                exact = [match for match in matches if any(
                    search_key(match.get(key,"")) == search_key(title_name) for key in keys)]
                year = str(info.get("release_date") or info.get("releaseDate") or info.get("year")
                           or title.year or (suffix[1] if suffix else ""))[:4]
                date_key = "release_date" if namespace == "movie" else "first_air_date"
                if year.isdecimal():
                    exact = [match for match in exact if str(match.get(date_key,""))[:4] == year]
                tmdb_id = str(exact[0]["id"]) if len(exact) == 1 else ""
            if tmdb_id:
                detail = tmdb_request(f"{namespace}/{tmdb_id}", token, language=language, append_to_response="credits")
                summary = detail.get("overview") or summary
                cover = tmdb_image(detail.get("poster_path"), "w342") or cover
                backdrop = tmdb_image(detail.get("backdrop_path"), "w1280") or backdrop
                credits = detail.get("credits", {}).get("cast", [])
                if credits:
                    provider_photos = {search_key(name): photo for name, photo in people if photo}
                    people = [(person["name"], tmdb_image(person.get("profile_path"), "w185")
                               or provider_photos.get(search_key(person["name"]), ""))
                              for person in credits if person.get("name")]
                report = "Este produto usa a API do TMDB, sem endosso ou certificação do TMDB."
                matched_id = tmdb_id
        except (OSError, HTTPException, ValueError):
            pass
    return summary, people[:8], cover, report, backdrop if isinstance(backdrop, str) else "", matched_id


@lru_cache(maxsize=64)
def season_stills(tmdb_id, season, language, token):
    data = tmdb_request(f"tv/{tmdb_id}/season/{season}", token, language=language)
    return {item["episode_number"]: url for item in data.get("episodes", [])
            if isinstance(item, dict) and isinstance(item.get("episode_number"), int)
            and (url := tmdb_image(item.get("still_path"), "w300"))}


def tmdb_image(path, size):
    return f"https://image.tmdb.org/t/p/{size}{path}" if isinstance(path, str) and path.startswith("/") else ""
