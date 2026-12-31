/* When things happen: starting and stopping the walk, raising and lowering the hand. Pose (pose.js) knows the shapes, Act the timing.
   Act() makes one actor; call it once per physics step with what she is asked to do and it answers with what Pose.at() needs. */
const Act = (STEP = 1 / 120) => {
  const clamp = x => Math.min(1, Math.max(0, x)), ease = x => { x = clamp(x); return x * x * x * (x * (6 * x - 15) + 10) }, near = (v, to, by) => v + Math.max(-by, Math.min(by, to - v));
  const CYCLE = 1.01, PASS = .30, BRAKE = .30, GATHER = .14;      // seconds of a double step; where in it one foot passes the other; how much of it she needs to stop; when the feet begin to come together
  const RISE = 1.05, FALL = 1.15, LATE = { UpperArm: 0, LowerArm: .07, Hand: .15, Fingers: .20 };      // the forearm and the hand follow the upper arm
  let turn = PASS, pace = 0, stop = null, legs = 0, arm = 0, speed = 0, swing = 0, sway = 0, beat = 0, look = null, soon = null; const past = new Float64Array(Math.ceil(.25 / STEP)); let n = 0;
  const ago = s => past[(n - 1 - Math.round(s / STEP) + 2 * past.length) % past.length];
  /** She never stops in the middle of a stride: she walks on until one foot is about to pass the other, slows down over that last step and sets the foot down beside it. */
  const walk = want => { if (want) { stop = null; pace = near(pace, 1, STEP / .45); legs = near(legs, 1, STEP / .40) }
    else if (legs > 0) { const need = BRAKE * pace * pace; if (stop === null) { stop = PASS + .5 * Math.ceil((turn + need - PASS) / .5 - 1e-9) } const left = stop - turn; if (left <= BRAKE) pace = Math.min(pace, Math.sqrt(Math.max(0, left / BRAKE))); if (left < GATHER) legs = near(legs, 0, STEP / .48) }
    turn += pace * STEP / CYCLE; if (stop !== null && turn >= stop) { turn = stop; pace = 0 } if (legs === 0 && !want) { turn %= 1; stop = null; pace = 0 } };
  /** The arm goes up and comes down in one sweep; the waving starts before it is all the way up and dies away as it comes down. */
  const wave = want => { speed += ((want ? 1 / RISE : -1 / FALL) - speed) * STEP / .06; arm = clamp(arm + speed * STEP); if (arm === 0 || arm === 1) speed = 0; past[n++ % past.length] = arm;
    sway += ((want && arm > .72 ? 1 : 0) - sway) * STEP / .10; swing += (sway - swing) * STEP / .10; beat = arm > .72 || swing > .01 ? beat + STEP : 0 };
  return want => { if (look === null) look = soon = want.look ?? 0; soon += ((want.look ?? 0) - soon) * .022; look += (soon - look) * .022; walk(!!want.walk); wave(!!want.wave);
    const up = {}; for (const k in LATE) up[k] = ease(ago(LATE[k])); return { look, walk: ease(legs), turn, pace, wave: ease(arm), up, swing, beat } };
};
if (typeof module !== "undefined") module.exports = Act;
