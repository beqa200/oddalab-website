// The floor one can walk on (walk/floor.json, made by blender/tbilisi/walkmesh_pack.py): a grid of small squares, free where a
// person fits. From it: how far the nearest thing is, so that one slides along it and does not stick; the way to a point that
// was clicked; and whether one sees from here to there.
const INF = 1e9;
const bytes = async (s) => new Uint8Array(await new Response(new Blob([Uint8Array.from(atob(s), (c) => c.charCodeAt(0))]).stream().pipeThrough(new DecompressionStream('deflate'))).arrayBuffer());
const bits = (b, w, h) => { const row = (w + 7) >> 3, a = new Uint8Array(w * h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) a[y * w + x] = (b[y * row + (x >> 3)] >> (7 - (x & 7))) & 1; return a; };
// the distance from every square to the nearest one that is set (Felzenszwalb and Huttenlocher), in squares
function away(set, w, h) {
  const f = new Float64Array(Math.max(w, h)), d = new Float64Array(w * h), v = new Int32Array(f.length), z = new Float64Array(f.length + 1);
  const line = (n, get, put) => { for (let i = 0; i < n; i++) f[i] = get(i); let k = 0; v[0] = 0; z[0] = -INF; z[1] = INF; for (let q = 1; q < n; q++) { let s; do { const r = v[k]; s = (f[q] + q * q - f[r] - r * r) / (2 * q - 2 * r); } while (s <= z[k] && --k > -1); k++; v[k] = q; z[k] = s; z[k + 1] = INF; } k = 0; for (let q = 0; q < n; q++) { while (z[k + 1] < q) k++; const r = v[k]; put(q, (q - r) ** 2 + f[r]); } };
  for (let i = 0; i < d.length; i++) d[i] = set[i] ? 0 : 1e7; for (let x = 0; x < w; x++) line(h, (y) => d[y * w + x], (y, n) => { d[y * w + x] = n; }); for (let y = 0; y < h; y++) line(w, (x) => d[y * w + x], (x, n) => { d[y * w + x] = n; });
  return Float32Array.from(d, Math.sqrt);
}
export async function createFloor(j) {
  const { x: X, y: Y, g: G, w: W, h: H } = j, free = bits(await bytes(j.free), W, H), wall = j.wall ? bits(await bytes(j.wall), W, H) : null, out = away(free.map((v) => 1 - v), W, H), into = away(free, W, H), room = new Float32Array(W * H);
  for (let i = 0; i < room.length; i++) room[i] = (free[i] ? out[i] - 0.5 : 0.5 - into[i]) * G;              // metres to the edge of what is free; less than nothing beyond it
  const cell = (x, y) => [Math.floor((x - X) / G), Math.floor((y - Y) / G)], mid = (i) => [X + (i % W + 0.5) * G, Y + (Math.floor(i / W) + 0.5) * G];
  function at(x, y) { const u = Math.min(W - 1.001, Math.max(0, (x - X) / G - 0.5)), v = Math.min(H - 1.001, Math.max(0, (y - Y) / G - 0.5)), i = Math.floor(u), k = Math.floor(v), a = u - i, b = v - k, o = k * W + i; return (room[o] * (1 - a) + room[o + 1] * a) * (1 - b) + (room[o + W] * (1 - a) + room[o + W + 1] * a) * b; }
  const slope = (x, y) => { const e = G * 0.75, a = at(x + e, y) - at(x - e, y), b = at(x, y + e) - at(x, y - e), l = Math.hypot(a, b) || 1; return [a / l, b / l]; };
  // a step from p: where it would lead into a thing, along that thing instead
  function step([x, y], dx, dy) { const n = Math.max(1, Math.ceil(Math.hypot(dx, dy) / (G * 0.5))); for (let s = 0; s < n; s++) { let a = x + dx / n, b = y + dy / n; for (let t = 0; t < 4; t++) { const d = at(a, b); if (d >= 0) break; const [u, v] = slope(a, b); a -= u * d * 1.02; b -= v * d * 1.02; } if (at(a, b) < -0.004) break; x = a; y = b; } return [x, y]; }
  // the free square nearest to a point; null if there is none within r metres
  function near(x, y, r = 1.6) { const [i, k] = cell(x, y); if (free[k * W + i] && i >= 0 && i < W) return [x, y]; let best = null, d = r / G; const R = Math.ceil(d); for (let b = Math.max(0, k - R); b <= Math.min(H - 1, k + R); b++) for (let a = Math.max(0, i - R); a <= Math.min(W - 1, i + R); a++) if (free[b * W + a]) { const l = Math.hypot(a - i, b - k); if (l < d) { d = l; best = b * W + a; } } return best === null ? null : mid(best); }
  const along = (map, [x0, y0], [x1, y1], t) => { const n = Math.ceil(Math.hypot(x1 - x0, y1 - y0) / (G * 0.5)) || 1; for (let s = 0; s <= n; s++) if (!t(x0 + (x1 - x0) * s / n, y0 + (y1 - y0) * s / n)) return false; return true; };
  const open = (a, b, least = 0) => along(free, a, b, (x, y) => at(x, y) >= least), sees = (a, b) => !wall || along(wall, a, b, (x, y) => { const [i, k] = cell(x, y); return i < 0 || k < 0 || i >= W || k >= H || !wall[k * W + i]; });
  // the way from a to b round the furniture, rather through the middle of a passage than along its edge (A*), pulled straight afterwards
  const S = 3, w = Math.ceil(W / S), h = Math.ceil(H / S), big = (i) => [X + (i % w * S + S / 2) * G, Y + (Math.floor(i / w) * S + S / 2) * G];
  function way(a, b) {
    b = near(...b, 3); if (!b) return null; if (open(a, b, 0.03)) return [a, b]; const spot = ([x, y]) => { const [i, k] = cell(x, y); let best = -1, d = INF; for (let u = -2; u <= 2; u++) for (let v = -2; v <= 2; v++) { const p = Math.floor(i / S) + u, q = Math.floor(k / S) + v; if (p < 0 || q < 0 || p >= w || q >= h) continue; const c = big(q * w + p), l = Math.hypot(c[0] - x, c[1] - y); if (at(...c) >= 0 && l < d && open([x, y], c)) { d = l; best = q * w + p; } } return best; };
    const s = spot(a), e = spot(b); if (s < 0 || e < 0) return null; const cost = new Float32Array(w * h).fill(INF), from = new Int32Array(w * h).fill(-1), done = new Uint8Array(w * h), q = [], ahead = (i) => Math.hypot(i % w - e % w, Math.floor(i / w) - Math.floor(e / w)), put = (i, c) => { q.push([c, i]); let n = q.length - 1; while (n) { const p = (n - 1) >> 1; if (q[p][0] <= q[n][0]) break; [q[p], q[n]] = [q[n], q[p]]; n = p; } };
    const take = () => { const t = q[0], l = q.pop(); if (q.length) { q[0] = l; let n = 0; for (;;) { let c = 2 * n + 1; if (c >= q.length) break; if (c + 1 < q.length && q[c + 1][0] < q[c][0]) c++; if (q[n][0] <= q[c][0]) break; [q[c], q[n]] = [q[n], q[c]]; n = c; } } return t[1]; };
    cost[s] = 0; put(s, ahead(s)); while (q.length) { const i = take(); if (i === e) break; if (done[i]) continue; done[i] = 1; const x = i % w, y = Math.floor(i / w); for (let u = -1; u <= 1; u++) for (let v = -1; v <= 1; v++) { if (!u && !v) continue; const p = x + u, r = y + v; if (p < 0 || r < 0 || p >= w || r >= h) continue; const n = r * w + p, d = at(...big(n)); if (d < 0) continue; const c = cost[i] + Math.hypot(u, v) * (1 + 1.6 * Math.max(0, 1 - d / 0.3)); if (c < cost[n]) { cost[n] = c; from[n] = i; put(n, c + ahead(n)); } } }
    if (from[e] < 0 && e !== s) return null; const P = [b]; for (let i = e; i >= 0; i = from[i]) P.unshift(big(i)); P.unshift(a); const L = [a]; let i = 0; while (i < P.length - 1) { let k = P.length - 1; while (k > i + 1 && !open(P[i], P[k], Math.min(0.12, Math.max(0, Math.min(at(...P[i]), at(...P[k])))))) k--; L.push(P[k]); i = k; } return L;
  }
  return { at, step, near, open, sees, way, free, W, H, G, X, Y };
}
