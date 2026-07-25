from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

import recommender as rec

app = FastAPI(title="CineMatch API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://cinematch-sable-alpha.vercel.app",
        "http://localhost:5173",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = None


@app.on_event("startup")
def _startup():
    global engine
    engine = rec.load_engine()
    print(f"CineMatch engine ready: {len(engine.movies)} movies, "
          f"{len(engine.ratings)} ratings, {len(engine.user_ids)} users.")


@app.get("/api/health")
def health():
    return {"status": "ok", "movies": len(engine.movies), "users": len(engine.user_ids)}


@app.get("/api/genres")
def genres():
    return rec.all_genres(engine)


@app.get("/api/movies/popular")
def popular(limit: int = Query(20, le=50)):
    return rec.get_popular(engine, limit)


@app.get("/api/movies/trending")
def trending(limit: int = Query(20, le=50)):
    return rec.get_trending(engine, limit)


@app.get("/api/movies/genre/{genre}")
def by_genre(genre: str, limit: int = Query(20, le=50)):
    return rec.get_by_genre(engine, genre, limit)


@app.get("/api/movies/search")
def search_movies(q: str = "", limit: int = Query(20, le=50)):
    return rec.search(engine, q, limit)


@app.get("/api/movies/{movie_id}")
def movie_detail(movie_id: int):
    m = rec.get_movie(engine, movie_id)
    if m is None:
        raise HTTPException(404, "Movie not found")
    return m


@app.get("/api/movies/{movie_id}/similar")
def similar(movie_id: int, limit: int = Query(20, le=50)):
    return rec.get_similar(engine, movie_id, limit)


@app.get("/api/users")
def users(limit: int = Query(40, le=100)):
    return rec.list_users(engine, limit)


@app.get("/api/users/{user_id}/recommendations")
def user_recommendations(user_id: int, limit: int = Query(20, le=50)):
    return rec.get_recommendations_for_user(engine, user_id, limit)


@app.get("/api/users/{user_id}/top-rated")
def user_top_rated(user_id: int, limit: int = Query(20, le=50)):
    return rec.get_user_top_rated(engine, user_id, limit)


@app.get("/api/users/{user_id}/because-you-liked")
def because_you_liked(user_id: int):
    return rec.because_you_liked(engine, user_id)