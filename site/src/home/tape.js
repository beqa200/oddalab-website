// The film as a video that is played by hand. Every eighth picture stands for itself (a key), the seven after it only say what
// changes. So any place is reached within eight pictures, in both directions, and the graphics card unpacks them all by
// itself: the page has nothing to do but to say which ones it wants next. What comes out goes straight into a texture.
export class Tape {
  // spec: { codec, size, every }; n: how many pictures; chunk(i): the packed picture i, if it is there; keep(i, frame): puts it on the card; has(i): is it there?
  constructor(spec, n, { chunk, keep, has, wake, fail }) { Object.assign(this, { spec, n, chunk, keep, has, wake, fail }); this.sent = new Map(); this.hand = new Map(); this.seq = 0; this.next = -1; this.at = 0; this.way = 1; this.speed = 0; this.ahead = 9; this.behind = 2; this.last = 0; this.bad = 0; this.dec = null; this.done = false; this.ms = 20; }
  static async able(spec) {
    if (typeof VideoDecoder !== 'function' || typeof EncodedVideoChunk !== 'function') return false; const c = { codec: spec.codec, codedWidth: spec.size[0], codedHeight: spec.size[1], optimizeForLatency: true };
    try { if (!(await VideoDecoder.isConfigSupported(c)).supported) return false; } catch { return false; } try { return (await VideoDecoder.isConfigSupported({ ...c, hardwareAcceleration: 'prefer-hardware' })).supported ? 'card' : 'page'; } catch { return 'page'; }
  }
  open() {
    this.next = -1; this.sent.clear(); const dec = this.dec = new VideoDecoder({ output: (f) => this.out(f), error: () => { if (this.dec !== dec) return; this.dec = null; this.sent.clear(); if (++this.bad > 4) { this.stop(); this.fail(); } else this.wake(); } });
    dec.configure({ codec: this.spec.codec, codedWidth: this.spec.size[0], codedHeight: this.spec.size[1], optimizeForLatency: true });
  }
  out(f) { const s = this.sent.get(f.timestamp), now = performance.now(); this.sent.delete(f.timestamp); this.last = now; if (s && !this.done) { this.bad = 0; this.ms += (Math.min(200, now - s.t) - this.ms) * 0.05; const d = (s.i - this.at) * this.way; if (!this.has(s.i) && !this.hand.has(s.i) && d <= (this.speed > 130 ? 4 * this.spec.every : this.ahead + 8) && d >= -this.behind - 8) { this.hand.set(s.i, f); f = null; this.give(3); this.wake(); } } f?.close(); this.pump(); }
  // Eight pictures can come at once, and each takes the card a millisecond: they are laid on it one by one, two in a frame, those that are needed first. The player has only a few places for pictures, so no more than a few wait here
  give(most, now = 0) { for (const i of [...this.hand.keys()].sort((a, b) => Math.abs(a - this.at) - Math.abs(b - this.at))) { const near = Math.abs(i - this.at) < 2; if (this.hand.size <= most && !(now-- > 0) && !near) break; const f = this.hand.get(i); this.hand.delete(i); this.keep(i, f); f.close(); } }
  // where the film is now, which way it goes, and how many pictures a second
  aim(p, way, speed) {
    this.at = Math.max(0, Math.min(this.n - 1, Math.floor(p))); this.way = way; this.speed = speed; this.give(3, 2); this.pump();
    // some players hold the last pictures back until more come: then they are asked to let them go
    if (this.sent.size && this.dec?.decodeQueueSize === 0 && performance.now() - this.last > 160 && !this.flushing) { this.flushing = true; this.next = -1; this.dec.flush().catch(() => {}).finally(() => { this.flushing = false; for (const [k, s] of this.sent) if (s.t < performance.now() - 400) this.sent.delete(k); this.wake(); }); }
  }
  there(i) { const k = i - i % this.spec.every; for (let j = k; j <= i; j++) if (!this.chunk(j)) return false; return true; }
  // the next picture that is missing round the place p. In very quick movement only the keys are taken
  missing() {
    const { at, way, n } = this, E = this.spec.every, coming = new Set([...this.sent.values()].map((s) => s.i)), ok = (i) => i >= 0 && i < n && !this.has(i) && !this.hand.has(i) && !coming.has(i) && this.there(i), base = way > 0 ? at : at + 1;
    if (this.speed > 130) { const k = way > 0 ? Math.ceil(at / E) * E : Math.floor((at + 1) / E) * E; for (let d = 0; d <= 3; d++) if (ok(k + d * E * way)) return k + d * E * way; return -1; }
    for (let d = 0; d <= this.ahead; d++) { const i = base + d * way; if (ok(i)) return i; if (d && d <= this.behind && ok(base - d * way)) return base - d * way; } return -1;
  }
  pump() {
    if (this.done || this.flushing) return; for (let t = 0; t < 12 && this.sent.size < 11; t++) {
      const i = this.missing(); if (i < 0) return; if (!this.dec || this.dec.state === 'closed') { try { this.open(); } catch { this.dec = null; if (++this.bad > 4) { this.stop(); this.fail(); } return; } }
      const E = this.spec.every, k = i - i % E, from = this.next > k && this.next <= i ? this.next : k; for (let j = from; j <= i; j++) { const stamp = ++this.seq * 1000; this.sent.set(stamp, { i: j, t: performance.now() }); if (this.sent.size === 1) this.last = performance.now(); try { this.dec.decode(new EncodedVideoChunk({ type: j % E ? 'delta' : 'key', timestamp: stamp, data: this.chunk(j) })); } catch { this.dec = null; this.sent.clear(); this.bad++; return; } this.next = j + 1; }
    }
  }
  stop() { this.done = true; try { if (this.dec && this.dec.state !== 'closed') this.dec.close(); } catch { /* it is gone already */ } this.dec = null; this.sent.clear(); for (const f of this.hand.values()) f.close(); this.hand.clear(); }
}
