// Headless harness: runs the sim's own <script id="engine"> block in a Node VM,
// so experiments use exactly the code that runs in the browser.
import fs from 'node:fs';
import vm from 'node:vm';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
export const ROOT = path.join(here, '..');
export const SIM = path.join(ROOT, 'sims', 'v1-vortex-pair.html');

export function loadEngine(file = SIM) {
  const html = fs.readFileSync(file, 'utf8');
  const m = html.match(/<script id="engine">([\s\S]*?)<\/script>/);
  if (!m) throw new Error('no engine block in ' + file);
  const ctx = { Math, Float64Array, Float32Array, Uint8Array, Uint8ClampedArray, Uint32Array, Object, Array };
  ctx.globalThis = ctx;
  vm.createContext(ctx);
  vm.runInContext(m[1], ctx, { filename: path.basename(file) });
  return ctx.Engine;
}

// Run one simulation to its horizon (or until the outcome is decided). Returns classification and the track history.
export function runCase(Engine, params, { film = false, stopEarly = true, onStep } = {}) {
  const sim = Engine.create(params);
  sim.film = film;
  while (!sim.done) {
    sim.step();
    if (onStep) onStep(sim);
    // Outcomes latch. Escape stops at once; an inelastic event runs one more orbit period
    // so the survivor's circulation (merger vs straining-out) is measured after it settles.
    if (stopEarly && sim.escaped) break;
    if (stopEarly && sim.decided && sim.t > sim.tDecided + sim.torb) break;
  }
  return { params: sim.P, torb: sim.torb, nu: sim.nu, steps: sim.steps, ...sim.classify(), hist: sim.hist };
}
