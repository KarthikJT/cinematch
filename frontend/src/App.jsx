import { useEffect, useMemo, useState } from "react";
import { api } from "./api";
import Nav from "./components/Nav";
import Hero from "./components/Hero";
import Row from "./components/Row";
import MovieModal from "./components/MovieModal";
import ProfilePicker from "./components/ProfilePicker";
import "./App.css";

const FEATURED_GENRES = ["Action", "Comedy", "Drama", "Sci-Fi", "Animation", "Thriller", "Romance"];

export default function App() {
  const [status, setStatus] = useState("loading"); // loading | ready | offline
  const [scrolled, setScrolled] = useState(false);
  const [query, setQuery] = useState("");
  const [searchResults, setSearchResults] = useState([]);

  const [trending, setTrending] = useState([]);
  const [popular, setPopular] = useState([]);
  const [genreRows, setGenreRows] = useState([]);

  const [users, setUsers] = useState([]);
  const [profile, setProfile] = useState(null);
  const [showPicker, setShowPicker] = useState(false);
  const [recommendations, setRecommendations] = useState([]);
  const [topRated, setTopRated] = useState([]);
  const [becauseRows, setBecauseRows] = useState([]);

  const [activeMovie, setActiveMovie] = useState(null);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 24);
    window.addEventListener("scroll", onScroll);
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    api.health()
      .then(() => setStatus("ready"))
      .catch(() => setStatus("offline"));
  }, []);

  useEffect(() => {
    if (status !== "ready") return;
    api.trending(20).then(setTrending);
    api.popular(20).then(setPopular);
    api.users(30).then(setUsers);
    Promise.all(FEATURED_GENRES.map((g) => api.byGenre(g, 16).then((movies) => ({ genre: g, movies }))))
      .then((rows) => setGenreRows(rows.filter((r) => r.movies.length > 0)));
  }, [status]);

  useEffect(() => {
    if (!query.trim()) {
      setSearchResults([]);
      return;
    }
    const t = setTimeout(() => {
      api.search(query, 24).then(setSearchResults);
    }, 250);
    return () => clearTimeout(t);
  }, [query]);

  const pickProfile = (u) => {
    setProfile(u);
    setShowPicker(false);
    api.recommendationsFor(u.id, 20).then(setRecommendations);
    api.topRatedFor(u.id, 20).then(setTopRated);
    api.becauseYouLiked(u.id).then(setBecauseRows);
  };

  const heroMovie = useMemo(() => {
    if (profile && recommendations.length > 0) return recommendations[0];
    if (popular.length > 0) return popular[0];
    return null;
  }, [profile, recommendations, popular]);

  const heroTagline = profile
    ? `Top pick for Viewer ${profile.id}`
    : "Highest rated in the catalog";

  if (status === "loading") {
    return (
      <div className="boot">
        <div className="boot__reel" />
        <p>Starting the projector…</p>
      </div>
    );
  }

  if (status === "offline") {
    return (
      <div className="boot boot--error">
        <h1>CineMatch can't reach its API</h1>
        <p>
          The backend isn't responding at <code>{import.meta.env.VITE_API_URL || "http://localhost:8000"}</code>.
        </p>
        <p className="boot__hint">
          Run <code>uvicorn main:app --reload</code> inside <code>backend/</code>, then reload this page.
        </p>
      </div>
    );
  }

  const isSearching = query.trim().length > 0;

  return (
    <div className="app">
      <Nav
        query={query}
        setQuery={setQuery}
        profile={profile}
        onOpenProfiles={() => setShowPicker(true)}
        scrolled={scrolled}
      />

      {!isSearching && <Hero movie={heroMovie} tagline={heroTagline} onMoreInfo={setActiveMovie} />}

      <main className={`app__rows ${isSearching ? "app__rows--search" : ""}`}>
        {isSearching ? (
          <Row title={`Results for "${query}"`} movies={searchResults} onSelect={setActiveMovie} />
        ) : (
          <>
            {profile && (
              <>
                <Row
                  title="Recommended For You"
                  subtitle={`built from ${profile.ratingCount.toLocaleString()} of your ratings`}
                  movies={recommendations}
                  onSelect={setActiveMovie}
                  showMatch
                />
                {becauseRows.map((row) => (
                  <Row
                    key={row.seed.id}
                    title={`Because you loved ${row.seed.title}`}
                    movies={row.movies}
                    onSelect={setActiveMovie}
                  />
                ))}
                <Row title="Your Top Rated" movies={topRated} onSelect={setActiveMovie} />
              </>
            )}

            <Row title="Trending Now" subtitle="most-rated in the catalog" movies={trending} onSelect={setActiveMovie} />
            <Row title="Critically Acclaimed" subtitle="highest average rating" movies={popular} onSelect={setActiveMovie} />

            {genreRows.map((r) => (
              <Row key={r.genre} title={r.genre} movies={r.movies} onSelect={setActiveMovie} />
            ))}
          </>
        )}
      </main>

      {activeMovie && (
        <MovieModal movie={activeMovie} onClose={() => setActiveMovie(null)} onSelect={setActiveMovie} />
      )}

      {showPicker && (
        <ProfilePicker users={users} onPick={pickProfile} onClose={() => setShowPicker(false)} />
      )}

      <footer className="app__footer">
        Hybrid recommender · item-based collaborative filtering + genre content similarity ·
        built on the MovieLens dataset
      </footer>
    </div>
  );
}
