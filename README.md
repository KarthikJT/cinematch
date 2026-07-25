# CineMatch — Netflix-Style Movie Recommender

A full-stack movie recommendation engine built on the real MovieLens dataset
(9,724 movies, 100,836 ratings, 610 users). Pick a "viewer" and get
recommendations generated live from their actual rating history — no mock
data, no hardcoded suggestions.

## How the recommender works

The engine (`backend/recommender.py`) is a **hybrid recommender**, computed
once at startup and kept in memory:

1. **Item-based collaborative filtering** — builds a sparse user × movie
   ratings matrix, mean-centers each movie's ratings (adjusted cosine
   similarity) so two generally-well-liked movies don't look similar just
   because everyone rates everything highly, then computes cosine similarity
   between every pair of movies. This captures "people who liked what you
   liked also liked…" patterns.
2. **Content-based similarity** — TF-IDF over each movie's genre tags, used
   to fill in for movies that don't have enough ratings for CF to be
   reliable (the classic recommender "cold start" problem).
3. **Blend** — the two similarity matrices are combined per movie pair,
   weighted by how many ratings each movie has (more ratings → trust CF
   more; fewer ratings → lean on genre similarity).
4. **Personalized recommendations** for a user = every movie they rated,
   weighted by how much they liked it, summed against that movie's row in
   the blended similarity matrix — with a minimum-votes floor so obscure,
   noisy titles don't crowd out well-supported picks.

All of this is plain `pandas` / `scikit-learn` / `scipy` — no external ML
service, no API keys, nothing to configure.

## Project structure

```
cinematch/
  backend/
    main.py            FastAPI app — REST endpoints
    recommender.py      the recommendation engine itself
    requirements.txt
    data/
      movies.csv         MovieLens ml-latest-small
      ratings.csv
  frontend/
    src/
      App.jsx            page layout / data fetching
      api.js              API client
      components/         Nav, Hero, Row, PosterCard, MovieModal, ProfilePicker
      utils/poster.js     deterministic "generated poster art" (see note below)
    package.json
    .env                 VITE_API_URL, defaults to http://localhost:8000
```

### A note on posters

There's no licensed poster-image dataset bundled here, so every movie gets a
deterministic "generated film still": a genre-coded gradient plus a large
translucent title-initial watermark — same movie always renders the same
art. Hovering a card reveals a filmstrip sprocket-perforation frame as the
one signature visual flourish. If you want real poster art, the easiest
upgrade is wiring `movies.csv`'s `links.csv` TMDb IDs to the free TMDb
images API and swapping `posterStyle()` for an `<img>` — a `links.csv` file
with `tmdbId` columns is already sitting in the raw MovieLens data if you
want to extend this later.

## Running it locally

You'll need Python 3.10+ and Node 18+.

### 1. Backend

```bash
cd backend
python3 -m venv venv && source venv/bin/activate   # optional but recommended
pip install -r requirements.txt
uvicorn main:app --reload
```

This starts the API at `http://localhost:8000`. First startup takes
~15–25 seconds while it builds the similarity matrices — that's expected,
it only happens once per server start. You can sanity-check it's up with:

```bash
curl http://localhost:8000/api/health
```

### 2. Frontend

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open the URL Vite prints (usually `http://localhost:5173`). The frontend
talks to the backend at the URL in `frontend/.env`
(`VITE_API_URL=http://localhost:8000` by default).

### 3. Using the app

- The home page shows Trending / Critically Acclaimed / genre rows out of
  the box — no login needed.
- Click **"Choose a viewer"** top-right to pick one of the real MovieLens
  rating profiles (labeled by user ID, with their ratings count and a top
  pick shown). This unlocks "Recommended For You," "Because You Loved X,"
  and "Your Top Rated" rows, all computed live from that user's actual
  100+ ratings.
- Click any poster to open its detail modal with a "More Like This" row
  (pure item-similarity, no user needed).
- The search bar filters the full 9.7k-movie catalog by title.

## API reference

| Endpoint | Description |
|---|---|
| `GET /api/health` | liveness check |
| `GET /api/genres` | list of all genres in the catalog |
| `GET /api/movies/popular?limit=` | highest average rating (min. vote floor) |
| `GET /api/movies/trending?limit=` | most-rated movies |
| `GET /api/movies/genre/{genre}?limit=` | top movies in a genre |
| `GET /api/movies/search?q=&limit=` | title search |
| `GET /api/movies/{id}` | single movie |
| `GET /api/movies/{id}/similar?limit=` | item-item similarity |
| `GET /api/users?limit=` | sample of real users, sorted by ratings count |
| `GET /api/users/{id}/recommendations?limit=` | personalized picks |
| `GET /api/users/{id}/top-rated?limit=` | that user's highest-rated movies |
| `GET /api/users/{id}/because-you-liked` | similarity rows seeded from their top likes |

## Extending this for your resume / viva

Some natural next steps if you want to go deeper for a course submission or
portfolio piece:

- Swap the in-memory matrices for a persisted model (pickle the `Engine`
  dataclass) so the API doesn't recompute similarity on every restart.
  Currently commented as a known scale limit — the 9.7k × 9.7k dense
  similarity matrices are fine at this dataset size but wouldn't scale to
  millions of movies without an approximate-nearest-neighbor index (e.g.
  FAISS or Annoy).
- Add a matrix-factorization model (SVD via `scipy.sparse.linalg.svds` or
  the `surprise` library) as a third signal in the hybrid blend, and compare
  offline metrics (RMSE, precision@k) against the current similarity-based
  approach — good material for a "results/evaluation" section.
- Wire in real posters via TMDb (see note above).
- Add a "rate more movies" flow so a new user (not just the 610 pre-existing
  ones) can build a live profile and see recommendations update in real
  time — this is the actual cold-start problem the content-based blending
  is designed to soften.
# cinematch
