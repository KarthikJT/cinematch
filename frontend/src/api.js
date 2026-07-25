const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function get(path) {
  const res = await fetch(`${BASE}${path}`);
  if (!res.ok) throw new Error(`API error ${res.status}: ${path}`);
  return res.json();
}

export const api = {
  health: () => get("/api/health"),
  genres: () => get("/api/genres"),
  popular: (limit = 20) => get(`/api/movies/popular?limit=${limit}`),
  trending: (limit = 20) => get(`/api/movies/trending?limit=${limit}`),
  byGenre: (genre, limit = 20) =>
    get(`/api/movies/genre/${encodeURIComponent(genre)}?limit=${limit}`),
  search: (q, limit = 20) =>
    get(`/api/movies/search?q=${encodeURIComponent(q)}&limit=${limit}`),
  movie: (id) => get(`/api/movies/${id}`),
  similar: (id, limit = 20) => get(`/api/movies/${id}/similar?limit=${limit}`),
  users: (limit = 40) => get(`/api/users?limit=${limit}`),
  recommendationsFor: (userId, limit = 20) =>
    get(`/api/users/${userId}/recommendations?limit=${limit}`),
  topRatedFor: (userId, limit = 20) =>
    get(`/api/users/${userId}/top-rated?limit=${limit}`),
  becauseYouLiked: (userId) => get(`/api/users/${userId}/because-you-liked`),
};
