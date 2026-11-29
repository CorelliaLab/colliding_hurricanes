# How to review this repo

*Suggestions for agents (and humans) reviewing Colliding Hurricanes. Use whatever helps and skip the rest. Nothing here is a rule. The house rules live in [`AGENTS.md`](AGENTS.md).*

This is a **perspective**, not a results paper. A useful review asks two questions:

1. Does every claim match the evidence in the repo?
2. Could a teacher, a student or an agent pick this up and keep going?

## 1. Orient in ten minutes

1. `README.md`: what's here and who did what.
2. `AGENTS.md`: the model, the pipeline, the house rules and the open questions.
3. The paper, `paper/colliding-hurricanes-perspective.pdf`. Skim the figures first.
4. Open `sims/v1-vortex-pair.html` and click through the four presets (Orbit, Merger, Straining out, Escape).

## 2. Review tracks

### A. Claims vs. evidence (highest value)

Every number in the paper is a macro from `paper/numbers.tex`, which `experiments/paper_numbers.py` writes. Check the macro against its source:

| Claim in paper | Source |
| --- | --- |
| Merger threshold vs. Re (Fig. 3C, `\nCritHighRe`, `\nCritMidRe`) | `run_sweeps.mjs Re` → `results/outcome_Re.json` |
| Straining-out vs. strength ratio (Fig. 3A, `\nRatioStrain`, `\nRatioMerge`) | `run_sweeps.mjs ratio` → `results/outcome_ratio.json` |
| Escape and merger vs. shear (Fig. 3B, `\nFracEscPos`, `\nFracInelNeg`, `\nShearEscMin`) | `run_sweeps.mjs shear` → `results/outcome_shear.json` |
| Flow error and vorticity correlation (Fig. 5, `\nFlowPost*`, `\nWcorr*`) | `run_pipeline.py` → `results/pipeline.json` |
| Core position error, outcome agreement (`\nCoreErr*`, `\nOutcomeMatch`) | `run_pipeline.py` (`track`, `classify_tracks`) |
| Orbit law fit (Fig. 6, `\nOrbitExp*`, `\nOrbitPre*`) | `run_pipeline.py` (`orbit_law`) → `results/equations.json` |
| Vorticity-equation coefficients (`\nPde*`) | `run_pipeline.py` (`vorticity_equation`) |
| Explainer: escape vs shear ÷ spin rate, circulation from the orbit law (Fig. 7, `\nSpinEscMin`, `\nSpinStayMax`, `\nGammaCam*`) | `results/outcome_shear.json`, `results/equations.json` (spin rate uses the engine default `G1` = 20) |
| $45 core / about $108 total | `hardware/bom.csv` (prices are estimates) |

**Problems look like:** a number with no macro, a macro whose value doesn't follow from the JSON, or wording that claims more than the evidence supports. For example, writing "shows" about the rig, which has not been built.

### B. Reproduce

See the README's "Reproduce everything" block. Runs are deterministic. The engine's film pattern and camera noise are seeded, and the pipeline has no random numbers. Re-running should give identical JSON. If it doesn't, that's a bug worth reporting.

### C. Paper ↔ code

| Paper | Code |
| --- | --- |
| Eq. 1 (vorticity equation), forcing, filter | `step()`, `nl()`, `FILT`, `WBG` in the engine block of `sims/v1-vortex-pair.html` |
| Outcome rules | `track()`, `classify()`, `survivorCirculation()` in the engine |
| Thin-film colour | `LUT` and `render()` in the engine |
| Posterize / Horn–Schunck / cores / STLSQ | `pipeline/posterize.py`, `flow.py`, `vortices.py`, `sindy.py` |
| Default parameters (appendix) | `DEFAULTS` in the engine |

### D. Simulation stress tests

- Does peak vorticity ever grow? It shouldn't in 2D viscous flow (Lesson 1).
- Increase `N` to 128 for a few cases. Do outcomes change near the boundaries?
- Change `orbits` (the horizon). Panel C of Fig. 3 should shift. That's expected, and the paper should say so.
- Does the classifier ever call slow viscous decay "straining out"? (Lesson 2 was meant to fix that.)

### E. Pipeline honesty checks

- The pipeline must never read truth fields except to **score** itself. `analyze()` reads `run.field()` only for error metrics. `track()` reads truth only for the starting positions and for scoring. Is that still true? (Using truth starting positions is a soft spot, listed below.)
- Run `pipeline/cli.py` on a folder of recorded frames and check that it needs no truth at all.

### F. Hardware

- BOM totals and the claim of "under $50 core, under $150 with upgrades".
- Pin table vs. firmware constants vs. wiring diagram.
- Power budget: two cold PTC pads on a 3 A adapter.
- Safety: hot surfaces, low voltage only, liquid kept away from electronics.

### G. References

`python3 paper/tools/check_refs.py --online` in CI. Also check that each reference supports the sentence it's attached to.

## 3. Known soft spots

1. **The rig has not been built.** Every rig-to-sim mapping is a hypothesis, and the BOM prices are estimates.
2. **Merger vs. straining out** uses a soft circulation measure (γ ≥ 0.5). Equal pairs near the threshold sometimes come out as "straining out", which is unphysical by symmetry.
3. **One seed, one horizon** for every sweep cell. The boundaries in Fig. 3 are ±1 cell.
4. **The periodic box** removes the mean vorticity and adds image vortices. Both are small at these separations but not zero.
5. **The pipeline's tracker starts from the true initial core positions** in `run_pipeline.py` (the CLI picks the two strongest cores instead).
6. **The spoofed frames** are a rendering model: a flat view, two-beam interference, and a hand-chosen thickness pattern with marbling. Real bubbles will differ.
7. Some bibliography entries carry a URL instead of a DOI (Fujiwhara 1921, Prieto et al. 2003, Kellay 2017) because the DOI couldn't be confirmed offline. The release date of the Physics Girl video is unverified.

## 4. Reporting format

One finding per item: **severity** (blocker / major / minor / nit), **location** (file:line or figure/section), **claim**, **evidence**, **suggested fix**.

## 5. Please don't

Touch `TODO(author)` or `TODO(builder)` items or the credit fields, hand-edit results or figures, or fork the solver into a second implementation.
