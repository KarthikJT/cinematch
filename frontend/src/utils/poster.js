// We have no licensed poster images, so every movie gets a deterministic
// "generated film still": a genre-coded gradient plus a large translucent
// initial-letter watermark. Same movie always renders the same art.

const GENRE_HUES = {
  Action: 355,
  Adventure: 28,
  Animation: 190,
  Children: 45,
  Comedy: 40,
  Crime: 265,
  Documentary: 200,
  Drama: 210,
  Fantasy: 285,
  "Film-Noir": 220,
  Horror: 0,
  Musical: 320,
  Mystery: 250,
  Romance: 340,
  "Sci-Fi": 175,
  Thriller: 5,
  War: 20,
  Western: 35,
  IMAX: 195,
};

function hashInt(n) {
  let x = n ^ 0x9e3779b9;
  x = Math.imul(x ^ (x >>> 16), 0x85ebca6b);
  x = Math.imul(x ^ (x >>> 13), 0xc2b2ae35);
  x = x ^ (x >>> 16);
  return Math.abs(x);
}

export function posterStyle(movie) {
  const primaryGenre = movie.genres?.[0];
  const baseHue = GENRE_HUES[primaryGenre] ?? (hashInt(movie.id) % 360);
  const h = hashInt(movie.id);
  const hueShift = (h % 26) - 13;
  const hue = (baseHue + hueShift + 360) % 360;
  const hue2 = (hue + 34 + (h % 20)) % 360;

  return {
    background: `linear-gradient(150deg,
      hsl(${hue} 62% 16%) 0%,
      hsl(${hue} 48% 10%) 45%,
      hsl(${hue2} 55% 8%) 100%)`,
  };
}

export function posterInitial(title) {
  const cleaned = title.replace(/^(A|An|The)\s+/i, "").trim();
  return cleaned.charAt(0).toUpperCase();
}
