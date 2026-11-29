// Parameter sweeps for the outcome maps. Runs the sim's own engine in worker threads.
// Usage: node experiments/run_sweeps.mjs [ratio|shear|all]
// Writes experiments/results/outcome_<name>.json
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';
import { fileURLToPath } from 'node:url';
import { loadEngine, runCase, ROOT } from './harness.mjs';

const r2 = x => Math.round(x * 1000) / 1000;
const range = (a, b, n) => Array.from({ length: n }, (_, i) => r2(a + (b - a) * i / (n - 1)));

export const SWEEPS = {
  // Strength ratio G2/G1 vs core-size-to-separation a/d0, no background shear.
  ratio: () => {
    const a = 0.28, out = [];
    for (const ratio of range(0.2, 1.0, 9)) for (const ab of range(0.14, 0.32, 10))
      out.push({ ratio, a1: a, a2: a, d0: r2(a / ab), shear: 0, Re: 10000, orbits: 3, ab });
    return out;
  },
  // Background shear vs a/d0 for equal vortices.
  shear: () => {
    const a = 0.25, out = [];
    for (const shear of range(-6, 6, 9)) for (const ab of range(0.12, 0.28, 9))
      out.push({ ratio: 1, a1: a, a2: a, d0: r2(a / ab), shear, Re: 10000, orbits: 3, ab });
    return out;
  },
  // Reynolds number vs a/d0 for equal vortices: how viscosity moves the merger boundary.
  Re: () => {
    const a = 0.25, out = [];
    for (const Re of [1000, 2000, 4000, 8000, 16000, 32000]) for (const ab of range(0.12, 0.28, 9))
      out.push({ ratio: 1, a1: a, a2: a, d0: r2(a / ab), shear: 0, Re, orbits: 3, ab });
    return out;
  },
};

if (isMainThread) {
  const which = process.argv[2] || 'all';
  const names = which === 'all' ? Object.keys(SWEEPS) : [which];
  const nw = Math.max(1, Math.min(os.cpus().length, 8));
  for (const name of names) {
    const cases = SWEEPS[name](), results = new Array(cases.length); let next = 0, done = 0;
    const t0 = Date.now();
    await new Promise(resolve => {
      for (let w = 0; w < nw; w++) {
        const wk = new Worker(fileURLToPath(import.meta.url), { workerData: {} });
        const feed = () => { if (next < cases.length) { wk.postMessage({ i: next, p: cases[next] }); next++; } else wk.terminate(); };
        wk.on('message', ({ i, r }) => {
          results[i] = r; done++;
          if (done % 10 === 0) process.stderr.write(`${name}: ${done}/${cases.length}\n`);
          if (done === cases.length) resolve();
          feed();
        });
        feed();
      }
    });
    const file = path.join(ROOT, 'experiments', 'results', `outcome_${name}.json`);
    fs.writeFileSync(file, JSON.stringify({ sweep: name, cases: results }, null, 0));
    console.log(`${name}: ${cases.length} runs in ${((Date.now() - t0) / 1000).toFixed(0)} s -> ${path.relative(ROOT, file)}`);
  }
} else {
  const E = loadEngine();
  parentPort.on('message', ({ i, p }) => {
    const r = runCase(E, p);
    parentPort.postMessage({ i, r: { ...p, outcome: r.outcome, gamma: r2(r.gamma), turned: r2(r.turned), tDecided: r2(r.tDecided), torb: r2(r.torb), dEnd: r2(r.dEnd), steps: r.steps } });
  });
}
