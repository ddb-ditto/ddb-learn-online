/**
 * The perfume experiment, as particles — behind `Diffusion.astro`.
 *
 * His book has the experiment and the conclusion: the further the smell
 * travelled, the weaker it became. What a written conclusion cannot show is
 * the mechanism underneath it, which is the thing the topic is actually
 * about and the thing that is easy to learn wrongly.
 *
 * **Nothing pushes the particles.** This is the one claim the animation
 * exists to make, and the careless implementation teaches its opposite. Give
 * every particle a small rightward drift and you get a picture that looks
 * exactly right — a cloud leaving the bottle and crossing the room — while
 * saying that particles *travel towards* the empty space, as though they
 * knew it was there. They do not. Each one here moves at random, with no
 * bias of any kind: the only reason the cloud spreads is that where
 * particles are crowded there are more of them to wander outwards than there
 * are elsewhere to wander back. The spreading is a consequence of counting,
 * not of direction, and `step()` below has no term that knows which way is
 * right.
 *
 * That makes it checkable, and `check_site.py` checks it: run the model with
 * the bottle opened in the *middle* and the cloud must spread both ways
 * equally. A drift term passes every other assertion and fails that one.
 *
 * Two things follow from the random walk and are worth watching for:
 *
 *   - **The far end is always weakest while it is spreading.** That is his
 *     conclusion, and here it is a measurement rather than a sentence.
 *   - **It evens out, and then nothing appears to happen** — but the
 *     particles have not stopped. Diffusion finishing is the concentrations
 *     matching, not the motion ending.
 *
 * Temperature is a control rather than a constant, because the hot and cold
 * beakers are a card on this page: hot spreads faster.
 */

interface Q { x: number; y: number; vx: number; vy: number; }

/**
 * Eighty, where the states model has thirty.
 *
 * The two are counting different things. There, each particle is an object
 * you follow with your eye through a change of state, so they are few and
 * large. Here nothing happens to any individual particle at all — the
 * subject is the *distribution*, and a distribution of thirty is mostly
 * noise: with the room in thirds, an even spread of thirty is ten per band
 * and one particle wandering across a line moves the reading by ten per
 * cent. Eighty makes the bars settle instead of flicker.
 */
const N = 80;
const R = 5;

/**
 * How fast the particles may move, by temperature. The hot and cold beakers.
 *
 * Measured rather than chosen, and twice over. The first set was far slower
 * and the physics was already right: at "hot", after twenty-four seconds,
 * exactly one particle in eighty had reached the far third. Real diffusion
 * across a room really is that slow, so nothing was wrong except that nobody
 * would ever watch it. The correction overshot — hot then evened out in five
 * seconds, and the one thing the figure is for, the far side being weakest
 * while it spreads, was on screen for four.
 *
 * So these are timed against that window rather than against how fast the
 * cloud moves. Measured in a browser, all three counts settling within a
 * seventh of each other takes about 10 s on hot, 22 s on warm and 49 s on
 * cold, with near > middle > far readable for most of it. Time to even out
 * goes as roughly 70/v², so re-tune from that rather than by eye.
 */
export const SPEED: Record<string, number> = { cold: 1.2, warm: 1.8, hot: 2.6 };

/**
 * How hard the direction is knocked each frame, as a fraction of top speed.
 *
 * This is the only other number that matters, and it sets how far a particle
 * flies before it turns — which is the difference between a gas and a
 * shimmer. At 0.9 the direction was re-rolled almost every frame, so each
 * particle vibrated on the spot and the cloud crept. Too low and they fly in
 * straight lines across the room and bounce, which spreads fast but reads as
 * being fired rather than wandering. 0.35 gives a path that visibly changes
 * its mind every few frames and still crosses the room.
 */
const TURN = 0.35;

/**
 * How many particles are in each third of the room.
 *
 * Split out and exported because it is the measurement the whole figure
 * rests on, and a figure whose readout is wrong looks exactly like a figure
 * whose physics is wrong.
 */
export function bands(xs: readonly number[], w: number): [number, number, number] {
  const b: [number, number, number] = [0, 0, 0];
  const third = w / 3;
  for (const x of xs) b[x < third ? 0 : x < third * 2 ? 1 : 2]++;
  return b;
}

/** Spread out enough to call it spread: the biggest band within a tenth of the smallest. */
export function evened(b: readonly [number, number, number], n: number): boolean {
  return Math.max(...b) - Math.min(...b) <= Math.max(2, n * 0.14);
}

export function start(fig: HTMLElement): void {
  const canvas = fig.querySelector<HTMLCanvasElement>("[data-canvas]");
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const phaseEl = fig.querySelector<HTMLElement>("[data-phase]");
  const clockEl = fig.querySelector<HTMLElement>("[data-clock]");
  const saysEl = fig.querySelector<HTMLElement>("[data-says]");
  const goEl = fig.querySelector<HTMLButtonElement>("[data-release]");
  const bars = Array.from(fig.querySelectorAll<HTMLElement>("[data-bar]"));
  const counts = Array.from(fig.querySelectorAll<HTMLElement>("[data-count]"));
  const stops = Array.from(fig.querySelectorAll<HTMLButtonElement>("[data-temp]"));

  let W = 0, H = 0, dpr = 1;
  const fit = (): void => {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    const r = canvas.getBoundingClientRect();
    W = r.width; H = r.height;
    canvas.width = Math.round(W * dpr);
    canvas.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  };

  const ps: Q[] = [];
  for (let i = 0; i < N; i++) ps.push({ x: -1, y: -1, vx: 0, vy: 0 });

  let open = false;
  let t0 = 0;
  let temp = "warm";
  /**
   * The phase latches, and both halves of it are one-way in the room this
   * is a picture of: the far side, once reached, has been reached, and a
   * closed room, once mixed, does not spontaneously un-mix.
   *
   * Read fresh each frame instead, they flicker — which was reported from
   * use as the label jumping between "Spread evenly" and "Reached the far
   * side". The cause is that `evened` is a threshold on max minus min, and
   * at equilibrium the spread sits *on* that threshold: one particle
   * wandering across a third line changes the reading by one and flips the
   * label, sixty times a second, taking the whole paragraph of prose
   * underneath with it. The same shape as the `cooling` latch in
   * `states.ts`, where standing still is a change of exactly zero.
   *
   * Hysteresis — a tighter threshold to enter and a looser one to leave —
   * was the other candidate and is the wrong model: it still says a mixed
   * room can come apart again, and only makes it rarer. Latching says what
   * is true.
   */
  let reached = false;
  let settled = false;
  /**
   * How many consecutive frames have read as evened out. A latch with no
   * dwell can be tripped by one lucky frame while the cloud is still
   * visibly bunched, and then the label is wrong and stuck, which is worse
   * than flickering. Two thirds of a second at 60fps.
   */
  let evenFor = 0;
  /**
   * Where the bottle is, as a fraction of the width. The page always opens
   * it at the left, which is the experiment; `check_site.py` sets it to 0.5
   * to prove there is no drift, because a cloud released in the middle of
   * the room must grow both ways by the same amount.
   */
  const at = Number(fig.dataset.at ?? 0.06);

  /** Back in the bottle: a tight cluster, not yet moving. */
  const refill = (): void => {
    if (!W) fit();
    for (const q of ps) {
      q.x = W * at + (Math.random() - 0.5) * 22;
      q.y = H / 2 + (Math.random() - 0.5) * 34;
      q.x = Math.min(Math.max(q.x, R), W - R);
      q.y = Math.min(Math.max(q.y, R), H - R);
      q.vx = 0; q.vy = 0;
    }
    reached = false;
    settled = false;
    evenFor = 0;
  };

  const token = (n: string): string =>
    getComputedStyle(document.documentElement).getPropertyValue(n).trim();

  function step(): void {
    if (!W) { fit(); refill(); }
    const vmax = SPEED[temp] ?? 1;

    if (open) {
      for (const q of ps) {
        // The random walk. There is no term here that knows which way the
        // room is empty, and there must never be one: see the note at the
        // top. The velocity itself wanders, rather than the position, so a
        // particle keeps a direction for a little while and the motion reads
        // as a gas moving rather than as a row of things vibrating.
        q.vx += (Math.random() - 0.5) * vmax * TURN;
        q.vy += (Math.random() - 0.5) * vmax * TURN;
        const sp = Math.hypot(q.vx, q.vy);
        if (sp > vmax) { q.vx *= vmax / sp; q.vy *= vmax / sp; }
        q.x += q.vx; q.y += q.vy;
        // The room is closed, so they bounce. Reflecting the velocity rather
        // than just clamping the position matters: a clamp parks everything
        // that reaches a wall against it, and the far band fills up with a
        // stripe of stuck particles that reads as the smell being strongest
        // at the far wall — the exact opposite of the conclusion.
        if (q.x < R) { q.x = R; q.vx = Math.abs(q.vx); }
        if (q.x > W - R) { q.x = W - R; q.vx = -Math.abs(q.vx); }
        if (q.y < R) { q.y = R; q.vy = Math.abs(q.vy); }
        if (q.y > H - R) { q.y = H - R; q.vy = -Math.abs(q.vy); }
      }
    }

    // --- draw -------------------------------------------------------------
    const PERF = token("--k-say") || "#a8356a";
    const RULE = token("--rule") || "#ccc";
    ctx!.clearRect(0, 0, W, H);
    // The thirds, drawn faintly, because the bars underneath report by third
    // and a reading with nothing on the picture to point at is a reading he
    // has to take on trust.
    ctx!.strokeStyle = RULE;
    ctx!.lineWidth = 1;
    ctx!.setLineDash([3, 4]);
    for (const k of [1, 2]) {
      ctx!.beginPath();
      ctx!.moveTo(Math.round(W * k / 3) + 0.5, 0);
      ctx!.lineTo(Math.round(W * k / 3) + 0.5, H);
      ctx!.stroke();
    }
    ctx!.setLineDash([]);
    ctx!.fillStyle = PERF;
    for (const q of ps) {
      ctx!.beginPath();
      ctx!.arc(q.x, q.y, R, 0, Math.PI * 2);
      ctx!.fill();
    }
    ctx!.strokeStyle = RULE;
    ctx!.strokeRect(0.5, 0.5, W - 1, H - 1);

    // --- report -----------------------------------------------------------
    const b = bands(ps.map((q) => q.x), W);
    bars.forEach((el, i) => {
      el.style.width = `${Math.round((b[i] ?? 0) / N * 100)}%`;
    });
    counts.forEach((el, i) => {
      const pc = Math.round((b[i] ?? 0) / N * 100);
      el.textContent = `${pc}%`;
      el.dataset.count = String(b[i] ?? 0);
    });

    const secs = open ? (performance.now() - t0) / 1000 : 0;
    if (clockEl) clockEl.textContent = `${secs.toFixed(0)} s`;

    const far = b[2] ?? 0;
    if (open) {
      if (!reached && far >= N * 0.04) reached = true;
      if (reached && evened(b, N)) evenFor++; else evenFor = 0;
      if (evenFor > 40) settled = true;
    }
    const phase = !open ? "closed"
      : settled ? "even"
        : reached ? "arrived" : "spreading";
    if (phaseEl) {
      phaseEl.textContent = phase === "closed" ? "Bottle closed"
        : phase === "spreading" ? "Spreading"
          : phase === "arrived" ? "Reached the far side" : "Spread evenly";
    }
    if (saysEl) {
      saysEl.textContent =
        phase === "closed"
          ? "All the perfume is in one place — a high concentration. Nothing has been let out yet."
        : phase === "spreading"
          ? "Each particle is moving at random. Nothing is pushing them across the room — but "
            + "where they are crowded there are more to wander outwards than there are to wander "
            + "back, so the perfume spreads from the high concentration to the lower one."
        : phase === "arrived"
          ? "It has reached the far side — which is why you can smell perfume from across a "
            + "room. The bars show it is still weakest furthest from the bottle: the further "
            + "the smell has travelled, the more thinly it is spread."
          : "The concentrations have evened out, so there is no longer a high and a low for the "
            + "particles to spread between. They have not stopped moving — diffusion finishing "
            + "means the counts matching, not the motion ending.";
    }
    requestAnimationFrame(step);
  }

  const markTemp = (): void => {
    for (const s of stops) {
      const on = s.dataset.temp === temp;
      s.setAttribute("aria-current", on ? "true" : "false");
      s.classList.toggle("here", on);
    }
  };
  for (const s of stops) {
    s.addEventListener("click", () => {
      temp = s.dataset.temp ?? "warm";
      markTemp();
    });
  }
  markTemp();

  if (goEl) {
    goEl.addEventListener("click", () => {
      if (open) { open = false; refill(); goEl.textContent = "Open the bottle"; }
      else { open = true; t0 = performance.now(); goEl.textContent = "Put it back"; }
    });
  }

  window.addEventListener("resize", () => { fit(); if (!open) refill(); });
  fit();
  refill();
  requestAnimationFrame(step);
}

for (const fig of document.querySelectorAll<HTMLElement>(".diffuse")) start(fig);
