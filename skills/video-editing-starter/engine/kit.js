// kit.js: motion for one video. Everything on screen is a function of the film's time: no timers, no Math.random.
// scenes.js uses the helpers below. Times are seconds in the finished cut, or words that are said:
//   said("the second tip")  said("tip #2")  said("tip +0.3")  said("end -1")
const F = PLAN.fps[1] / PLAN.fps[0], W = PLAN.W, H = PLAN.H, END = PLAN.dur, C = STYLE.captions, CAM = STYLE.camera, MO = STYLE.motion;
const tl = gsap.timeline({ paused: true });
const $$ = (q) => (typeof q === "string" ? [...document.querySelectorAll(q)] : [q].flat());
const must = (q) => { const e = $$(q); if (!e.length) throw new Error("scenes.js: nothing in scenes.html matches " + q); return e; };
const plainWords = (s) => String(s).toLowerCase().replace(/’/g, "'").replace(/-/g, " ").replace(/[^\p{L}\p{N}_' ]/gu, "").split(" ").filter(Boolean);
const HEARD = PLAN.words.flatMap(([w, s]) => plainWords(w).map((x) => [x, s]));
function said(x) {
  if (typeof x === "number") return x;
  const m = x.trim().match(/^(.*?)(?:\s+#(\d+))?(?:\s+([+-][\d.]+))?$/), q = plainWords(m[1]), more = +(m[3] || 0); let n = +(m[2] || 1);
  if (m[1].trim().toLowerCase() === "end") return END + more;
  for (let i = 0; i + q.length <= HEARD.length; i++) if (q.every((w, k) => HEARD[i + k][0] === w) && --n === 0) return Math.max(0, HEARD[i][1] + more);
  throw new Error(`scenes.js: "${x}" is not said in this cut (see words.txt)`);
}
// a jump cut sits just before the first word of its line. A layout, a scene or a push timed on that word starts on the cut itself
const onCut = (t) => { const j = PLAN.jumps.find((j) => t - j > -0.06 && t - j < 0.3); return j === undefined ? t : j; };
const edge = (t) => Math.max(0, Math.round(t / F) * F - 0.002);          // just before a frame, so a change lands ON the frame
const mix = (a, b, k) => a + (b - a) * k, clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const curve = (name) => gsap.parseEase(name);
// drive: run fn(0..1) over a stretch of time. It is right on any frame, in any order.
function drive(t, d, fn, ease) { const o = { v: 0, get p() { return this.v; }, set p(x) { this.v = x; fn(x); } }; fn(0); tl.fromTo(o, { p: 0 }, { p: 1, duration: d, ease: ease || "none", immediateRender: false }, t); }

// ---------- graphics ----------
const FROM = { rise: { y: 46, opacity: 0 }, fall: { y: -46, opacity: 0 }, left: { x: -90, opacity: 0 }, right: { x: 90, opacity: 0 }, pop: { scale: 0.7, opacity: 0 }, blur: { filter: "blur(18px)", opacity: 0, scale: 0.97 }, fade: { opacity: 0 }, cut: { opacity: 0 } };
const REST = { x: 0, y: 0, scale: 1, opacity: 1 };
// show("#card", "tip", {how: "pop", d: .5, gap: .08})   gap = the wait between several of them
function show(q, t, o = {}) {
  const how = o.how || MO.in || "rise", from = FROM[how]; if (!from) throw new Error("show: how is one of " + Object.keys(FROM).join(", ")); t = edge(said(t));
  must(q).forEach((e, i) => { const a = t + i * (o.gap || 0); if (how === "cut") { gsap.set(e, { opacity: 0 }); tl.set(e, { opacity: 1 }, a); return; }
    const to = { ...REST, duration: o.d || MO.time || 0.45, ease: how === "pop" ? "back.out(1.35)" : o.ease || MO.easeIn || "power3.out", overwrite: "auto" };
    if (how === "blur") { to.filter = "blur(0px)"; to.ease = "power2.out"; }
    if (how === "pop") { delete from.opacity; gsap.set(e, { opacity: 0 }); tl.to(e, { opacity: 1, duration: 0.12, ease: "none" }, a); delete to.opacity; }
    tl.fromTo(e, { ...from }, { ...to, immediateRender: true }, a); });
}
// hide("#card", "next") leaves faster than it came
function hide(q, t, o = {}) { const how = o.how || "fade", to = { ...FROM[how] }; tl.to(must(q), { ...to, opacity: 0, duration: how === "cut" ? 0.001 : o.d || (MO.time || 0.45) * 0.55, ease: MO.easeOut || "power2.in", stagger: o.gap || 0 }, edge(said(t))); }
// move("#card", "bigger", {x: 0, y: -200, scale: 1.2}, .7)
const move = (q, t, to, d = 0.7, ease) => tl.to(must(q), { ...to, duration: d, ease: ease || MO.ease || "power3.inOut" }, edge(said(t)));
// scene("#s1", "first", "second"): a group that is on screen only between two moments. "end" = to the last frame
function scene(q, a, b) { const e = must(q), s = onCut(said(a)), z = onCut(said(b)); gsap.set(e, { opacity: 0 }); if (s <= F) gsap.set(e, { opacity: 1 }); else tl.set(e, { opacity: 1 }, edge(s)); if (z < END - F) tl.set(e, { opacity: 0 }, edge(z)); }
// draw("#path", "word", .6): a line draws itself (give the svg path pathLength="1")
const draw = (q, t, d = 0.6) => must(q).forEach((e) => { gsap.set(e, { strokeDasharray: "1 1", strokeDashoffset: 1 }); tl.to(e, { strokeDashoffset: 0, duration: d, ease: "power2.inOut" }, edge(said(t))); });
// count("#n", "forty", 0, 40, {d: .8, before: "$", after: "%"})
const count = (q, t, a, b, o = {}) => must(q).forEach((e) => { const dp = o.places ?? (String(b).split(".")[1] || "").length; drive(edge(said(t)), o.d || 0.8, (p) => { e.textContent = (o.before || "") + mix(a, b, p).toLocaleString("en-US", { minimumFractionDigits: dp, maximumFractionDigits: dp }) + (o.after || ""); }, "power2.out"); });
// typeOn("#q", "ask", 1.2): letters arrive as if typed
const typeOn = (q, t, d = 1) => must(q).forEach((e) => { const s = e.textContent; drive(edge(said(t)), d, (p) => { e.textContent = s.slice(0, Math.round(p * s.length)) || "\u200b"; }); });
// fill("#bar u", "half", .5): a bar fills to a share
const fill = (q, t, to, d = 0.7) => { const e = must(q); gsap.set(e, { scaleX: 0 }); tl.to(e, { scaleX: to, duration: d, ease: "power3.out" }, edge(said(t))); };
const shade = (q, t, to, d = 0.4) => tl.to(must(q), { opacity: to, duration: d, ease: "power1.inOut" }, edge(said(t)));

// ---------- the speaker: where they are in the frame ----------
// A layout is a box in shares of the frame: [x, y, width, height, corner px]. cap = height of the captions in it. More in style.json under layouts.
const TALL = H / W > 1.4, CAP = TALL ? C.y : C.y_wide ?? 0.86;
const LAY = { full: { box: [0, 0, 1, 1, 0] }, none: { box: [0, 1, 1, 1, 0] },
  ...(TALL ? { split: { box: [0, 0.5, 1, 0.5, 0], cap: 0.5 }, window: { box: [0.06, 0.56, 0.88, 0.4, 44], cap: 0.52 }, corner: { box: [0.68, 0.64, 0.28, 0.32, 28] } }
    : { split: { box: [0.5, 0, 0.5, 1, 0], capx: 0.75, capw: 0.44 }, window: { box: [0.56, 0.16, 0.38, 0.62, 28] }, corner: { box: [0.74, 0.64, 0.22, 0.3, 20] } }), ...(STYLE.layouts || {}) };
const PLACES = [{ t: -1, d: 0.01, name: STYLE.start_layout || "full" }], PUSH = [];
// layout("split", "here is how"): the speaker glides into another place in the frame
const layout = (name, t, d) => { if (!LAY[name]) throw new Error("layout: one of " + Object.keys(LAY).join(", ")); PLACES.push({ t: onCut(said(t)), d: d ?? CAM.move ?? 0.6, name }); };
// push("this matters", 1.12, .5): lean in on the speaker. push(t, 1) goes back
const push = (t, z, d) => PUSH.push({ t: onCut(said(t)), z, d: d ?? 0.5 });
const [PW, PH] = PLAN.plate, plate = document.querySelector("#plate"), room = document.querySelector("#speaker"), caps = document.querySelector("#caps");
const faceAt = (t) => { let f = PLAN.faces[0]; for (const x of PLAN.faces) if (x[0] <= t + 0.001) f = x; return [f[1], f[2], f[3]]; };
function speaker(t) {
  const io = curve(MO.ease || "power3.inOut"); let i = 0; PLACES.forEach((p, k) => { if (t >= p.t) i = k; });
  const b = LAY[PLACES[i].name], a = i ? LAY[PLACES[i - 1].name] : b, k = io(clamp((t - PLACES[i].t) / PLACES[i].d, 0, 1)), B = b.box.map((v, n) => mix(a.box[n], v, k));
  const r = [B[0] * W, B[1] * H, B[2] * W, B[3] * H], [fx, fy, fh] = faceAt(t);
  let z = 1; PLAN.jumps.forEach((j, n) => { const to = n % 2 ? 1 : CAM.punch, from = n % 2 ? CAM.punch : 1; if (t >= j - 0.001) z = mix(from, to, CAM.punch_time ? io(clamp((t - j) / CAM.punch_time, 0, 1)) : 1); });   // a punch in or out hides each jump cut
  PUSH.forEach((p, n) => { if (t >= p.t) z *= mix(n ? PUSH[n - 1].z : 1, p.z, io(clamp((t - p.t) / p.d, 0, 1))) / (n ? PUSH[n - 1].z : 1); });
  let last = 0; PLAN.jumps.forEach((j) => { if (t >= j) last = j; }); z *= 1 + (CAM.drift || 0) * clamp((t - last) / 8, 0, 1);
  const whole = (q) => (q.box[2] === 1 && q.box[3] === 1 ? 1 : 0), w = mix(whole(a), whole(b), k), fit = Math.max(r[2] / PW, r[3] / PH);
  const near = clamp((0.34 * r[3]) / (fh * PH * fit), 1, 2.4), cover = fit * mix(near, 1, w), s = cover * z;      // in a smaller box a wide shot moves in, so the face stays readable
  const tx = r[0] + r[2] * mix(0.5, (fx * PW * cover) / r[2], w), ty = r[1] + r[3] * mix(0.44, (fy * PH * cover) / r[3], w);   // full frame keeps the framing of the shot; a smaller box centres the face
  const x = clamp(tx - fx * PW * s, r[0] + r[2] - PW * s, r[0]), y = clamp(ty - fy * PH * s, r[1] + r[3] - PH * s, r[1]);
  plate.style.transform = `translate(${x.toFixed(2)}px,${y.toFixed(2)}px) scale(${s.toFixed(5)})`;
  room.style.clipPath = `inset(${r[1].toFixed(1)}px ${(W - r[0] - r[2]).toFixed(1)}px ${(H - r[1] - r[3]).toFixed(1)}px ${r[0].toFixed(1)}px round ${B[4].toFixed(1)}px)`;
  room.style.opacity = r[1] >= H - 1 ? 0 : 1;
  const ca = a.cap ?? CAP, cb = b.cap ?? CAP, u = clamp((t - PLACES[i].t) / PLACES[i].d, 0, 1);      // while the speaker moves, the captions step out and come back in the new place, so they never cross the face
  const q = u < 0.5 ? a : b, xa = a.capx ?? 0.5, xb = b.capx ?? 0.5;
  caps.style.transform = `translate(${(((q.capx ?? 0.5) - 0.5) * W).toFixed(1)}px,${((u < 0.5 ? ca : cb) * H).toFixed(1)}px)`; caps.style.setProperty("--cw", (q.capw ?? 1) * W + "px"); caps.style.opacity = ca === cb && xa === xb ? 1 : clamp(u < 0.5 ? 1 - u / 0.18 : (u - 0.72) / 0.2, 0, 1).toFixed(3);
}

// ---------- captions ----------
// show: "word" = each word arrives as it is said, "group" = the line arrives at once, "spoken" = the line is up and the word being said is lit
function captions() {
  const size = C.size * (W > H ? H / 1080 : 1), wide = Math.min(C.width || 0.8, TALL && CAP > 0.6 ? 0.65 : 1);
  $$(".cap").forEach((e) => {
    const s = +e.dataset.s, z = +e.dataset.e, w = $$([...e.querySelectorAll(".w")]);
    e.style.cssText += `;font-family:F-${C.font || "main"};font-weight:${C.weight || 760};font-size:${size}px;max-width:min(${wide * W}px,var(--cw));color:${C.color || "var(--ink)"};` + (C.box ? `background:${C.box};padding:.16em .34em .2em;border-radius:${C.corner ?? 0.22}em;` : C.shadow === false ? "" : "text-shadow:0 2px 18px rgba(0,0,0,.5),0 0 3px rgba(0,0,0,.35);") + (C.css || "");
    gsap.set(e, { xPercent: -50, yPercent: -50 }); tl.set(e, { opacity: 1 }, edge(s)); if (z < END - F) tl.set(e, { opacity: 0 }, edge(z));
    if (C.motion === "pop") tl.fromTo(e, { scale: 0.92 }, { scale: 1, duration: 0.16, ease: "power2.out", immediateRender: false }, edge(s));
    if (C.motion === "rise") tl.fromTo(e, { y: 22 }, { y: 0, duration: 0.24, ease: "power3.out", immediateRender: false }, edge(s));
    if (C.show === "word") w.forEach((x, i) => { if (i) { gsap.set(x, { opacity: 0 }); tl.set(x, { opacity: 1 }, edge(+x.dataset.s)); } });
    if (C.show === "spoken") w.forEach((x, i) => { if (x.classList.contains("hot")) return; tl.set(x, { color: C.lit || STYLE.colors.accent }, edge(+x.dataset.s)); tl.set(x, { color: C.color || STYLE.colors.ink }, edge(i + 1 < w.length ? +w[i + 1].dataset.s : z)); });
  });
}
function finish() {
  PLACES.sort((a, b) => a.t - b.t); PUSH.sort((a, b) => a.t - b.t); captions();
  drive(0, END, (p) => speaker(p * END)); tl.set({}, {}, END);
  window.__timelines = window.__timelines || {}; window.__timelines.main = tl;
}
