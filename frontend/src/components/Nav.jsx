import "./Nav.css";

export default function Nav({ query, setQuery, profile, onOpenProfiles, scrolled }) {
  return (
    <header className={`nav ${scrolled ? "nav--scrolled" : ""}`}>
      <div className="nav__left">
        <div className="nav__logo" aria-label="CineMatch">
          <span className="nav__reel" aria-hidden="true">
            <span className="nav__reel-hole" />
            <span className="nav__reel-hole" />
            <span className="nav__reel-hole" />
          </span>
          CineMatch
        </div>
      </div>

      <div className="nav__right">
        <div className="nav__search">
          <svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <circle cx="11" cy="11" r="7" stroke="currentColor" strokeWidth="2" />
            <path d="M21 21L16.65 16.65" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
          </svg>
          <input
            type="text"
            placeholder="Search titles…"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            aria-label="Search movies"
          />
        </div>

        <button className="nav__profile" onClick={onOpenProfiles}>
          <span className="nav__avatar" style={{ background: profile ? profileColor(profile.id) : "var(--surface-hover)" }}>
            {profile ? String(profile.id).slice(-2) : "?"}
          </span>
          <span className="nav__profile-label">
            {profile ? `Viewer ${profile.id}` : "Choose a viewer"}
          </span>
        </button>
      </div>
    </header>
  );
}

function profileColor(id) {
  const hues = [355, 28, 190, 285, 40, 175];
  return `hsl(${hues[id % hues.length]} 55% 32%)`;
}
