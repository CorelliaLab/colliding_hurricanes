# AGENTS.md: building on Colliding Hurricanes

You (an AI agent or a human) have been handed a perspective project. It contains an idea, a vortex-collision simulation, a camera-to-equations pipeline, outcome maps, a $45 classroom rig design and a short paper. **None of it has touched a real soap bubble yet.** Your job is to push it somewhere new. This file covers what exists, how the pieces fit together, what's still open, and the house rules.

## The idea in one paragraph

When two hurricanes come close, they start to orbit each other: the **Fujiwhara effect**. The pair then merges, one tears the other apart, or they separate again. Simulating that well is expensive. Kellay's group showed that a heated half soap bubble grows isolated vortices that behave statistically like hurricanes. This project proposes a classroom rig that **launches two vortices on a bubble on purpose**, using two small timed heater pads, and films them with a phone. Deterministic software then turns the frames into posterized images, then into velocity fields, then into equations. The aim is a map of which launch settings give which of the three outcomes, made by high-school students with $50 of parts.

## Repo map

| Path | What | Notes |
| --- | --- | --- |
| `sims/v1-vortex-pair.html` | Two Gaussian vortices on a doubly periodic 2D Navier–Stokes toy, a spoofed thin-film camera view, live core tracking and an outcome label | Single HTML file, no build step. The physics lives in `<script id="engine">`, which has no DOM calls. |
| `experiments/harness.mjs` | Loads the sim's own engine block in a Node VM | One implementation, two users |
| `experiments/run_sweeps.mjs` | Outcome-map sweeps (`ratio`, `shear`, `Re`) using worker threads | → `experiments/results/outcome_*.json` |
| `experiments/record.mjs` | Records spoofed frames (PPM) and true fields (float32) for the showcase runs | → `experiments/data/` (gitignored; regenerate) |
| `experiments/run_pipeline.py` | Runs pipeline steps 3–5 on the recordings and scores them against the truth | → `results/pipeline.json`, `results/equations.json` |
| `experiments/plot.py`, `experiments/paper_numbers.py` | Every figure, and every number quoted in the paper | → `paper/figures/`, `paper/numbers.tex` |
| `experiments/make_video.py` | Project video built from the recorded frames | → `media/colliding-hurricanes.mp4` |
| `pipeline/` | The deterministic pipeline: `posterize.py` → `flow.py` (Horn–Schunck) → `vortices.py` (vorticity, Okubo–Weiss, cores, tracks) → `sindy.py` (sparse regression) | numpy only. `pipeline/cli.py` runs it on any folder of real video frames. |
| `hardware/` | `DESIGN.md`, `BUILD.md` (teacher guide), `bom.csv`, `cad/*.scad` + STL, `firmware/collider/collider.ino`, `make_diagrams.py`, `img/` | Not yet built |
| `paper/` | LaTeX perspective, `refs.bib`, `tools/check_refs.py` | |
| `site/index.html` | Project page | Deployed by `.github/workflows/pages.yml` |
| `media/inspiration/` | The original proposal slides (PDF) | Inspiration, not this project's results |
| `HOW_TO_REVIEW.md` | Optional review guide | Advice, not rules |

## The model (what the sim computes)

Units: the domain is 2π on a side. Parameter names match the `DEFAULTS` object in the engine.

1. **Flow.** 2D incompressible Navier–Stokes in vorticity form, ω_t + u·∇ω = ν∇²ω + F, on an `N`×`N` periodic grid (default 64). It is pseudo-spectral, with an integrating-factor RK4 (viscosity exact), a Hou–Li exponential filter for dealiasing, and a CFL time step (`cfl`). The zero mode of ω is removed (periodic box).
2. **Vortices.** Two Gaussians, ω = Γ/(πa²) exp(−r²/a²), with circulations `G1` and `G1*ratio`, radii `a1` and `a2`, separation `d0`, centred on their centre of vorticity at (π, π).
3. **Background shear.** U(y) = −`shear`·sin y, held steady by the forcing F = ν·ω_bg, so dU/dy = `shear` at the pair. Positive shear has vorticity opposite to the vortices.
4. **Viscosity.** ν = `G1`/`Re`.
5. **Tracking.** Every `track` steps, the engine finds local maxima of ω above a threshold. A core counts as alive while its peak exceeds 25% of what pure viscous spreading would leave of the weaker vortex's initial peak. Identity is kept by nearest assignment.
6. **Outcome (latched).** *Escape*: two cores and separation > 1.5 `d0`. *Inelastic*: one core, or separation < 0.3 `d0`, held for half an orbit period. The inelastic case splits into *merger* or *straining out* by γ = (G_surv − G_big)/G_small ≥ 0.5, measured one orbit period later. *Orbit*: neither, by the horizon of `orbits` point-vortex periods T = 4π²d0²/(Γ₁+Γ₂).
7. **Film.** Film thickness h(x,t) = h₀(X₀(x,t)) follows a backward flow map at `R`×`R` (default 192). h₀ is a smooth seeded pattern plus fine marbling (`texture`, in nm). Colour comes from two-beam thin-film interference integrated against CIE colour-matching functions. `spoof` adds vignette, a glare spot and sensor noise.

## The pipeline (what each deterministic step does)

| Step | Code | Method |
| --- | --- | --- |
| 3. Posterize | `pipeline/posterize.py` | k-means palette (K = 8) fitted once on frame 0, initialised from luminance quantiles, fixed iteration count. The same palette is used for every frame. |
| 4a. Vector field | `pipeline/flow.py` | Multiscale, multichannel Horn–Schunck with warping (α = 0.15, 3 levels, 3 warps, 150 iterations), edge-replicated borders |
| 4b. Structures | `pipeline/vortices.py` | Vorticity, Okubo–Weiss, cores as smoothed vorticity maxima, gated nearest-neighbour tracks |
| 5. Equations | `pipeline/sindy.py` | Sequentially thresholded least squares over a term library: (a) orbit law dθ/dt = f(d); (b) the vorticity equation ω_t = Σ cᵢ·termᵢ |

## House rules

- **The sim stays a single HTML file** with no dependencies and no build step. The physics stays in the DOM-free `engine` block so the harness can run it.
- **Don't fork the physics.** Change the engine, then re-run the harness. Python never re-implements the solver.
- **The pipeline stays deterministic**: no random numbers, fixed iteration counts, numpy only. The same frames must give the same output on any machine.
- **Every figure comes from `experiments/plot.py` and every quoted number from `experiments/paper_numbers.py`.** No hand-edited plots or numbers.
- **References:** every `\cite` resolves in `paper/refs.bib`, and every entry has a DOI or URL. Run `python3 paper/tools/check_refs.py` before committing paper changes. CI also runs `--online`.
- **Honesty.** The sim is a flat, periodic 2D toy, and the bubble is not. The rig is unbuilt. Every rig-to-sim mapping is a hypothesis. Say so wherever it matters.
- **Placeholders** for human-only information are marked `TODO(author)`, and unverified build details are marked `TODO(builder)`. Never invent names, affiliations, prices or measurements.
- **Credit.** Keep the AI-contribution statement accurate if you change who did what.

## Open questions (same list as the paper)

1. **Does a single heater pad make a single vortex?** A local plume may make an opposite-signed pair instead. This is the first bench test, and the rest of the design depends on it.
2. **Rig-to-sim calibration.** Measure how pad azimuth, power ratio and launch length map onto d₀, Γ₂/Γ₁ and a. Then compare real outcome maps with Fig. 3.
3. **Curvature.** The sim is flat and periodic, and the bubble is a sphere cap with gravity and a temperature gradient. Port the engine to a spherical cap, or at least un-project the camera view of the dome.
4. **Escape without imposed shear.** In the sim, escape needs a background flow. What plays that role on a bubble: the mean convection, the base heating, a turntable?
5. **The merger/straining-out boundary.** γ is a soft measure near γ = 0.5. Find a sharper, contour-based one (Dritschel & Waugh used contour surgery).
6. **Better optical flow on film colours.** The aperture problem inside uniformly coloured cores is the main error. Try colour-ordered (hue-angle) flow, or seed the film with tracer particles.
7. **Equations from real data.** Recover the vorticity equation, and the orbit law with its viscous correction, from real clips. How many runs do you need?
8. **Fujiwhara statistics.** With dozens of runs per setting, are outcomes repeatable, or sensitive to tiny changes in the launch, as the original proposal guessed?

## Suggested first tasks for an agent

- Run `node experiments/run_sweeps.mjs ratio` and `python3 experiments/plot.py fig_outcome_maps`. Check that the figure regenerates.
- Add a "two vortex pairs" mode to the engine (four vortices: two dipoles) so the sim covers risk 1 in `hardware/DESIGN.md`.
- Port the engine's tracker classification to `pipeline/` so a real clip can be labelled merger, orbit or escape automatically. `classify_tracks` in `run_pipeline.py` is a start.
- Implement a dome un-projection (camera above the pole looking at a hemisphere) in `pipeline/`, and test it on spoofed dome renders.
- Write a single-page classroom worksheet from `hardware/BUILD.md` §8.
