import { useRef } from "react";
import PosterCard from "./PosterCard";
import "./Row.css";

export default function Row({ title, subtitle, movies, onSelect, showMatch = false }) {
  const scrollerRef = useRef(null);

  if (!movies || movies.length === 0) return null;

  const scrollBy = (dir) => {
    const el = scrollerRef.current;
    if (el) el.scrollBy({ left: dir * el.clientWidth * 0.85, behavior: "smooth" });
  };

  return (
    <section className="row">
      <div className="row__header">
        <h2 className="row__title">{title}</h2>
        {subtitle && <span className="row__subtitle">{subtitle}</span>}
      </div>
      <div className="row__track">
        <button className="row__nav row__nav--left" aria-label="Scroll left" onClick={() => scrollBy(-1)}>‹</button>
        <div className="row__scroller" ref={scrollerRef}>
          {movies.map((m) => (
            <PosterCard
              key={m.id}
              movie={m}
              onSelect={onSelect}
              matchPct={showMatch ? Math.min(99, Math.round(60 + m.avgRating * 8)) : undefined}
            />
          ))}
        </div>
        <button className="row__nav row__nav--right" aria-label="Scroll right" onClick={() => scrollBy(1)}>›</button>
      </div>
    </section>
  );
}
