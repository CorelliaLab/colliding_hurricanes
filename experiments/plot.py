"""Regenerate every paper figure from experiments/results/*.json and experiments/data/ recordings.

    python3 experiments/plot.py

Inputs:  results/outcome_{ratio,shear,Re}.json (run_sweeps.mjs), results/pipeline.json and
         results/equations.json (run_pipeline.py), data/<case>/ (record.mjs, gitignored).
Outputs: paper/figures/*.png
"""
import json
import pathlib
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pipeline.frames import Run  # noqa: E402

RES, FIG = ROOT / "experiments" / "results", ROOT / "paper" / "figures"
INK, MUTE, GRID = "#2b3440", "#6b7480", "#e2ddd4"
S1, S2, S3 = "#257de0", "#f47230", "#00b894"  # categorical slots 1-3 (validated all-pairs)
OUTC = {"orbit": (S1, None, "o"), "merger": (S2, None, "M"), "straining-out": (S2, "////", "S"), "escape": (S3, None, "E")}
LABEL = {"orbit": "orbit", "merger": "merger (inelastic)", "straining-out": "straining out (inelastic)", "escape": "escape (elastic)"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": MUTE, "axes.labelcolor": INK,
                     "xtick.color": MUTE, "ytick.color": MUTE, "text.color": INK, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.titlesize": 9.5, "axes.titleweight": "bold",
                     "axes.titlelocation": "left", "figure.dpi": 100})


def save(fig, name):
    fig.savefig(FIG / name, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", name)


def vort_img(w):
    m = np.abs(w).max() or 1
    return dict(X=w, cmap="RdBu_r", vmin=-m, vmax=m, origin="upper", interpolation="bilinear")


# ---------------------------------------------------------------- teaser
def fig_teaser():
    cases = [("orbit", "Orbit"), ("merger", "Merger"), ("strain", "Straining out"), ("escape", "Escape")]
    fig, axs = plt.subplots(2, 4, figsize=(10, 5.2), gridspec_kw={"hspace": 0.06, "wspace": 0.04})
    for j, (c, title) in enumerate(cases):
        run = Run(c)
        k = {"orbit": run.frames // 2, "merger": int(run.frames * 0.22), "strain": int(run.frames * 0.3), "escape": run.frames - 1}[c]
        axs[0, j].imshow(run.frame(k), interpolation="bilinear")
        w, _, _ = run.field(k)
        axs[1, j].imshow(**vort_img(w))
        axs[0, j].set_title(f"{title}  (t = {run.times[k] / run.meta['torb']:.2f} T)", fontsize=9, loc="left")
        for a in axs[:, j]:
            a.set_xticks([]); a.set_yticks([])
            for s in a.spines.values():
                s.set_visible(False)
    axs[0, 0].set_ylabel("spoofed camera frame", fontsize=8.5)
    axs[1, 0].set_ylabel("true vorticity", fontsize=8.5)
    save(fig, "fig_teaser.png")


# ---------------------------------------------------------------- outcome maps
def outcome_panel(ax, sweep, key, ylabel, logy=False):
    C = json.loads((RES / f"outcome_{sweep}.json").read_text())["cases"]
    xs, ys = sorted({c["ab"] for c in C}), sorted({c[key] for c in C})
    dx = (xs[1] - xs[0])
    for c in C:
        col, hatch, letter = OUTC[c["outcome"]]
        i, j = xs.index(c["ab"]), ys.index(c[key])
        ax.add_patch(Rectangle((c["ab"] - dx / 2 + 0.0008, j - 0.46), dx - 0.0016, 0.92, fc=col, ec="white",
                               hatch=hatch, lw=0.0, alpha=0.9))
        ax.text(c["ab"], j, letter, ha="center", va="center", fontsize=6.5, color="white", weight="bold")
    ax.set_xlim(xs[0] - dx / 2, xs[-1] + dx / 2)
    ax.set_ylim(-0.5, len(ys) - 0.5)
    ax.set_yticks(range(len(ys)))
    ax.set_yticklabels([f"{y:g}" for y in ys], fontsize=7.5)
    ax.set_xlabel("core size / separation, a / d₀")
    ax.set_ylabel(ylabel)
    ax.axvline(0.24, color=INK, lw=1.2, ls="--")
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)


def fig_outcome_maps():
    fig, axs = plt.subplots(1, 3, figsize=(12, 3.9), gridspec_kw={"wspace": 0.32})
    outcome_panel(axs[0], "ratio", "ratio", "strength ratio Γ₂ / Γ₁")
    axs[0].set_title("A. Unequal pairs (no shear, Re = 10⁴)")
    outcome_panel(axs[1], "shear", "shear", "background shear dU/dy at the pair")
    axs[1].set_title("B. Background shear (equal pair, Re = 10⁴)")
    outcome_panel(axs[2], "Re", "Re", "Reynolds number Γ₁ / ν")
    axs[2].set_title("C. Viscosity (equal pair, no shear)")
    axs[2].text(0.243, len(json.loads((RES / "outcome_Re.json").read_text())["cases"]) / 9 - 0.45,
                "a/d₀ = 0.24\n(Meunier et al.)", fontsize=7, color=INK, va="top")
    handles = [Patch(fc=OUTC[k][0], hatch=OUTC[k][1], ec="white", label=f"{OUTC[k][2]}  {LABEL[k]}") for k in OUTC]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.5, -0.1), fontsize=8.5)
    save(fig, "fig_outcome_maps.png")


# ---------------------------------------------------------------- pipeline montage
def fig_pipeline():
    run = Run("merger")
    z = np.load(run.dir / "out" / "sample.npz")
    fig, axs = plt.subplots(1, 4, figsize=(11, 3.1), gridspec_kw={"wspace": 0.05})
    axs[0].imshow(z["frame"], interpolation="bilinear"); axs[0].set_title("1. spoofed frame")
    axs[1].imshow(z["post"], interpolation="nearest"); axs[1].set_title(f"2. posterized ({len(z['palette'])} colours)")
    R = z["U"].shape[0]
    s = R // 20
    yy, xx = np.mgrid[0:R:s, 0:R:s]
    m = np.abs(z["wt"]).max()
    axs[2].imshow(z["we"], cmap="RdBu_r", vmin=-m, vmax=m, interpolation="bilinear")
    axs[2].quiver(xx, yy, z["U"][::s, ::s], -z["V"][::s, ::s], color=INK, width=0.004, scale=R * 0.9)
    axs[2].set_title("3. optical flow + its vorticity")
    axs[3].imshow(z["wt"], cmap="RdBu_r", vmin=-m, vmax=m, interpolation="bilinear")
    axs[3].quiver(xx, yy, z["UT"][::s, ::s], -z["VT"][::s, ::s], color=INK, width=0.004, scale=R * 0.9)
    axs[3].set_title("4. truth (same colour scale)")
    for a in axs:
        a.set_xticks([]); a.set_yticks([])
        for sp in a.spines.values():
            sp.set_visible(False)
    save(fig, "fig_pipeline.png")


# ---------------------------------------------------------------- flow error
def fig_flow_error():
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.2), gridspec_kw={"wspace": 0.25})
    names = [("orbit", "-"), ("merger", "--"), ("strain", ":")]
    for c, ls in names:
        run = Run(c)
        z = np.load(run.dir / "out" / "flowscore.npz")
        T = run.meta["torb"]
        axs[0].plot(z["t"] / T, z["rel_post"], color=S1, lw=1.6, ls=ls)
        axs[0].plot(z["t_raw"] / T, z["rel_raw"], color=S2, lw=1.6, ls=ls)
        axs[1].plot(z["t"] / T, z["wcorr_post"], color=S1, lw=1.6, ls=ls)
        axs[1].plot(z["t_raw"] / T, z["wcorr_raw"], color=S2, lw=1.6, ls=ls)
    axs[0].set_ylabel("relative RMS velocity error"); axs[0].set_title("A. Velocity error vs truth")
    axs[1].set_ylabel("correlation with true vorticity"); axs[1].set_title("B. Vorticity agreement")
    for a in axs:
        a.set_xlabel("time / point-vortex orbit period T")
        a.grid(color=GRID, lw=0.6); a.set_axisbelow(True)
    axs[0].set_ylim(0, None); axs[1].set_ylim(0, 1)
    h = [plt.Line2D([], [], color=S1, lw=2, label="posterized frames"), plt.Line2D([], [], color=S2, lw=2, label="raw frames")]
    h += [plt.Line2D([], [], color=MUTE, ls=ls, lw=1.6, label=c) for c, ls in names]
    fig.legend(handles=h, loc="lower center", ncol=5, frameon=False, bbox_to_anchor=(0.5, -0.1))
    save(fig, "fig_flow_error.png")


# ---------------------------------------------------------------- tracks
def fig_tracks():
    fig, axs = plt.subplots(1, 3, figsize=(10.5, 3.6), gridspec_kw={"wspace": 0.12})
    for a, c in zip(axs, ["orbit", "merger", "escape"]):
        run = Run(c)
        z = np.load(run.dir / "out" / "tracks.npz")
        L = run.L
        a.imshow(run.frame(0), extent=(0, L, L, 0), alpha=0.35)
        a.plot(z["txA"], z["tyA"], color=INK, lw=1.4); a.plot(z["txB"], z["tyB"], color=INK, lw=1.4)
        ok = z["n"] >= 1
        a.plot(z["xA"][ok], z["yA"][ok], "o", color=S1, ms=3.2, mew=0)
        a.plot(z["xB"][ok], z["yB"][ok], "o", color=S2, ms=3.2, mew=0)
        a.set_xlim(0, L); a.set_ylim(L, 0); a.set_aspect("equal")
        a.set_xticks([]); a.set_yticks([])
        a.set_title(c.capitalize())
    h = [plt.Line2D([], [], color=INK, lw=1.6, label="true core tracks"),
         plt.Line2D([], [], marker="o", ls="", color=S1, label="camera: core A"),
         plt.Line2D([], [], marker="o", ls="", color=S2, label="camera: core B")]
    fig.legend(handles=h, loc="lower center", ncol=3, frameon=False, bbox_to_anchor=(0.5, -0.05))
    save(fig, "fig_tracks.png")


# ---------------------------------------------------------------- orbit law
def fig_orbit_law():
    eq = json.loads((RES / "equations.json").read_text())["orbit_law"]
    from pipeline import sindy
    fig, ax = plt.subplots(figsize=(5.4, 3.6))
    for name, col, lab in [("truth", INK, "simulation tracker"), ("camera", S1, "camera pipeline")]:
        pts = []
        for f in ["fam_12", "fam_15", "fam_18", "fam_21"]:
            run = Run(f)
            if name == "truth":
                tr = run.truth_tracks(); ok = tr["n"] >= 2
                t, d, th = tr["t"][ok], tr["d"][ok], tr["th"][ok]
            else:
                z = np.load(run.dir / "out" / "tracks.npz"); ok = z["n"] >= 2
                t = z["t"][ok]; dx, dy = (z["xB"] - z["xA"])[ok], (z["yB"] - z["yA"])[ok]
                d, th = np.hypot(dx, dy), np.unwrap(np.arctan2(dy, dx))
            _, dth = sindy.smooth_derivative(t, th, window=9)
            pts.append((d[4:-4], dth[4:-4]))
        d = np.concatenate([p[0] for p in pts]); w = np.concatenate([p[1] for p in pts])
        ax.plot(d, w, "o", color=col, ms=2.6, alpha=0.55, mew=0, label=lab)
    th = eq["theory"]
    dd = np.linspace(0.9, 2.6, 100)
    ax.plot(dd, th["coefficient"] * dd ** -2, color=S2, lw=2, label="point-vortex law Γ/(2π d²)")
    pc = eq["camera"]["power_law"]
    ax.plot(dd, pc["prefactor"] * dd ** pc["exponent"], color=S1, lw=1.4, ls="--",
            label=f"camera fit: {pc['prefactor']:.2f} d^{pc['exponent']:.2f}")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("separation d"); ax.set_ylabel("orbit rate dθ/dt")
    ax.set_title("Recovering the orbit law from four separations")
    ax.grid(color=GRID, lw=0.6, which="both"); ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=7.5)
    save(fig, "fig_orbit_law.png")


def copy_hardware():
    import shutil
    for n in ["side_view.png", "wiring.png", "top_view.png", "cad_cradle.png"]:
        shutil.copy(ROOT / "hardware" / "img" / n, FIG / f"hw_{n}")


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    only = sys.argv[1:]
    for fn in [fig_teaser, fig_outcome_maps, fig_pipeline, fig_flow_error, fig_tracks, fig_orbit_law, copy_hardware]:
        if not only or fn.__name__ in only:
            fn()
