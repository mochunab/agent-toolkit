/* Film mode of the viewer: fixed time steps, two cameras side by side, every frame sent to film.py. */
window.FILM = async ({ cv, gl, rig, upload, paint, face, set }) => {
  const S = window.SHOT, W = S.width, H = S.height, ease = x => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x) }; cv.width = W; cv.height = H; rig.wind.on = 0; const act = S.on ? t => Pose.at(t, S.on) : Pose.film;
  for (let i = 0; i < 60; i++) rig.advance(1 / 30, () => act(0)); rig.restart();      // two seconds to settle before the first frame
  for (let f = 0; f < (S.only ? Math.max(...S.only) + 1 : S.seconds * S.fps); f++) {
    const t = f / S.fps, k = ease(t / S.seconds); rig.wind.on = t > .7 ? S.wind : 0; upload(rig.advance(f ? 1 / S.fps : 0, act)); face(S.face ? Array.isArray(S.face.shapes) ? S.face.shapes[f] || {} : S.face.shapes || Face.at(t, S.face.list ? { [S.face.list[f]]: S.face.k ?? 1 } : S.face.mix || Face.film(t), S.face.on || {}) : Face.at(t, {}, { blink: 1, gaze: 1 })); if (S.only && !S.only.includes(f)) continue;
    gl.disable(gl.SCISSOR_TEST); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); const n = S.views.length; S.views.forEach((v, i) => { set(v.yaw[0] + (v.yaw[1] - v.yaw[0]) * k, v.pitch, v.at, v.size); paint(Math.round(W * i / n), 0, Math.round(W / n), H) });
    const blob = await new Promise(r => cv.toBlob(r, "image/jpeg", .95)); await fetch(`/frame/${String(f).padStart(4, "0")}`, { method: "POST", body: blob }) }
  await fetch("/done", { method: "POST" }) };
