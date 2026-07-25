"""
CineMatch recommendation engine.

Hybrid approach:
  1. Item-based Collaborative Filtering — cosine similarity between movies
     computed from the sparse user x movie rating matrix. This captures
     "people who liked what you liked also liked..." patterns.
  2. Content-based similarity — TF-IDF over genre tokens, used as a
     fallback for movies with too few ratings (cold start) and to blend
     with CF so recommendations aren't purely popularity-driven.
  3. Personalized recommendations for a user = weighted sum of item-item
     similarity scores across every movie that user rated highly,
     excluding movies they've already rated.

Everything is computed once at startup and kept in memory — the dataset
(9.7k movies / 100k ratings) is small enough that this takes a couple of
seconds and needs no database.
"""
from __future__ import annotations

import re
from pathlib import Path
from dataclasses import dataclass

import gc

import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer

DATA_DIR = Path(__file__).parent / "data"

TITLE_YEAR_RE = re.compile(r"^(.*)\s\((\d{4})\)\s*$")


def _split_title_year(raw_title: str) -> tuple[str, int | None]:
    m = TITLE_YEAR_RE.match(raw_title.strip())
    if m:
        return m.group(1).strip(), int(m.group(2))
    return raw_title.strip(), None


@dataclass
class Engine:
    movies: pd.DataFrame
    ratings: pd.DataFrame
    movie_index: dict          # movieId -> row index in similarity matrices
    index_movie: dict          # row index -> movieId
    hybrid_sim: np.ndarray     # blended similarity actually used for lookups (float32)
    user_ids: list


_engine: Engine | None = None


def load_engine(
    cf_weight: float = 0.75,
    min_ratings_for_cf: int = 3,
    min_catalog_votes: int = 5,
) -> Engine:
    """Build (or return the cached) recommendation engine.

    min_catalog_votes drops movies with very few ratings from the
    similarity matrices entirely (not just from result lists). This is
    the main memory lever: the similarity matrices are O(N^2), so cutting
    N from ~9.7k to a few thousand shrinks memory by 5-10x -- necessary
    to fit in constrained hosting (e.g. Render's free 512MB tier).
    """
    global _engine
    if _engine is not None:
        return _engine

    movies = pd.read_csv(DATA_DIR / "movies.csv")
    ratings = pd.read_csv(DATA_DIR / "ratings.csv")

    # Keep only movies that actually have ratings so the matrices line up.
    rated_movie_ids = ratings["movieId"].unique()
    movies = movies[movies["movieId"].isin(rated_movie_ids)].reset_index(drop=True)

    titles, years = zip(*movies["title"].map(_split_title_year))
    movies = movies.assign(clean_title=titles, year=years)
    movies["genre_list"] = movies["genres"].apply(
        lambda g: [] if g == "(no genres listed)" else g.split("|")
    )

    # Poster URLs, pre-fetched via fetch_posters.py into data/posters.csv
    # (movieId, poster_url). Merged in as an optional column — movies with
    # no match just get NaN, which _movie_row turns into None for the API.
    posters_path = DATA_DIR / "posters.csv"
    if posters_path.exists():
        posters = pd.read_csv(posters_path)
        movies = movies.merge(posters, on="movieId", how="left")
    else:
        movies["poster_url"] = None

    # Popularity / quality stats, used for "Trending" rows, as a CF
    # cold-start guard, and now also to decide which movies are even
    # worth keeping in the similarity matrices at all.
    stats = ratings.groupby("movieId")["rating"].agg(["mean", "count"]).rename(
        columns={"mean": "avg_rating", "count": "rating_count"}
    )
    movies = movies.merge(stats, on="movieId", how="left")
    movies["avg_rating"] = movies["avg_rating"].fillna(0).round(2)
    movies["rating_count"] = movies["rating_count"].fillna(0).astype(int)

    # Drop sparse, low-signal movies before building the NxN similarity
    # matrices -- this is what actually controls memory (O(N^2)).
    movies = movies[movies["rating_count"] >= min_catalog_votes].reset_index(drop=True)

    movie_index = {mid: i for i, mid in enumerate(movies["movieId"])}
    index_movie = {i: mid for mid, i in movie_index.items()}

    # --- Collaborative filtering: user x movie sparse matrix -> item-item cosine sim
    ratings = ratings[ratings["movieId"].isin(movie_index)]
    user_ids_sorted = sorted(ratings["userId"].unique())
    user_index = {uid: i for i, uid in enumerate(user_ids_sorted)}

    row = ratings["movieId"].map(movie_index).to_numpy()
    col = ratings["userId"].map(user_index).to_numpy()
    data = ratings["rating"].to_numpy()
    mat = csr_matrix((data, (row, col)), shape=(len(movie_index), len(user_index)))

    # Adjusted cosine similarity: mean-center each movie's ratings first so
    # that two movies which are both "generally liked" don't look similar
    # just because everyone rates everything > 2.5. Only the observed
    # (non-zero) entries are shifted, so unrated cells stay at 0 and don't
    # falsely pull movies together.
    movie_means = np.asarray(mat.sum(axis=1)).flatten() / np.maximum(
        np.diff(mat.indptr), 1
    )
    mat_centered = mat.tocsr().astype(np.float32).copy()
    for i in range(mat_centered.shape[0]):
        start, end = mat_centered.indptr[i], mat_centered.indptr[i + 1]
        mat_centered.data[start:end] -= movie_means[i]

    # float32 dense_output halves memory vs the sklearn default (float64) --
    # with ~9.7k movies each NxN matrix is ~750MB at float64 vs ~375MB at
    # float32, which matters a lot on memory-capped hosting (e.g. Render
    # free tier's 512MB limit).
    cf_sim = cosine_similarity(mat_centered, dense_output=True).astype(np.float32)

    # --- Content-based: TF-IDF over genre tokens -> cosine sim
    genre_corpus = movies["genres"].str.replace("|", " ", regex=False)
    tfidf = TfidfVectorizer(token_pattern=r"[A-Za-z\-]+")
    genre_matrix = tfidf.fit_transform(genre_corpus)
    content_sim = cosine_similarity(genre_matrix, dense_output=True).astype(np.float32)

    # --- Blend. Movies with few ratings lean more on content similarity.
    # Built incrementally (rather than "hybrid = w*cf + (1-w)*content" in
    # one expression) so cf_sim can be freed before content_sim ever needs
    # to coexist with the growing hybrid_sim array -- keeps peak memory to
    # roughly two NxN matrices instead of three.
    reliability = np.clip(movies["rating_count"].to_numpy() / min_ratings_for_cf, 0, 1)
    reliability = reliability.reshape(-1, 1).astype(np.float32)
    w = (cf_weight * np.minimum(reliability, reliability.T)).astype(np.float32)

    hybrid_sim = w * cf_sim
    del cf_sim
    gc.collect()

    hybrid_sim += (1 - w) * content_sim
    del content_sim, w, reliability, mat_centered, mat
    gc.collect()

    np.fill_diagonal(hybrid_sim, 0)

    _engine = Engine(
        movies=movies,
        ratings=ratings,
        movie_index=movie_index,
        index_movie=index_movie,
        hybrid_sim=hybrid_sim,
        user_ids=user_ids_sorted,
    )
    return _engine


def _movie_row(engine: Engine, movie_id: int) -> dict:
    m = engine.movies.loc[engine.movies["movieId"] == movie_id].iloc[0]
    poster_url = getattr(m, "poster_url", None)
    return {
        "id": int(m.movieId),
        "title": m.clean_title,
        "year": None if pd.isna(m.year) else int(m.year),
        "genres": m.genre_list,
        "avgRating": float(m.avg_rating),
        "ratingCount": int(m.rating_count),
        "posterUrl": None if pd.isna(poster_url) else poster_url,
    }


def get_popular(engine: Engine, limit: int = 20, min_votes: int = 20) -> list[dict]:
    df = engine.movies[engine.movies["rating_count"] >= min_votes]
    df = df.sort_values(["avg_rating", "rating_count"], ascending=False).head(limit)
    return [_movie_row(engine, mid) for mid in df["movieId"]]


def get_trending(engine: Engine, limit: int = 20) -> list[dict]:
    df = engine.movies.sort_values("rating_count", ascending=False).head(limit)
    return [_movie_row(engine, mid) for mid in df["movieId"]]


def get_by_genre(engine: Engine, genre: str, limit: int = 20, min_votes: int = 10) -> list[dict]:
    mask = engine.movies["genre_list"].apply(lambda gl: genre in gl)
    df = engine.movies[mask & (engine.movies["rating_count"] >= min_votes)]
    df = df.sort_values(["avg_rating", "rating_count"], ascending=False).head(limit)
    return [_movie_row(engine, mid) for mid in df["movieId"]]


def all_genres(engine: Engine) -> list[str]:
    genres = set()
    for gl in engine.movies["genre_list"]:
        genres.update(gl)
    return sorted(genres)


def search(engine: Engine, query: str, limit: int = 20) -> list[dict]:
    q = query.strip().lower()
    if not q:
        return []
    df = engine.movies[engine.movies["clean_title"].str.lower().str.contains(q, regex=False)]
    df = df.sort_values(["rating_count"], ascending=False).head(limit)
    return [_movie_row(engine, mid) for mid in df["movieId"]]


def _min_votes_mask(engine: Engine, min_votes: int) -> np.ndarray:
    return engine.movies["rating_count"].to_numpy() >= min_votes


def get_similar(engine: Engine, movie_id: int, limit: int = 20, min_votes: int = 5) -> list[dict]:
    if movie_id not in engine.movie_index:
        return []
    idx = engine.movie_index[movie_id]
    sims = engine.hybrid_sim[idx].copy()
    sims[~_min_votes_mask(engine, min_votes)] = -np.inf
    top = np.argsort(-sims)[:limit]
    return [_movie_row(engine, engine.index_movie[i]) for i in top if sims[i] > 0]


def get_movie(engine: Engine, movie_id: int) -> dict | None:
    if movie_id not in engine.movie_index:
        return None
    return _movie_row(engine, movie_id)


def list_users(engine: Engine, limit: int = 40) -> list[dict]:
    """Return a sample of users with enough history to make good demo profiles."""
    counts = engine.ratings.groupby("userId").size().sort_values(ascending=False)
    top_users = counts.head(limit).index.tolist()
    out = []
    for uid in top_users:
        favs = (
            engine.ratings[(engine.ratings["userId"] == uid) & (engine.ratings["rating"] >= 4.5)]
            .merge(engine.movies, on="movieId")
            .sort_values("rating", ascending=False)
            .head(3)["clean_title"]
            .tolist()
        )
        out.append({"id": int(uid), "ratingCount": int(counts[uid]), "topPicks": favs})
    return out


def get_user_top_rated(engine: Engine, user_id: int, limit: int = 20) -> list[dict]:
    ur = engine.ratings[engine.ratings["userId"] == user_id]
    ur = ur.sort_values("rating", ascending=False).head(limit)
    return [_movie_row(engine, mid) for mid in ur["movieId"] if mid in engine.movie_index]


def get_recommendations_for_user(engine: Engine, user_id: int, limit: int = 20) -> list[dict]:
    ur = engine.ratings[engine.ratings["userId"] == user_id]
    if ur.empty:
        return get_popular(engine, limit)

    seen = set(ur["movieId"])
    scores = np.zeros(len(engine.movie_index))
    weight_sum = 0.0

    # Weight each liked movie's similarity row by how much the user liked it
    # (rating - 2.5, so dislikes actually pull recommendations down/away).
    liked = ur[ur["rating"] >= 3.5]
    basis = liked if not liked.empty else ur
    for _, r in basis.iterrows():
        if r.movieId not in engine.movie_index:
            continue
        idx = engine.movie_index[r.movieId]
        w = float(r.rating) - 2.5
        scores += w * engine.hybrid_sim[idx]
        weight_sum += abs(w)

    if weight_sum > 0:
        scores /= weight_sum

    scores[~_min_votes_mask(engine, min_votes=8)] = -np.inf

    for mid in seen:
        if mid in engine.movie_index:
            scores[engine.movie_index[mid]] = -np.inf

    top = np.argsort(-scores)[:limit]
    return [_movie_row(engine, engine.index_movie[i]) for i in top if scores[i] > -np.inf]


def because_you_liked(engine: Engine, user_id: int, limit_titles: int = 3, per_title: int = 10):
    """Return a few 'Because you liked X' rows: [(seed_movie, [similar...]), ...]"""
    ur = engine.ratings[(engine.ratings["userId"] == user_id) & (engine.ratings["rating"] >= 4.5)]
    ur = ur.sort_values("rating", ascending=False).head(limit_titles)
    rows = []
    for mid in ur["movieId"]:
        if mid not in engine.movie_index:
            continue
        seed = _movie_row(engine, mid)
        sims = get_similar(engine, mid, limit=per_title)
        if sims:
            rows.append({"seed": seed, "movies": sims})
    return rows