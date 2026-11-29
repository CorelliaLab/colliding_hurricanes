// Record a run: spoofed camera frames (PPM) + true fields (float32 w,u,v) at a fixed frame rate.
// Usage: node experiments/record.mjs [name ...]   (default: all presets)
// Output: experiments/data/<name>/{frame_####.ppm, field_####.bin, meta.json}  (gitignored; regenerate)
import fs from 'node:fs';
import path from 'node:path';
import { loadEngine, ROOT } from './harness.mjs';

export const PRESETS = {
  orbit:   { ratio: 1, d0: 1.6, a1: 0.25, a2: 0.25, shear: 0, Re: 20000, orbits: 2 },
  merger:  { ratio: 1, d0: 0.9, a1: 0.28, a2: 0.28, shear: 0, Re: 10000, orbits: 3 },
  strain:  { ratio: 0.35, d0: 0.9, a1: 0.3, a2: 0.3, shear: 0, Re: 10000, orbits: 2 },
  escape:  { ratio: 1, d0: 1.6, a1: 0.25, a2: 0.25, shear: 4, Re: 20000, orbits: 0.6 },
};
const FRAMES_PER_ORBIT = 48;

function writePPM(file, rgb, R) {
  const head = Buffer.from(`P6\n${R} ${R}\n255\n`, 'ascii');
  fs.writeFileSync(file, Buffer.concat([head, Buffer.from(rgb.buffer, rgb.byteOffset, rgb.byteLength)]));
}

export function record(Engine, name, params) {
  const dir = path.join(ROOT, 'experiments', 'data', name);
  fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
  const sim = Engine.create(params); sim.film = true;
  const dtf = sim.torb / FRAMES_PER_ORBIT; let next = 0, f = 0; const times = [];
  const snap = () => {
    writePPM(path.join(dir, `frame_${String(f).padStart(4, '0')}.ppm`), sim.render(false), sim.R);
    const F = sim.fields(), buf = new Float32Array(3 * F.N * F.N);
    buf.set(F.w, 0); buf.set(F.u, F.N * F.N); buf.set(F.v, 2 * F.N * F.N);
    fs.writeFileSync(path.join(dir, `field_${String(f).padStart(4, '0')}.bin`), Buffer.from(buf.buffer));
    times.push(sim.t); f++; next += dtf;
  };
  while (!sim.done) { if (sim.t >= next) snap(); sim.step(); }
  const meta = { name, params: sim.P, N: sim.N, R: sim.R, L: 2 * Math.PI, nu: sim.nu, torb: sim.torb, times, frames: f,
    classify: sim.classify(), hist: sim.hist };
  fs.writeFileSync(path.join(dir, 'meta.json'), JSON.stringify(meta));
  return meta;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const E = loadEngine();
  const names = process.argv.slice(2).length ? process.argv.slice(2) : Object.keys(PRESETS);
  for (const n of names) { const m = record(E, n, PRESETS[n]); console.log(n, m.frames, 'frames', m.classify.outcome); }
}
