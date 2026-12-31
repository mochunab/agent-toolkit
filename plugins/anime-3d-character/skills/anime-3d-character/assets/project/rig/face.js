/* Face. Shapes come from the GLB (morph targets made by face.py); MOODS mixes them; Face.at() says how strong each shape is at a moment. */
const Face = (() => {
  const s = Math.sin, clamp = x => Math.min(1, Math.max(0, x)), ease = x => { x = clamp(x); return x * x * (3 - 2 * x) }, rnd = i => { const x = s(i * 127.1 + 11.7) * 43758.5453; return x - Math.floor(x) };
  const MOODS = {
    calm: {},
    smile: { smile: .85, squint: .30, browUp: .30 },
    laugh: { joyL: 1, joyR: 1, smile: 1, aa: .75, browUp: .75 },
    surprise: { wide: 1, browUp: 1, oh: 1 },
    sad: { browSad: 1, frown: 1, blinkL: .28, blinkR: .28, gazeY: -.55 },
    angry: { browAngry: 1.3, squint: .62, frown: 1 },
    wink: { blinkL: .06, joyR: 1, smile: 1, ih: .32, browUp: .45 },
    pout: { pout: 1, browAngry: .45, squint: .20, gazeX: .45 } };
  const VOWELS = ["aa", "ih", "ou", "ee", "oh"];
  /** Lids for one blink that starts at 0: shut in .07 s, a short rest, open in .16 s. */
  const lid = t => t < 0 || t > .28 ? 0 : t < .07 ? ease(t / .07) : t < .11 ? 1 : 1 - ease((t - .11) / .17);
  /** Blinks at uneven times, one in five of them double. One slot lasts 3.8 s. */
  const blink = t => { const i = Math.floor(t / 3.8), at = i * 3.8 + .5 + 2.6 * rnd(i), u = t - at; return Math.max(lid(u), rnd(i + 50) < .2 ? lid(u - .34) : 0) };
  /** Small jumps of the eyes; they rest between jumps. */
  const gaze = t => { const i = Math.floor(t / 1.7), k = ease((t - i * 1.7) / .06), p = j => rnd(j + 7) < .45 ? [0, 0] : [.5 * (rnd(j + 90) - .5), .24 * (rnd(j + 170) - .5)], a = p(i - 1), b = p(i); return [0, 1].map(x => a[x] + (b[x] - a[x]) * k) };
  /** Talking: syllables of uneven length, now and then a pause with closed lips. */
  const talk = t => { const o = {}, L = .17, put = j => { const u = (t - j * L) / L, k = clamp(1.15 - Math.abs(u - .5) * 1.25); if (k > 0 && rnd(j + 300) > .17) { const v = VOWELS[Math.floor(rnd(j + 400) * 5)]; o[v] = Math.max(o[v] || 0, ease(k) * (.45 + .35 * rnd(j + 500))) } }, i = Math.floor(t / L); for (let j = i - 1; j <= i + 1; j++) put(j); let sum = 0; for (const v in o) sum += o[v]; if (sum > .9) for (const v in o) o[v] *= .9 / sum; return o };
  /** mix: {mood: 0..1}. on: {blink, talk, gaze: 0..1, head: [turn, nod] the eyes keep looking ahead against it}. */
  const at = (t, mix, on = {}) => { const w = {}, add = (k, x) => w[k] = (w[k] || 0) + x; let m = 0; for (const k in mix) { m += mix[k]; for (const j in MOODS[k]) add(j, MOODS[k][j] * mix[k]) }
    if (on.talk) { const v = talk(t); for (const k of VOWELS) w[k] = (w[k] || 0) * (1 - on.talk) + (v[k] || 0) * on.talk }
    const g = gaze(t), h = on.head || [0, 0], c = (x, r) => Math.max(-r, Math.min(r, x)); add("gazeX", (on.gaze ?? 0) * g[0] - c(h[0] * 1.6, .7)); add("gazeY", (on.gaze ?? 0) * g[1] + c(h[1] * 1.2, .5));
    const b = blink(t) * (on.blink ?? 0); for (const S of ["L", "R"]) { const joy = clamp(w["joy" + S] || 0); w["joy" + S] = joy; w["blink" + S] = clamp(Math.max(w["blink" + S] || 0, b)) * (1 - joy); w["tuck" + S] = Math.max(ease((w["blink" + S] - .5) / .5), ease((joy - .5) / .5)) }
    const shut = Math.max(w.blinkL, w.joyL, w.blinkR, w.joyR), both = Math.min(w.blinkL + w.joyL, w.blinkR + w.joyR); for (const k of ["wide", "squint"]) if (w[k]) w[k] *= 1 - (k === "wide" ? both : shut); w.gazeX = c(w.gazeX, 1); w.gazeY = Math.max(-1, Math.min(.45, w.gazeY)); return w };
  /** The meshes that have shapes. J: the GLB's JSON, span(i, k): bytes of buffer view i as an array of kind k. apply(w) returns the meshes whose points moved. */
  const Mesh = (J, span) => { const list = [];
    J.meshes.forEach((m, i) => { const q = m.primitives[0]; if (!q.targets) return; const base = span(J.accessors[q.attributes.POSITION].bufferView, Float32Array); list.push({ i, base, now: Float32Array.from(base), last: "", shapes: q.targets.map((x, k) => { const a = J.accessors[x.POSITION].sparse; return { name: m.extras.targetNames[k], at: span(a.indices.bufferView, Uint32Array), by: span(a.values.bufferView, Float32Array) } }) }) });
    return { list, apply(w) { return list.filter(m => { const key = m.shapes.map(x => (w[x.name] || 0).toFixed(3)).join(); if (key === m.last) return false; m.last = key; m.now.set(m.base); for (const x of m.shapes) { const k = w[x.name] || 0; if (Math.abs(k) < .0005) continue; for (let i = 0; i < x.at.length; i++) { const p = x.at[i] * 3; m.now[p] += k * x.by[3 * i]; m.now[p + 1] += k * x.by[3 * i + 1]; m.now[p + 2] += k * x.by[3 * i + 2] } } return true }) } } };
  /** The ten-second face sample: one mood after another. */
  const PLAN = [["calm", 0], ["smile", 1.3], ["laugh", 2.6], ["surprise", 3.9], ["sad", 5.2], ["angry", 6.4], ["pout", 7.5], ["wink", 8.6]];
  const film = t => { const mix = {}; let left = 1; for (let i = PLAN.length - 1; i >= 0; i--) { const k = i ? ease((t - PLAN[i][1]) / .24) : 1; mix[PLAN[i][0]] = left * k; left *= 1 - k } return mix };
  return { at, MOODS, Mesh, film, blink, talk };
})();
if (typeof module !== "undefined") module.exports = Face;
