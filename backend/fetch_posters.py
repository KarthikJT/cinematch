"""
fetch_posters.py

Builds a posters.csv cache mapping movieId -> poster_url using TMDB.

Usage:
    1. pip install requests pandas python-dotenv
    2. Add TMDB_API_KEY=your_key_here to backend/.env
    3. Run from the backend/ directory: python fetch_posters.py

Re-running is safe/cheap: already-cached movieIds are skipped.
"""

import os
import re
import time
import pandas as pd
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("TMDB_API_KEY")
if not API_KEY:
    raise SystemExit("Set TMDB_API_KEY in your .env file first.")

DATA_DIR = "data"
MOVIES_CSV = os.path.join(DATA_DIR, "movies.csv")
LINKS_CSV = os.path.join(DATA_DIR, "links.csv")       # optional, MovieLens ships this
OUT_CSV = os.path.join(DATA_DIR, "posters.csv")

IMG_BASE = "https://image.tmdb.org/t/p/w500"
SEARCH_URL = "https://api.themoviedb.org/3/search/movie"
DETAIL_URL = "https://api.themoviedb.org/3/movie/{}"

TITLE_YEAR_RE = re.compile(r"^(.*)\s\((\d{4})\)$")


def load_existing_cache():
    if os.path.exists(OUT_CSV):
        return pd.read_csv(OUT_CSV)
    return pd.DataFrame(columns=["movieId", "poster_url"])


def by_tmdb_id(tmdb_id):
    r = requests.get(
        DETAIL_URL.format(int(tmdb_id)),
        params={"api_key": API_KEY},
        timeout=10,
    )
    if r.status_code != 200:
        return None
    poster_path = r.json().get("poster_path")
    return f"{IMG_BASE}{poster_path}" if poster_path else None


def by_title_search(raw_title):
    # MovieLens titles look like "Dracula: Dead and Loving It (1995)"
    # or "American President, The (1995)" -> fix "The, A, An" suffix swap
    m = TITLE_YEAR_RE.match(raw_title.strip())
    title, year = (m.group(1), m.group(2)) if m else (raw_title, None)

    for suffix in [", The", ", A", ", An"]:
        if title.endswith(suffix):
            title = suffix[2:] + " " + title[: -len(suffix)]
            break

    params = {"api_key": API_KEY, "query": title}
    if year:
        params["year"] = year

    r = requests.get(SEARCH_URL, params=params, timeout=10)
    if r.status_code != 200:
        return None
    results = r.json().get("results") or []
    if not results:
        return None
    poster_path = results[0].get("poster_path")
    return f"{IMG_BASE}{poster_path}" if poster_path else None


def main():
    movies = pd.read_csv(MOVIES_CSV)
    cache = load_existing_cache()
    done_ids = set(cache["movieId"])

    links = None
    if os.path.exists(LINKS_CSV):
        links = pd.read_csv(LINKS_CSV).set_index("movieId")["tmdbId"]
        print(f"Found links.csv with {len(links)} tmdbId mappings — using direct lookup where possible.")

    rows = []
    total = len(movies)
    for i, row in movies.iterrows():
        movie_id, title = row["movieId"], row["title"]
        if movie_id in done_ids:
            continue

        poster_url = None
        if links is not None and movie_id in links.index:
            tmdb_id = links.loc[movie_id]
            if pd.notna(tmdb_id):
                poster_url = by_tmdb_id(tmdb_id)

        if poster_url is None:
            poster_url = by_title_search(title)

        rows.append({"movieId": movie_id, "poster_url": poster_url or ""})

        if (i + 1) % 25 == 0:
            print(f"{i + 1}/{total} processed...")
            pd.concat([cache, pd.DataFrame(rows)]).to_csv(OUT_CSV, index=False)

        time.sleep(0.03)  # stay well under TMDB's rate limit

    final = pd.concat([cache, pd.DataFrame(rows)]).drop_duplicates("movieId", keep="last")
    final.to_csv(OUT_CSV, index=False)
    matched = (final["poster_url"] != "").sum()
    print(f"Done. {matched}/{len(final)} movies matched with a poster. Saved to {OUT_CSV}")


if __name__ == "__main__":
    main()

