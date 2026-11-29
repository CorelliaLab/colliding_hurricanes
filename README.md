# Emulating the Fujiwhara Effect by Colliding Vortices on a Soap Bubble

*Project name: Colliding Hurricanes.* **Two vortices on a soap bubble, launched on purpose, filmed by a phone and turned into equations.**

When two hurricanes come close, they start to orbit each other: the Fujiwhara effect. Then they merge, one tears the other apart, or they separate. This project proposes a classroom rig, about $45 in parts, that launches two vortices on a heated half soap bubble with two timed heater pads. The rig comes with an open, deterministic pipeline that turns the video into posterized images, then velocity fields, then vortex tracks, then fitted equations. The goal is to let high-school students map which conditions produce which outcome.

This repository is a **perspective**, not a result. It contains a runnable simulation, spoofed "camera" frames, the pipeline, outcome maps, a buildable (but **not yet built**) rig design, and a short paper. It's laid out so you can hand the whole thing to an AI coding agent and keep going. Start with [`AGENTS.md`](AGENTS.md).

- **Project site:** https://corellialab.github.io/colliding_hurricanes/ (live once Pages is enabled)
- **Paper:** [`paper/colliding-hurricanes-perspective.pdf`](paper/colliding-hurricanes-perspective.pdf)

![Four outcomes](paper/figures/fig_teaser.png)

## What's here

| Path | What it is |
| --- | --- |
| `sims/v1-vortex-pair.html` | Two vortices on a 2D Navier–Stokes toy, with a live spoofed bubble view, core tracks and an outcome label. Open it in any browser. |
| `pipeline/` | Deterministic frames → posterized → optical-flow vector field → vortex cores → sparse-regression equations. numpy only. `python3 -m pipeline.cli FRAMES --fps 30 --out OUT` runs it on real video frames. |
| `experiments/` | Headless harness (runs the sim's own engine), outcome sweeps, recordings, pipeline scoring, figures, video. |
| `hardware/` | Rig design (`DESIGN.md`), teacher's build guide (`BUILD.md`), `bom.csv`, OpenSCAD CAD + STL, Arduino firmware, wiring and layout diagrams. |
| `paper/` | The perspective paper, bibliography and reference checker. |
| `site/` | GitHub Pages project page. |
| `media/` | Project video and the original proposal slides (`inspiration/`). |
| `AGENTS.md` | Brief for AI agents (and humans): model, pipeline, house rules, open questions, first tasks. |
| `HOW_TO_REVIEW.md` | Optional review guide. |
| `PERSPECTIVE_TEMPLATE.md` | The Open Perspective template this package follows, copied from Slugbot. |

## Reproduce everything

```bash
node experiments/run_sweeps.mjs all        # outcome maps            (~5 min on 4 cores)
node experiments/record.mjs                # spoofed frames + truth  (~3 min)
python3 experiments/run_pipeline.py        # pipeline + equations    (~10 min on 4 cores)
python3 experiments/plot.py                # paper/figures/*.png
python3 experiments/paper_numbers.py      # paper/numbers.tex
python3 experiments/make_video.py          # media/colliding-hurricanes.mp4 (needs ffmpeg)
python3 hardware/make_diagrams.py          # hardware/img/*.png
cd paper && pdflatex colliding-hurricanes && bibtex colliding-hurricanes && pdflatex colliding-hurricanes && pdflatex colliding-hurricanes
```

Requirements: Node 18+, Python 3.10+ with numpy and matplotlib, and optionally ffmpeg, LaTeX and OpenSCAD.

## Credits

- Idea, direction and review: **Von Simmons** (independent researcher; contact via [issues](https://github.com/CorelliaLab/colliding_hurricanes/issues)). The idea began as a proposal for a student research group in March 2026.
- Implementation (simulation, pipeline, experiments, hardware design, paper drafting, site): **Claude Opus 5.5 (Anthropic)**, working as an AI collaborator at medium reasoning effort.
- Released November 28, 2026.
- Format: the Open Perspective template ([`PERSPECTIVE_TEMPLATE.md`](PERSPECTIVE_TEMPLATE.md), copied from [Slugbot](https://github.com/CorelliaLab/slugbot) at commit 8033e97).

## License

Code: MIT (`LICENSE`). Paper, docs, figures and media: CC BY 4.0 (`LICENSE-DOCS.md`). The images inside the original proposal slides (`media/inspiration/`) belong to their creators and are credited there.
