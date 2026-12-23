// Shared by every engine: canvas, easing, beat clock, captions, chips. Pure functions of time.
const PAL = {
  night: { bg: '#0c1733', bg2: '#13224a', ink: '#ffffff', land: '#f3ead2', line: '#0c1733', dim: '#8fa0c8' },
  paper: { bg: '#cfe3e6', bg2: '#bcd6da', ink: '#1b1f2a', land: '#fff8e6', line: '#5b6270', dim: '#6d7a86' },
  dusk: { bg: '#23283a', bg2: '#2e354b', ink: '#fff6e5', land: '#d9cdb4', line: '#23283a', dim: '#9aa2b8' },
};
const HUE = { orange: '#f9581c', blue: '#2f7bff', green: '#19b36b', yellow: '#ffc21a', red: '#e23b3b', teal: '#12b5b0', white: '#ffffff', grey: '#8b93a5', brown: '#8a5a35', black: '#1a1d26', steel: '#b9c2cf', gold: '#d9a441', cream: '#f3ead2' };
const hue = (c, d = 'orange') => HUE[c] || c || HUE[d];
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, t) => a + (b - a) * t;
const seg = (t, a, b) => clamp((t - a) / (b - a || 1e-6));
const ease = x => x * x * (3 - 2 * x);
const pop = x => x >= 1 ? 1 : 1 - Math.pow(2, -9 * x) * Math.cos(x * 7);
function rng(seed) { let s = seed >>> 0 || 1; return () => { s = Math.imul(s ^ s >>> 15, 1 | s); s ^= s + Math.imul(s ^ s >>> 7, 61 | s); return ((s ^ s >>> 14) >>> 0) / 4294967296; }; }

const out = document.createElement('canvas'), g = out.getContext('2d');
let W, H, S, story, beats, start = [], total = 0, theme;

async function begin(st, secs, w, h) {
  story = st; W = out.width = w; H = out.height = h; S = Math.min(w, h) / 1080;
  theme = PAL[st.look || 'night']; if (!theme) throw new Error(`look "${st.look}" is not one of ${Object.keys(PAL).join(', ')}`);
  let at = 0; beats = st.beats.map((b, i) => { const o = { ...b, i, t0: at, sec: secs[i] }; at += secs[i]; return o; }); total = at;
  await document.fonts.load('800 40px Inter'); await document.fonts.load('600 40px Inter');
}
const beatAt = t => { let b = beats[0]; for (const x of beats) if (t >= x.t0) b = x; return b; };
const font = (px, w = 800) => { g.font = `${w} ${px * S}px Inter, sans-serif`; };

function chip(text, x, y, { size = 44, fill = '#fff', ink = '#14161f', a = 1, align = 'center' } = {}) {
  g.save(); g.globalAlpha *= a; font(size); const w = g.measureText(text).width + size * 1.1 * S, h = size * 1.75 * S;
  const m = 24 * S, left = clamp(align === 'left' ? x : x - w / 2, m, Math.max(m, W - w - m));
  g.fillStyle = 'rgba(0,0,0,.28)'; g.beginPath(); g.roundRect(left + 4 * S, y - h / 2 + 7 * S, w, h, 14 * S); g.fill();
  g.fillStyle = fill; g.beginPath(); g.roundRect(left, y - h / 2, w, h, 14 * S); g.fill();
  g.fillStyle = ink; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(text, left + w / 2, y + size * .04 * S); g.restore();
  return { left, w, h };
}
function wrap(text, max) { const lines = []; let l = ''; for (const w of text.split(' ')) { const n = l ? l + ' ' + w : w; if (g.measureText(n).width > max && l) { lines.push(l); l = w; } else l = n; } lines.push(l); return lines; }

// captions: up to 4 words at a time, timed by letters inside the beat
function captions(t) {
  if (story.captions === false) return; const b = beatAt(t); if (!b.say) return;
  const parts = []; let p = []; for (const w of b.say.split(/\s+/)) { p.push(w); if (p.length === 4 || /[.,!?;:]$/.test(w) && p.length > 1) { parts.push(p.join(' ')); p = []; } } if (p.length) parts.push(p.join(' '));
  const all = parts.reduce((n, x) => n + x.length + 3, 0), span = Math.max(b.sec - (b.i === beats.length - 1 ? .7 : .15), .5); let at = b.t0, now = null, t0 = 0;
  for (const x of parts) { if (t >= at) { now = x; t0 = at; } at += span * (x.length + 3) / all; }
  if (!now) return; g.save(); font(66); g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round';
  const lines = wrap(now, W * .8), k = lerp(.9, 1, pop(seg(t, t0, t0 + .22))), y0 = H * (H > W ? .775 : .87);
  g.translate(W / 2, y0); g.scale(k, k);
  lines.forEach((l, i) => { const y = (i - (lines.length - 1) / 2) * 80 * S; g.lineWidth = 18 * S; g.strokeStyle = '#0a0d18'; g.strokeText(l, 0, y); g.fillStyle = '#fff'; g.fillText(l, 0, y); }); g.restore();
}
// top of the frame: opening title, year counter, big fact
function header(t) {
  const b = beatAt(t), top = H * (H > W ? .1 : .1);
  if (story.title && b.i === 0) { g.save(); font(78); g.textAlign = 'center'; g.textBaseline = 'middle'; g.lineJoin = 'round'; const a = ease(seg(t, 0, .25)) * (1 - ease(seg(t, b.sec - .3, b.sec))); g.globalAlpha = Math.max(a, t < .04 ? 1 : a); const L = wrap(story.title, W * .86); L.forEach((l, i) => { g.strokeStyle = '#0a0d18'; g.lineWidth = 20 * S; g.strokeText(l, W / 2, top + i * 92 * S); g.fillStyle = '#fff'; g.fillText(l, W / 2, top + i * 92 * S); }); g.restore(); }
  const withYear = beats.filter(x => x.year != null && x.i <= b.i), y = withYear.at(-1);
  if (y && !(story.title && b.i === 0)) { const prev = withYear.at(-2), k = ease(seg(t, y.t0, y.t0 + Math.min(1.2, y.sec * .6))), v = Math.round(lerp(prev ? prev.year : y.year, y.year, k)); chip(v < 0 ? `${-v} BC` : String(v), W / 2, top, { size: 62 }); }
  if (b.fact) { const k = pop(seg(t, b.t0 + .5, b.t0 + .9)); if (k > 0) { g.save(); g.translate(W / 2, H * (H > W ? .665 : .74)); g.scale(k, k); g.translate(-W / 2, 0); chip(b.fact, W / 2, 0, { size: 58, fill: HUE.orange, ink: '#fff' }); g.restore(); } }
}
