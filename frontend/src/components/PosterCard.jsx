import { posterStyle, posterInitial } from "../utils/poster";
import "./PosterCard.css";

export default function PosterCard({ movie, onSelect, matchPct }) {
  const hasPoster = Boolean(movie.posterUrl);

  return (
    <button
      className="poster-card"
      onClick={() => onSelect(movie)}
      style={hasPoster ? undefined : posterStyle(movie)}
    >
      {hasPoster ? (
        <img
          className="poster-card__image"
          src={movie.posterUrl}
          alt={movie.title}
          loading="lazy"
        />
      ) : (
        <>
          <span className="poster-card__sprocket poster-card__sprocket--left" aria-hidden="true" />
          <span className="poster-card__sprocket poster-card__sprocket--right" aria-hidden="true" />
          <span className="poster-card__watermark" aria-hidden="true">{posterInitial(movie.title)}</span>
        </>
      )}

      <div className="poster-card__meta">
        {typeof matchPct === "number" && (
          <span className="poster-card__match">{matchPct}% match</span>
        )}
        <h3 className="poster-card__title">{movie.title}</h3>
        <div className="poster-card__sub">
          <span className="poster-card__rating">★ {movie.avgRating.toFixed(1)}</span>
          {movie.year && <span className="poster-card__year">{movie.year}</span>}
        </div>
        <div className="poster-card__genres">
          {movie.genres.slice(0, 2).map((g) => (
            <span key={g} className="poster-card__genre-tag">{g}</span>
          ))}
        </div>
      </div>
    </button>
  );
}