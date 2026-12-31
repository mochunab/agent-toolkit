/* Body motion: {bone name: [nod, turn, tilt]} in radians. Left and right mirror each other: turn and tilt change sign.
   MOVES (moves.js) holds the arm poses and the recorded walk. */
const Pose = ((MOVES, Act) => {
  const ease = x => { x = Math.min(1, Math.max(0, x)); return x * x * x * (x * (6 * x - 15) + 10) }, s = Math.sin, mix = (a, b, k) => a.map((x, i) => x + (b[i] - x) * k), SIDES = [["L_", 1], ["R_", -1]];
  const FINGERS = { Thumb: [[-.36, 0, 0], [-.20, 0, 0], [-.16, 0, 0]], Index: [[-.20, 0, -.05], [-.30, 0, 0], [-.16, 0, 0]], Middle: [[-.27, 0, 0], [-.36, 0, 0], [-.20, 0, 0]], Ring: [[-.34, 0, .05], [-.42, 0, 0], [-.23, 0, 0]], Little: [[-.38, 0, .10], [-.44, 0, 0], [-.24, 0, 0]] };
  /** Turning to `a` and staying there: keys are [time, value]. */
  const track = (t, k) => { let v = k[0][1]; for (let i = 1; i < k.length; i++) v += (k[i][1] - k[i - 1][1]) * ease((t - k[i - 1][0]) / (k[i][0] - k[i - 1][0])); return v };
  /** Standing: breath, a slow shift of weight, a glance. look, nod, tilt are where the head goes. */
  const stand = (t, look, nod, tilt) => { const br = s(t * 1.55), sway = .010 * s(t * .62), roll = .012 * s(t * .4), o = { Hips: [0, roll, sway], Spine: [.004 * br, .10 * look, -.6 * sway], Chest: [-.012 * br, .10 * look, -.7 * sway], Neck: [.006 * br + .35 * nod, .32 * look, .35 * tilt], Head: [.004 * br + .65 * nod + .010 * s(t * .9 + 1), .48 * look + .014 * s(t * .73), .65 * tilt + .010 * s(t * .51)] };
    for (const [S, m] of SIDES) { const ph = m > 0 ? 0 : 1.3, A = MOVES.stand; o[S + "Shoulder"] = [0, 0, m * (-.03 + .012 * br)]; o[S + "UpperArm"] = [A.UpperArm[0] + .012 * s(t * .8 + ph), m * A.UpperArm[1], m * (A.UpperArm[2] + .008 * br)]; o[S + "LowerArm"] = [A.LowerArm[0] + .02 * s(t * .7 + ph), m * A.LowerArm[1], m * A.LowerArm[2]]; o[S + "Hand"] = [A.Hand[0] + .02 * s(t * .6 + ph), m * A.Hand[1], m * A.Hand[2]];
      o[S + "UpperLeg"] = [0, -roll, -sway]; o[S + "LowerLeg"] = o[S + "Foot"] = o[S + "Toes"] = [0, 0, 0];
      for (const f in FINGERS) FINGERS[f].forEach((a, i) => o[S + f + (i + 1)] = [a[0] * (1 + .05 * s(t * .5 + ph + i)), m * a[1], m * a[2]]) }
    o.move = [0, 0, 0]; return o };
  const wave = (w, a) => w.map(c => { let v = c[0]; for (let h = 1; 2 * h < c.length; h++) v += c[2 * h] * Math.cos(h * a) + c[2 * h + 1] * s(h * a); return v });
  /** One moment of the walk; turn 0..1 is a double step, beginning when the left foot comes down. */
  const walk = turn => { const o = {}, a = turn * 2 * Math.PI; for (const k in MOVES.walk.waves) o[k] = wave(MOVES.walk.waves[k], a); return o };
  // --- the arm that waves: rotations as quaternions, so that it can go up in one round sweep
  const quat = ([x, y, z]) => { const a = Math.cos(x / 2), b = s(x / 2), c = Math.cos(y / 2), d = s(y / 2), e = Math.cos(z / 2), f = s(z / 2); return [c * a * e + d * b * f, c * b * e + d * a * f, d * a * e - c * b * f, c * a * f - d * b * e] };
  const angles = ([w, x, y, z]) => [Math.asin(Math.max(-1, Math.min(1, 2 * (w * x - y * z)))), Math.atan2(2 * (x * z + w * y), 1 - 2 * (x * x + y * y)), Math.atan2(2 * (x * y + w * z), 1 - 2 * (x * x + z * z))];
  const slerp = (a, b, k) => { let d = a.reduce((v, x, i) => v + x * b[i], 0), m = 1; if (d < 0) { d = -d; m = -1 } if (d > .9999) return a.map((x, i) => x + (m * b[i] - x) * k); const w = Math.acos(d), p = s(w * (1 - k)) / s(w), q = m * s(w * k) / s(w); return a.map((x, i) => p * x + q * b[i]) };
  const right = v => quat([v[0], -v[1], -v[2]]), JOINTS = ["UpperArm", "LowerArm", "Hand"], LAG = { UpperArm: 0, LowerArm: .35, Hand: .95 }, BEAT = 2 * Math.PI * 1.55;
  const RAISE = {}, SWING = {}; for (const b of JOINTS) { RAISE[b] = MOVES.raise_.map(k => right(k[b])); SWING[b] = MOVES.swing.map(k => right(k[b])) }
  /** Right arm on its way up. A curve pulled towards the two poses in between, not through them, so nothing jerks; it ends in the waving itself. */
  const hello = (o, { wave: h, up, swing, beat }) => { for (const b of JOINTS) { const e = swing * s(Math.max(0, beat * BEAT - LAG[b])), top = slerp(SWING[b][0], SWING[b][1], .5 + .5 * e), u = up[b]; let c = [quat(o["R_" + b]), RAISE[b][1], RAISE[b][2], top]; while (c.length > 1) c = c.slice(1).map((x, i) => slerp(c[i], x, u)); o["R_" + b] = angles(c[0]) }
    o.R_Hand[2] += .15 * swing * s(Math.max(0, beat * BEAT - 1.5)); o.R_Shoulder[2] -= .16 * h; o.Spine[2] += .022 * h; o.Chest[1] -= .035 * h; o.Neck[2] -= .02 * h; o.Head[2] -= .045 * h; for (const f in FINGERS) for (let i = 1; i < 4; i++) o["R_" + f + i] = o["R_" + f + i].map(x => x * (1 - .75 * up.Fingers)) };
  /** All of it together. on: {look, walk, wave} from 0 to 1, and from Act (act.js) where she is in the step and in the wave; without that she walks or waves steadily. */
  const at = (t, on) => { const m = on.look ?? 0, g = on.walk ?? 0, h = on.wave ?? 0, o = on.head ? stand(t, ...on.head) : stand(t, .55 * m * s(t * .9), .05 * m * s(t * .7), .06 * m * s(t * .55)); o.go = 0;
    if (g > 0) { const w = walk(on.turn ?? t / MOVES.walk.seconds); for (const k in w) o[k] = k === "Neck" || k === "Head" ? o[k].map((x, i) => x + w[k][i] * g) : mix(o[k], w[k], g); o.go = MOVES.walk.speed * g * (on.pace ?? 1) }
    if (h > 0) hello(o, on.up ? on : { wave: h, up: { UpperArm: h, LowerArm: h, Hand: h, Fingers: h }, swing: h, beat: t });
    return o };
  /** The ten-second sample: she stands, walks, stops and waves. The moments before are played through, so any time can be asked for. */
  const film = t => { const n = Math.max(0, Math.round(t * 120)); film.act ??= Act(); film.seen ??= []; for (let i = film.seen.length; i <= n; i++) { const u = i / 120; film.seen.push(film.act({ walk: u > 1.3 && u < 4.9, wave: u > 6.4 && u < 9.0 })) }
    return at(t, { ...film.seen[n], head: [track(t, [[0, 0], [3.0, 0], [3.8, .40], [4.8, .40], [5.7, 0], [6.6, 0], [7.3, -.10]]), 0, track(t, [[0, 0], [6.8, 0], [7.6, .07], [9.2, .07], [10, 0]])] }) };
  return { at, walk, film, idle: t => at(t, {}), look: (t, m = 1) => at(t, { look: m }) };
})(typeof MOVES !== "undefined" ? MOVES : require("./moves.js"), typeof Act !== "undefined" ? Act : require("./act.js"));
if (typeof module !== "undefined") module.exports = Pose;
