"""Build a sanitized TMDB snapshot for a GitHub release."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

PINNED = {"movie": [1233776], "tv": []}  # Sinal de Morte / Cellphone
LANGUAGES = {"pt-BR", "pt-PT", "en-US", "es-ES", "fr-FR", "de-DE", "it-IT"}


def request(path, **params):
    url = f"https://api.themoviedb.org/3/{path}?{urlencode(params)}"
    req = Request(url, headers={"Authorization": "Bearer " + os.environ["TMDB_READ_TOKEN"],
                                "Accept": "application/json"})
    with urlopen(req, timeout=12) as response:
        return json.load(response)


def generate_title(kind, identifier, fetch):
    detail = fetch(f"{kind}/{identifier}", language="pt-BR", append_to_response="credits,translations")
    title_fields = ("title", "original_title", "release_date") if kind == "movie" else (
        "name", "original_name", "first_air_date")
    fields = title_fields + ("id", "overview", "poster_path", "backdrop_path", "vote_average", "vote_count")
    record = {key: detail.get(key) for key in fields}
    record["credits"] = {"cast": [
        {"id": person.get("id"), "name": person["name"], "profile_path": person.get("profile_path")}
        for person in detail.get("credits", {}).get("cast", []) if person.get("name")
    ]}
    record["overviews"] = {
        language: item["data"]["overview"]
        for item in detail.get("translations", {}).get("translations", [])
        if (language := f"{item.get('iso_639_1')}-{item.get('iso_3166_1')}") in LANGUAGES
        and item.get("data", {}).get("overview")
    }
    if kind == "tv":
        seasons = sorted(item["season_number"] for item in detail.get("seasons", []) if item.get("season_number"))
        relevant = list(dict.fromkeys(seasons[:2] + seasons[-2:]))
        record["season_stills"] = {}
        for season in relevant:
            try:
                episodes = fetch(f"tv/{identifier}/season/{season}", language="pt-BR").get("episodes", [])
            except HTTPError as error:
                if error.code != 404:
                    raise
                continue
            record["season_stills"][str(season)] = {
                str(ep["episode_number"]): ep["still_path"] for ep in episodes if ep.get("still_path")
            }
    return record


def generate(fetch=request):
    result = {"version": 1, "trending": {}}
    for kind, pinned in PINNED.items():
        trending = [row["id"] for row in fetch(f"trending/{kind}/week", language="pt-BR")["results"][:20]]
        popular = [row["id"] for row in fetch(f"{kind}/popular", language="pt-BR")["results"][:20]]
        identifiers = list(dict.fromkeys([*pinned, *trending, *popular]))
        result["trending"][kind] = trending
        with ThreadPoolExecutor(max_workers=4) as pool:
            records = pool.map(lambda identifier: generate_title(kind, identifier, fetch), identifiers)
            result[kind] = dict(zip(map(str, identifiers), records))
    return result


if __name__ == "__main__":
    if not os.environ.get("TMDB_READ_TOKEN"):
        raise SystemExit("Configure o segredo TMDB_READ_TOKEN nas configurações do repositório.")
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "catalogo-tmdb.json")
    catalog = generate()
    data = json.dumps(catalog, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(data) > 8 * 1024 * 1024:
        raise SystemExit("O catálogo excedeu o limite suportado pelo aplicativo.")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)

