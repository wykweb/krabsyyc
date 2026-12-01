// YYC Krabs Lagoon: neon link colours by what a link connects, plus glowing pulses
// that travel along the links. Pulses stop with "Pause motion" and when the
// visitor's system asks for reduced motion.

export const NEON_KEY = [
  ["repeater|repeater", "#39ff14", "Repeater ↔ repeater"],
  ["companion|repeater", "#ff9f1c", "Companion ↔ repeater"],
  ["repeater|room", "#c04dff", "Room ↔ repeater"],
  ["companion|companion", "#fff01f", "Companion ↔ companion / room"],
  ["companion|room", "#fff01f", null],
  ["room|room", "#ff3df2", "Room ↔ room"],
];
const BY_PAIR = new Map(NEON_KEY.map(([pair, colour]) => [pair, colour]));
const OTHER = "#00e5ff";
const SELECTED = "#ff2d55";

function rgba(hex, alpha) {
  const n = parseInt(hex.slice(1), 16);
  return `rgba(${n >> 16},${(n >> 8) & 255},${n & 255},${alpha})`;
}

export function neonColour(a, b, selected) {
  if (selected) return { core: SELECTED, line: rgba(SELECTED, 0.92) };
  const pair = [a?.role, b?.role].map((role) => role || "other").sort().join("|");
  const colour = BY_PAIR.get(pair) || OTHER;
  return { core: colour, line: rgba(colour, 0.5) };
}

export class NeonFx {
  constructor(renderer) {
    this.renderer = renderer;
    this.items = [];
    this.sprites = new Map();
    this.reduced = typeof matchMedia === "function" ? matchMedia("(prefers-reduced-motion: reduce)") : { matches: false };
  }

  reset() { this.items.length = 0; }

  add(start, end, colour, weight, selected) {
    if (this.items.length >= 700) return;
    const len = Math.hypot(end.x - start.x, end.y - start.y);
    if (len < 10) return;
    const hash = Math.abs(Math.sin(start.x * 12.9898 + end.y * 78.233 + end.x * 3.7)) * 43758.5453;
    this.items.push({
      x1: start.x, y1: start.y, x2: end.x, y2: end.y, colour, len, selected,
      speed: (selected ? 120 : 45) + Math.min(90, Math.sqrt(Math.max(1, weight)) * 7),
      phase: hash % 1000,
      reverse: Math.floor(hash) % 2 === 1,
    });
  }

  glow(colour) {
    let sprite = this.sprites.get(colour);
    if (!sprite) {
      sprite = document.createElement("canvas");
      sprite.width = sprite.height = 48;
      const g = sprite.getContext("2d");
      const grad = g.createRadialGradient(24, 24, 0, 24, 24, 24);
      grad.addColorStop(0, "rgba(255,255,255,1)");
      grad.addColorStop(0.18, rgba(colour, 1));
      grad.addColorStop(0.45, rgba(colour, 0.45));
      grad.addColorStop(1, rgba(colour, 0));
      g.fillStyle = grad;
      g.fillRect(0, 0, 48, 48);
      this.sprites.set(colour, sprite);
    }
    return sprite;
  }

  draw(ctx) {
    const r = this.renderer;
    if (!this.items.length || r.paused || r.hidden || this.reduced.matches) return;
    const t = performance.now() / 1000;
    ctx.save();
    ctx.globalCompositeOperation = "lighter";
    for (const it of this.items) {
      const travel = it.len + 30;
      let f = (((t * it.speed + it.phase) % travel) - 15) / it.len;
      if (f < 0 || f > 1) continue;
      if (it.reverse) f = 1 - f;
      const x = it.x1 + (it.x2 - it.x1) * f;
      const y = it.y1 + (it.y2 - it.y1) * f;
      const size = it.selected ? 22 : 14;
      ctx.drawImage(this.glow(it.colour), x - size / 2, y - size / 2, size, size);
    }
    ctx.restore();
    if (!r.frame) r.frame = requestAnimationFrame(() => r.drawNow());
  }
}
