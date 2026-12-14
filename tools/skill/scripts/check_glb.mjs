#!/usr/bin/env node
// Check a scroll-hero .glb against a performance budget. No dependencies.
//   node check_glb.mjs public/hero/scene.glb [--max-mb 5] [--max-tris 150000] [--max-draws 120] [--max-tex 2048]
// Prints what is inside (size, triangles, draw calls, materials, textures, the animation clip, the camera, the
// show_from / hide_from tags) and exits 1 when a budget is broken or the file can't drive a scroll scene.
import fs from 'node:fs';

const args = process.argv.slice(2);
const file = args.find((a) => !a.startsWith('--'));
const opt = (name, def) => { const i = args.indexOf('--' + name); return i >= 0 ? Number(args[i + 1]) : def; };
if (!file) { console.error('usage: node check_glb.mjs scene.glb [--max-mb 5] [--max-tris 150000] [--max-draws 120] [--max-tex 2048]'); process.exit(2); }
const BUDGET = { mb: opt('max-mb', 5), tris: opt('max-tris', 150000), draws: opt('max-draws', 120), tex: opt('max-tex', 2048) };

const buf = fs.readFileSync(file);
if (buf.readUInt32LE(0) !== 0x46546c67) { console.error('Not a .glb file'); process.exit(2); }
let off = 12, json = null, bin = null;
while (off < buf.length) {
  const len = buf.readUInt32LE(off), type = buf.readUInt32LE(off + 4), data = buf.subarray(off + 8, off + 8 + len);
  if (type === 0x4e4f534a) json = JSON.parse(data.toString('utf8')); else if (type === 0x004e4942) bin = data;
  off += 8 + len;
}
const g = json, acc = g.accessors || [];
let tris = 0, draws = 0;
const nodeMesh = (g.nodes || []).filter((n) => n.mesh !== undefined);
for (const n of nodeMesh) for (const p of g.meshes[n.mesh].primitives) {
  draws++;
  const count = p.indices !== undefined ? acc[p.indices].count : acc[p.attributes.POSITION].count;
  tris += (p.mode === undefined || p.mode === 4) ? count / 3 : 0;
}
function imageSize(img) {       // PNG / JPEG / WebP dimensions from the embedded bytes
  if (img.bufferView === undefined || !bin) return null;
  const bv = g.bufferViews[img.bufferView], b = bin.subarray(bv.byteOffset || 0, (bv.byteOffset || 0) + bv.byteLength);
  if (b[0] === 0x89 && b[1] === 0x50) return { w: b.readUInt32BE(16), h: b.readUInt32BE(20), bytes: b.length };
  if (b.toString('ascii', 0, 4) === 'RIFF') {
    const k = b.toString('ascii', 12, 16);
    if (k === 'VP8X') return { w: 1 + b.readUIntLE(24, 3), h: 1 + b.readUIntLE(27, 3), bytes: b.length };
    if (k === 'VP8 ') return { w: b.readUInt16LE(26) & 0x3fff, h: b.readUInt16LE(28) & 0x3fff, bytes: b.length };
    if (k === 'VP8L') { const v = b.readUInt32LE(21); return { w: 1 + (v & 0x3fff), h: 1 + ((v >> 14) & 0x3fff), bytes: b.length }; }
  }
  if (b[0] === 0xff && b[1] === 0xd8) {
    let i = 2;
    while (i < b.length) { const m = b[i + 1], l = b.readUInt16BE(i + 2); if (m >= 0xc0 && m <= 0xcf && m !== 0xc4 && m !== 0xc8 && m !== 0xcc) return { w: b.readUInt16BE(i + 7), h: b.readUInt16BE(i + 5), bytes: b.length }; i += 2 + l; }
  }
  return { w: 0, h: 0, bytes: b.length };
}
const images = (g.images || []).map((im, i) => ({ name: im.name || `image ${i}`, ...(imageSize(im) || { w: 0, h: 0, bytes: 0, external: im.uri }) }));
const anims = (g.animations || []).map((a) => ({ name: a.name, channels: a.channels.length, start: Math.min(...a.samplers.map((s) => acc[s.input].min[0])), end: Math.max(...a.samplers.map((s) => acc[s.input].max[0])) }));
const cams = (g.nodes || []).filter((n) => n.camera !== undefined).map((n) => ({ node: n.name, ...(g.cameras[n.camera].perspective || {}) }));
const tagged = (g.nodes || []).filter((n) => n.extras && (n.extras.show_from || n.extras.hide_from)).map((n) => `${n.name}${n.extras.show_from ? ' show_from=' + n.extras.show_from : ''}${n.extras.hide_from ? ' hide_from=' + n.extras.hide_from : ''}`);
const mb = buf.length / 1e6, fails = [], notes = [];
const camAnimated = (g.animations || []).some((a) => a.channels.some((c) => { let n = c.target.node; const isCamOrParent = (id) => g.nodes[id].camera !== undefined || (g.nodes[id].children || []).some(isCamOrParent); return isCamOrParent(n); }));

console.log(`${file}: ${mb.toFixed(2)} MB`);
console.log(`  meshes: ${nodeMesh.length} nodes, ${draws} draw calls, ${Math.round(tris).toLocaleString('en')} triangles, ${(g.materials || []).length} materials`);
console.log(`  textures: ${images.length}${images.length ? ' (' + images.map((i) => `${i.name} ${i.w}x${i.h} ${(i.bytes / 1e3).toFixed(0)} kB`).join(', ') + ')' : ''}`);
console.log(`  animation: ${anims.map((a) => `"${a.name}" ${a.start.toFixed(2)}-${a.end.toFixed(2)} s, ${a.channels} channels`).join('; ') || 'none'}`);
console.log(`  camera: ${cams.map((c) => `${c.node} yfov ${(c.yfov * 180 / Math.PI).toFixed(1)}°`).join('; ') || 'none'}`);
console.log(`  extensions: ${(g.extensionsUsed || []).join(', ') || 'none'}`);
if (tagged.length) console.log(`  stop tags: ${tagged.join('; ')}`);

if (mb > BUDGET.mb) fails.push(`file is ${mb.toFixed(1)} MB, budget ${BUDGET.mb} MB (compress textures to WebP/KTX2, Draco or meshopt the meshes, drop unseen geometry)`);
if (tris > BUDGET.tris) fails.push(`${Math.round(tris).toLocaleString('en')} triangles, budget ${BUDGET.tris.toLocaleString('en')}`);
if (draws > BUDGET.draws) fails.push(`${draws} draw calls, budget ${BUDGET.draws} (join static meshes that share a material)`);
for (const i of images) if (Math.max(i.w, i.h) > BUDGET.tex) fails.push(`texture ${i.name} is ${i.w}x${i.h}, budget ${BUDGET.tex}`);
if (!cams.length) fails.push('no camera in the file: export with cameras on (the export script does)');
if (!anims.length) fails.push('no animation in the file: the scroll has nothing to scrub');
else {
  if (anims.length > 1) notes.push(`${anims.length} animation clips: the rig plays them all on one clock, but exporting in Scene mode (one clip) keeps their timing aligned`);
  if (anims.some((a) => a.start > 0.05)) notes.push('an animation does not start at 0 s: export with "slide to zero" so stops.json lines up');
  if (cams.length && !camAnimated) fails.push('the camera is not animated in the exported clip');
}
if ((g.extensionsUsed || []).includes('KHR_draco_mesh_compression')) notes.push('Draco-compressed: give the rig a dracoPath');
for (const n of notes) console.log('  note: ' + n);
for (const f of fails) console.log('  FAIL: ' + f);
console.log(fails.length ? `  ${fails.length} problem(s)` : '  OK');
process.exit(fails.length ? 1 : 0);
