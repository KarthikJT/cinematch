import { posterStyle } from "../utils/poster";
import "./Hero.css";

export default function Hero({ movie, onMoreInfo, tagline }) {
  if (!movie) return null;

  return (
    <section className="hero" style={posterStyle(movie)}>
      <div className="hero__scrim" />
      <div className="hero__content">
        {tagline && <div className="hero__eyebrow">{tagline}</div>}
        <h1 className="hero__title">{movie.title}</h1>
        <div className="hero__meta">
          <span className="hero__rating">★ {movie.avgRating.toFixed(1)}</span>
          {movie.year && <span>{movie.year}</span>}
          <span className="hero__votes">{movie.ratingCount.toLocaleString()} ratings</span>
        </div>
        <div className="hero__genres">
          {movie.genres.map((g) => (
            <span key={g} className="hero__genre">{g}</span>
          ))}
        </div>
        <div className="hero__actions">
          <button className="hero__btn hero__btn--primary" onClick={() => onMoreInfo(movie)}>
            ▸ More Info
          </button>
        </div>
      </div>
    </section>
  );
}
