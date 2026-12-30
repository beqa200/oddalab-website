// Where each floor of the house stands in the still picture of the floor selector: draws the outlines once, for src/draft/floors.json.
// Usage: node tools/floors.mjs
import fs from 'node:fs';
const house = JSON.parse(fs.readFileSync('src/film/house.json')), out = {};
for (const [kind, key, W, H] of [['wide', '023', 1792, 1008], ['tall', '017', 864, 1536]]) {
  const k = JSON.parse(fs.readFileSync(`public/film/${kind}/film.json`)).keys.find((x) => x.n === key), E = house.edges, L = house.levels;
  const see = (P) => { const d = [0, 1, 2].map((i) => P[i] - k.p[i]), dot = (o) => d[0] * k.r[o] + d[1] * k.r[o + 1] + d[2] * k.r[o + 2], z = -dot(6); return [W * (.5 + dot(0) / z / k.t[0] / 2), H * (.5 - dot(3) / z / k.t[1] / 2)]; };
  const run = (P, z) => { const Q = P.map(([x, y]) => see([x, y, z])); let a = 0, b = Q.length - 1; Q.forEach((q, i) => { if (q[0] < Q[a][0]) a = i; if (q[0] > Q[b][0]) b = i; }); return Q.slice(Math.min(a, b), Math.max(a, b) + 1); }, path = (Q) => Q.map((q) => q.map((v) => v.toFixed(1)).join(' ')).join('L');
  out[kind] = { box: `0 0 ${W} ${H}`, floors: [1, 2, 3, 4, 5].map((n) => { const low = run(E[Math.max(0, n - 2)], n === 1 ? .25 : L[n - 1] + .52), high = run(E[n === 1 ? 0 : Math.min(4, n - 1)], n === 5 ? L[5] - .2 : L[n] - .45); return { line: `M${path(low)}`, area: `M${path(low)}L${path(high.reverse())}Z` }; }) };
}
fs.writeFileSync('src/draft/floors.json', JSON.stringify(out)); console.log(fs.statSync('src/draft/floors.json').size, 'bytes');
