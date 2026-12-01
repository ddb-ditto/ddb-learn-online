/**
 * The particle simulation behind `StatesOfMatter.astro`.
 *
 * Deliberately not a physics engine: it is a teaching picture that has to be
 * *right about the things the lesson is about* and need not be right about
 * anything else. What it must get right is that a solid holds its shape, a
 * liquid keeps its volume and takes the container's shape, and a gas fills
 * the space — and that the temperature stops climbing while a change of
 * state is happening.
 */

interface P { hx: number; hy: number; x: number; y: number; vx: number; vy: number; ph: number; }

/**
 * Ten across, three down — the shape of the lattice on the sheet, and few
 * enough that each particle is a big ball you can follow with your eye.
 *
 * The count and the size are the same decision. Forty-four small ones in a
 * wide box filled five per cent of it, so the "liquid" was a puddle two deep
 * spread across the floor: correct for a wide tray, useless as a picture of
 * a liquid next to the solid it came from. Thirty big ones fill about a
 * third, so melting looks like what it is — the same stuff, same volume,
 * no longer in rows.
 */
const COLS = 10;
const N = 30;
/** Set in `fit`, from the width, so ten still fit across a phone. */
let R = 18;

/** Where the plateaus sit, and how wide they are, as fractions of the slider. */
const PLATEAU = 0.08;

/**
 * The temperature for a given energy, with a flat step at each change of
 * state. Energy put in during melting goes into breaking the lattice, not
 * into speed, so the thermometer stops — which is the whole point.
 */
export function temperature(e: number, melt: number, boil: number): number {
  const COLD = -20, MELT_T = 0, BOIL_T = 100, HOT = 160;
  const m0 = melt, m1 = melt + PLATEAU, b0 = boil, b1 = boil + PLATEAU;
  if (e <= m0) return COLD + (MELT_T - COLD) * (e / m0);
  if (e <= m1) return MELT_T;                       // melting: flat
  if (e <= b0) return MELT_T + (BOIL_T - MELT_T) * ((e - m1) / (b0 - m1));
  if (e <= b1) return BOIL_T;                       // boiling: flat
  return BOIL_T + (HOT - BOIL_T) * ((e - b1) / (1 - b1));
}

/** How much of each state is present, so the picture blends rather than jumps. */
export function mix(e: number, melt: number, boil: number) {
  const solid = 1 - Math.min(1, Math.max(0, (e - melt) / PLATEAU));
  const gas = Math.min(1, Math.max(0, (e - boil) / PLATEAU));
  return { solid, gas, liquid: Math.max(0, 1 - solid - gas) };
}

export function start(fig: HTMLElement): void {
  const canvas = fig.querySelector<HTMLCanvasElement>("[data-canvas]");
  const slider = fig.querySelector<HTMLInputElement>("[data-energy]");
  if (!canvas || !slider) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const melt = Number(fig.dataset.melt ?? 0.3);
  const boil = Number(fig.dataset.boil ?? 0.66);
  const nameEl = fig.querySelector<HTMLElement>("[data-state]");
  const tempEl = fig.querySelector<HTMLElement>("[data-temp]");
  const saysEl = fig.querySelector<HTMLElement>("[data-says]");
  const pctEl = fig.querySelector<HTMLElement>("[data-pct]");

  let W = 0, H = 0, dpr = 1;
  const fit = (): void => {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    const r = canvas.getBoundingClientRect();
    W = r.width; H = r.height;
    canvas.width = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    R = Math.max(9, Math.min(20, (W - 24) / (COLS * 2.25)));
    lattice();
  };

  const ps: P[] = [];
  for (let i = 0; i < N; i++) {
    ps.push({ hx: 0, hy: 0, x: -1, y: -1, vx: 0, vy: 0, ph: Math.random() * Math.PI * 2 });
  }
  /** The solid's home positions: a regular lattice sitting on the floor. */
  function lattice(): void {
    const gap = R * 2.25;
    const rows = Math.ceil(N / COLS);
    const x0 = (W - (COLS - 1) * gap) / 2;
    const y0 = H - 14 - R - (rows - 1) * gap;
    ps.forEach((q, i) => {
      q.hx = x0 + (i % COLS) * gap;
      q.hy = y0 + Math.floor(i / COLS) * gap;
      if (q.x < 0) { q.x = q.hx; q.y = q.hy; }
      // Keep them inside if the window narrowed under them.
      q.x = Math.min(Math.max(q.x, R), Math.max(R, W - R));
      q.y = Math.min(Math.max(q.y, R), Math.max(R, H - R));
    });
  }

  const token = (n: string): string =>
    getComputedStyle(document.documentElement).getPropertyValue(n).trim();

  let t = 0;
  function step(): void {
    if (!W) fit();
    const e = Number(slider!.value) / 100;
    const { solid, liquid, gas } = mix(e, melt, boil);
    const free = liquid + gas;                      // how much it may wander
    t += 1 / 60;

    // --- move -------------------------------------------------------------
    const jitter = 0.8 + e * 5;
    for (const q of ps) {
      if (solid > 0.001) {
        // Held in place, vibrating harder as it warms. The lattice is the
        // shape, which is why a solid has one.
        const tx = q.hx + Math.sin(t * 9 + q.ph) * jitter;
        const ty = q.hy + Math.cos(t * 11 + q.ph * 1.7) * jitter;
        q.x += (tx - q.x) * (0.3 * solid);
        q.y += (ty - q.y) * (0.3 * solid);
      }
      if (free > 0.001) {
        // A liquid jiggles; a gas flies. Measured rather than guessed: the
        // first set of numbers gave the liquid a random kick bigger than its
        // own weight, so it filled the box top to bottom and looked exactly
        // like the gas — which is the one distinction the picture exists to
        // make. The liquid now gets a small kick, real weight and the
        // damping of something viscous; the gas gets a large kick, no weight
        // and almost none.
        const kick = 0.18 * liquid + (0.55 + e) * gas;
        q.vx += (Math.random() - 0.5) * kick;
        q.vy += (Math.random() - 0.5) * kick;
        q.vy += 0.42 * liquid;                     // weight, a liquid only
        const damp = 0.84 + 0.15 * gas;
        q.vx *= damp; q.vy *= damp;
        q.x += q.vx * free; q.y += q.vy * free;
      }
    }

    // --- keep them apart --------------------------------------------------
    // Without this the "liquid" is a pile of particles occupying the same
    // space, which is a picture of nothing. Two passes is plenty at this size.
    const MIN = R * 2.02;
    for (let pass = 0; pass < 2; pass++) {
      for (let i = 0; i < N; i++) {
        for (let j = i + 1; j < N; j++) {
          const a = ps[i]!, b = ps[j]!;
          let dx = b.x - a.x, dy = b.y - a.y;
          let d = Math.hypot(dx, dy);
          if (d === 0) { dx = 0.1; dy = 0.1; d = 0.14; }
          if (d < MIN) {
            const push = ((MIN - d) / 2) * (0.6 + 0.4 * free);
            dx /= d; dy /= d;
            a.x -= dx * push; a.y -= dy * push;
            b.x += dx * push; b.y += dy * push;
          }
        }
      }
      // --- walls, and a liquid's free surface -----------------------------
      for (const q of ps) {
        if (q.x < R) { q.x = R; q.vx = Math.abs(q.vx) * 0.5; }
        if (q.x > W - R) { q.x = W - R; q.vx = -Math.abs(q.vx) * 0.5; }
        if (q.y < R) { q.y = R; q.vy = Math.abs(q.vy) * 0.5; }
        if (q.y > H - R) { q.y = H - R; q.vy = -Math.abs(q.vy) * 0.5; }
      }
    }

    // --- draw -------------------------------------------------------------
    // On a plateau the thing on screen is the *change*, not either state —
    // and melting and boiling are two of the four words the sheet actually
    // assesses, so the label says them rather than rounding to whichever
    // state happens to be winning.
    const onPlateauNow = (e > melt && e <= melt + PLATEAU)
                      || (e > boil && e <= boil + PLATEAU);
    const name = onPlateauNow
      ? (e <= melt + PLATEAU ? "Melting" : "Boiling")
      : gas > 0.5 ? "Gas" : solid > 0.5 ? "Solid" : "Liquid";
    const colour = token(gas > 0.5 ? "--k-hear" : solid > 0.5 ? "--k-mean" : "--k-order")
                   || "#1f5fa8";
    void onPlateauNow;
    ctx!.clearRect(0, 0, W, H);
    ctx!.fillStyle = colour;
    for (const q of ps) {
      ctx!.beginPath();
      ctx!.arc(q.x, q.y, R, 0, Math.PI * 2);
      ctx!.fill();
    }
    ctx!.strokeStyle = token("--rule") || "#ccc";
    ctx!.lineWidth = 1;
    ctx!.strokeRect(0.5, 0.5, W - 1, H - 1);

    // --- say what is happening -------------------------------------------
    const T = temperature(e, melt, boil);
    const onPlateau = onPlateauNow;
    if (nameEl) { nameEl.textContent = name; nameEl.style.color = colour; }
    if (tempEl) tempEl.textContent = `${Math.round(T)} °C`;
    if (pctEl) pctEl.textContent = `${Math.round(e * 100)}%`;
    if (saysEl) {
      saysEl.textContent = onPlateau
        ? (e <= melt + PLATEAU
          ? "Melting. The thermometer has stopped — all the energy going in is "
            + "breaking the particles out of their fixed positions, not making "
            + "them hotter. The temperature here is the melting point."
          : "Boiling. The thermometer has stopped again: the energy is pulling "
            + "the particles apart from each other. This temperature is the "
            + "boiling point.")
        : name === "Solid"
          ? "A solid. The particles are in fixed positions and can only vibrate, "
            + "so it keeps its own shape."
          : name === "Liquid"
            ? "A liquid. The particles still touch, but they can slide past each "
              + "other — so it keeps its volume and takes the shape of the container."
            : "A gas. The particles have broken away and move freely, so it "
              + "spreads out to fill the whole container.";
    }
    requestAnimationFrame(step);
  }

  /** Slide the energy there rather than jumping, so the change is watchable. */
  const ease = (to: number): void => {
    const from = Number(slider.value);
    const t0 = performance.now();
    const go = (now: number): void => {
      const k = Math.min(1, (now - t0) / 1800);
      const s = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
      slider.value = String(from + (to - from) * s);
      if (k < 1) requestAnimationFrame(go);
    };
    requestAnimationFrame(go);
  };
  fig.querySelector("[data-go='melt']")?.addEventListener("click",
    () => ease((melt + PLATEAU / 2) * 100));
  fig.querySelector("[data-go='boil']")?.addEventListener("click",
    () => ease((boil + PLATEAU / 2) * 100));
  fig.querySelector("[data-go='reset']")?.addEventListener("click", () => ease(6));

  window.addEventListener("resize", fit);
  fit();
  requestAnimationFrame(step);
}

for (const fig of document.querySelectorAll<HTMLElement>(".states")) start(fig);
