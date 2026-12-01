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

interface P {
  hx: number; hy: number; x: number; y: number; vx: number; vy: number; ph: number;
  /** Where this one is in the queue to change state. See `rank` below. */
  rank: number;
}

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

  /**
   * Which way the energy is moving, which is what decides whether the
   * plateau is melting or freezing.
   *
   * It latches rather than being read per frame: standing still on a
   * plateau gives a change of exactly zero, and a label that flipped to the
   * heating word every time the slider came to rest would undo the point.
   * So it only changes on a move big enough to be a move — a thousandth of
   * the scale, which is a fifth of the slider's own step.
   */
  let cooling = false;
  let wasE = Number(slider.value) / 100;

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

  /**
   * A change of state happens to one particle at a time, not weakly to all
   * of them at once, so each gets a place in the queue.
   *
   * Without this the plateaus are the bug they were built to show. Half way
   * through boiling, every particle was half liquid and half gas — and
   * because the weight term scales with how much liquid is left, a half
   * weight still beat a half kick and the whole box sat in a pool. Measured
   * on the canvas: the Boiling stop filled 39% of the container with its top
   * at 0.61, which are the *liquid's* numbers to two decimal places, and it
   * stayed there for twenty-four seconds. Boiling looked exactly like not
   * boiling.
   *
   * Queueing them fixes it and is the better picture anyway: particles break
   * out of the lattice one by one, and fly off the surface one by one, which
   * is what the particle model is for. Shuffled, so it is not the same
   * corner of the lattice every time.
   *
   * At either end of a plateau this changes nothing — all solid, all liquid
   * and all gas are what they were, so the three states the sheet names are
   * untouched.
   */
  const ps: P[] = [];
  for (let i = 0; i < N; i++) {
    ps.push({ hx: 0, hy: 0, x: -1, y: -1, vx: 0, vy: 0,
              ph: Math.random() * Math.PI * 2, rank: (i + 0.5) / N });
  }
  for (let i = N - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    const a = ps[i]!.rank; ps[i]!.rank = ps[j]!.rank; ps[j]!.rank = a;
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
    if (Math.abs(e - wasE) > 0.001) { cooling = e < wasE; wasE = e; }
    const { solid, liquid, gas } = mix(e, melt, boil);
    /** How hard the separation pass pushes: a figure-wide blend, not a
        particle's own, because it is about the pair and not about either. */
    const loose = liquid + gas;
    t += 1 / 60;

    // --- move -------------------------------------------------------------
    const jitter = 0.8 + e * 5;
    for (const q of ps) {
      // This particle's own state, from the queue: on the melting plateau
      // the ones at the front of it have already left the lattice, and on
      // the boiling plateau the ones at the front have already flown.
      const solidQ = solid > q.rank ? 1 : 0;
      const gasQ = gas > q.rank ? 1 : 0;
      const liquid = 1 - solidQ - gasQ;
      const free = liquid + gasQ;                   // how much it may wander
      if (solidQ > 0.001) {
        // Held in place, vibrating harder as it warms. The lattice is the
        // shape, which is why a solid has one.
        const tx = q.hx + Math.sin(t * 9 + q.ph) * jitter;
        const ty = q.hy + Math.cos(t * 11 + q.ph * 1.7) * jitter;
        q.x += (tx - q.x) * 0.3;
        q.y += (ty - q.y) * 0.3;
      }
      if (free > 0.001) {
        // A liquid jiggles; a gas flies. Measured rather than guessed: the
        // first set of numbers gave the liquid a random kick bigger than its
        // own weight, so it filled the box top to bottom and looked exactly
        // like the gas — which is the one distinction the picture exists to
        // make. The liquid now gets a small kick, real weight and the
        // damping of something viscous; the gas gets a large kick, no weight
        // and almost none.
        const kick = 0.18 * liquid + (0.55 + e) * gasQ;
        q.vx += (Math.random() - 0.5) * kick;
        q.vy += (Math.random() - 0.5) * kick;
        q.vy += 0.42 * liquid;                     // weight, a liquid only
        const damp = 0.84 + 0.15 * gasQ;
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
            const push = ((MIN - d) / 2) * (0.6 + 0.4 * loose);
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
    // On a plateau the thing on screen is the *change*, not either state, so
    // the label says the change rather than rounding to whichever state
    // happens to be winning.
    //
    // Which change depends on which way you are going. The lower plateau is
    // melting while energy goes in and freezing while it comes out; the
    // upper one is boiling and condensing. Naming them for heating alone was
    // the page's one false statement: drag back down from gas and it read
    // BOILING while the particles were pulling together into a liquid. It
    // survived because the heating direction, the one anybody tries first,
    // was right. All four words are what the sheet assesses.
    const onPlateauNow = (e > melt && e <= melt + PLATEAU)
                      || (e > boil && e <= boil + PLATEAU);
    const lower = e <= melt + PLATEAU;
    const name = onPlateauNow
      ? (cooling ? (lower ? "Freezing" : "Condensing")
                 : (lower ? "Melting" : "Boiling"))
      : gas > 0.5 ? "Gas" : solid > 0.5 ? "Solid" : "Liquid";
    const SOLID_C = token("--k-mean") || "#7a3f9c";
    const LIQUID_C = token("--k-order") || "#1f5fa8";
    const GAS_C = token("--k-hear") || "#96630a";
    /** The headline colour, for the state name beside it. */
    const colour = gas > 0.5 ? GAS_C : solid > 0.5 ? SOLID_C : LIQUID_C;
    ctx!.clearRect(0, 0, W, H);
    // Coloured one at a time, by the particle's own state rather than the
    // figure's. On a plateau that is the whole picture: half the pool is
    // still a liquid and the ones that have flown off are a gas, and a
    // single colour for all of them says they are all the same thing, which
    // is what a plateau is not.
    for (const q of ps) {
      ctx!.fillStyle = gas > q.rank ? GAS_C : solid > q.rank ? SOLID_C : LIQUID_C;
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
        ? (lower
          ? (cooling
            ? "Freezing. The thermometer has stopped — the particles are giving "
              + "up energy and settling back into fixed positions, not getting "
              + "colder. This is the same temperature as melting: the melting point."
            : "Melting. The thermometer has stopped — all the energy going in is "
              + "breaking the particles out of their fixed positions, not making "
              + "them hotter. The temperature here is the melting point.")
          : (cooling
            ? "Condensing. The thermometer has stopped again: the particles are "
              + "slowing enough to pull back together into a liquid. This is the "
              + "same temperature as boiling: the boiling point."
            : "Boiling. The thermometer has stopped again: the energy is pulling "
              + "the particles apart from each other. This temperature is the "
              + "boiling point."))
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
      // `input` does not fire when script sets .value, so the row would
      // stay on the stop you left until the next time you touched the
      // slider by hand.
      markHere();
      if (k < 1) requestAnimationFrame(go);
    };
    requestAnimationFrame(go);
  };
  /**
   * The five stops, in the order they happen, as fractions of the scale.
   *
   * The two states either side of a plateau are placed midway along their
   * own stretch rather than at its end, so "Liquid" lands in the middle of
   * being a liquid instead of a hair away from the next change.
   */
  const STOPS: Record<string, number> = {
    solid: melt / 2,
    melt: melt + PLATEAU / 2,
    liquid: (melt + PLATEAU + boil) / 2,
    boil: boil + PLATEAU / 2,
    gas: (boil + PLATEAU + 1) / 2,
  };

  /**
   * Which stop the slider is standing in, so the row says where you are as
   * well as where you can go. It is the region rather than the nearest
   * stop: halfway up the liquid stretch the answer is "liquid", not
   * whichever of melting and boiling happens to be closer.
   */
  const regionOf = (x: number): string =>
    x <= melt ? "solid"
      : x <= melt + PLATEAU ? "melt"
        : x <= boil ? "liquid"
          : x <= boil + PLATEAU ? "boil" : "gas";

  /**
   * How much of the scale each stage occupies, which is what makes the row
   * a scale rather than five equal boxes.
   *
   * Positioning the stops as *points* was tried first and shows nothing:
   * they are the midpoints of their own stretches, so they land at 15, 34,
   * 52, 70 and 87 per cent — 19, 18, 18 and 17 apart, which is the even
   * spacing they already had. The information is in the stretches, not the
   * points: solid 30, melting 8, liquid 28, boiling 8, gas 26. Two thin
   * slivers between three wide bands, which is the shape of the whole
   * topic.
   *
   * `min-width: max-content` in the stylesheet is the floor. A plateau is
   * eight per cent of a phone's 358px, which is 29px and cannot hold the
   * word "Melting", so every stop keeps its label's width and only the
   * slack is shared out by these numbers. On a phone that leaves the
   * plateaus a little narrower than the states; on a desktop it is about
   * two to one and reads properly. Weak where it has to be, never broken.
   */
  const SHARE: Record<string, number> = {
    solid: melt,
    melt: PLATEAU,
    liquid: boil - (melt + PLATEAU),
    boil: PLATEAU,
    gas: 1 - (boil + PLATEAU),
  };

  const stops = Array.from(
    fig.querySelectorAll<HTMLButtonElement>("[data-stop]"));
  for (const b of stops) {
    const key = b.dataset.stop ?? "";
    const to = STOPS[key];
    if (to === undefined) continue;
    b.style.setProperty("--share", String(SHARE[key] ?? 1));
    b.addEventListener("click", () => ease(to * 100));
  }
  /**
   * Marked with an attribute rather than a class, because `.statestop.on`
   * is the kind of selector that gets written in an Astro `<style>` block
   * and then never matches anything these buttons have — they are in the
   * markup here, but the rule for them lives in `house.css`, and keeping
   * the state in one attribute keeps both ends readable.
   */
  const markHere = (): void => {
    const here = regionOf(Number(slider.value) / 100);
    for (const b of stops) {
      const on = b.dataset.stop === here;
      b.setAttribute("aria-current", on ? "true" : "false");
      b.classList.toggle("here", on);
    }
  };
  slider.addEventListener("input", markHere);
  markHere();

  window.addEventListener("resize", fit);
  fit();
  requestAnimationFrame(step);
}

for (const fig of document.querySelectorAll<HTMLElement>(".states")) start(fig);
