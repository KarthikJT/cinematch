import { useEffect, useState } from "react";
import { api } from "../api";
import { posterStyle, posterInitial } from "../utils/poster";
import PosterCard from "./PosterCard";
import "./MovieModal.css";

export default function MovieModal({ movie, onClose, onSelect }) {
  const [similar, setSimilar] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let alive = true;
    setLoading(true);
    api.similar(movie.id, 12).then((data) => {
      if (alive) {
        setSimilar(data);
        setLoading(false);
      }
    });
    return () => { alive = false; };
  }, [movie.id]);

  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <button className="modal__close" onClick={onClose} aria-label="Close">✕</button>

        <div className="modal__banner" style={posterStyle(movie)}>
          <span className="modal__banner-watermark" aria-hidden="true">{posterInitial(movie.title)}</span>
          <div className="modal__banner-scrim" />
          <div className="modal__banner-content">
            <h2 className="modal__title">{movie.title}</h2>
            <div className="modal__meta">
              <span className="modal__rating">★ {movie.avgRating.toFixed(1)}</span>
              {movie.year && <span>{movie.year}</span>}
              <span>{movie.ratingCount.toLocaleString()} ratings</span>
            </div>
            <div className="modal__genres">
              {movie.genres.map((g) => (
                <span key={g} className="modal__genre">{g}</span>
              ))}
            </div>
          </div>
        </div>

        <div className="modal__body">
          <h3 className="modal__section-title">More Like This</h3>
          {loading ? (
            <div className="modal__loading">Finding similar titles…</div>
          ) : similar.length === 0 ? (
            <div className="modal__loading">No close matches in the catalog yet.</div>
          ) : (
            <div className="modal__grid">
              {similar.map((m) => (
                <PosterCard key={m.id} movie={m} onSelect={onSelect} />
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
