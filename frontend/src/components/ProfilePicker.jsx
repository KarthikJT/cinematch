import "./ProfilePicker.css";

export default function ProfilePicker({ users, onPick, onClose }) {
  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="picker" onClick={(e) => e.stopPropagation()}>
        <h2 className="picker__title">Who's watching?</h2>
        <p className="picker__subtitle">
          Each profile below is a real viewer history from the dataset — pick one to see
          recommendations built from their actual ratings.
        </p>
        <div className="picker__grid">
          {users.map((u) => (
            <button key={u.id} className="picker__card" onClick={() => onPick(u)}>
              <span className="picker__avatar" style={{ background: profileColor(u.id) }}>
                {String(u.id).slice(-2)}
              </span>
              <span className="picker__name">Viewer {u.id}</span>
              <span className="picker__count">{u.ratingCount.toLocaleString()} ratings</span>
              {u.topPicks.length > 0 && (
                <span className="picker__picks" title={u.topPicks.join(", ")}>
                  Loved {u.topPicks[0]}
                </span>
              )}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

function profileColor(id) {
  const hues = [355, 28, 190, 285, 40, 175];
  return `hsl(${hues[id % hues.length]} 55% 32%)`;
}
