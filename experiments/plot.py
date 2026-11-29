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


def load_sweep(sweep):
    return json.loads((RES / f"outcome_{sweep}.json").read_text())["cases"]


def load_equations():
    return json.loads((RES / "equations.json").read_text())["orbit_law"]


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
    C = load_sweep(sweep)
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
    eq = load_equations()
    fig, ax = plt.subplots(figsize=(5.4, 3.6))
    dd = np.linspace(1.05, 2.3, 100)
    th = eq["theory"]
    ax.plot(dd, th["coefficient"] * dd ** -2, color=S2, lw=2, label="point-vortex law Γ/(2π d²)")
    for name, col, mk, lab in [("truth", INK, "s", "simulation tracker"), ("camera", S1, "o", "camera pipeline")]:
        pr = eq[name]["per_run"]
        r = np.array(pr["runs"])
        ax.plot(r[:, 0], r[:, 1], mk, color=col, ms=8, mec="white", mew=1.2, zorder=3)
        ax.plot(dd, pr["prefactor"] * dd ** pr["exponent"], color=col, lw=1.4, ls="--",
                label=f"{lab}: {pr['prefactor']:.1f} d^{pr['exponent']:.1f}")
    ax.set_xscale("log"); ax.set_yscale("log")
    from matplotlib.ticker import FixedLocator, NullFormatter, ScalarFormatter
    ax.xaxis.set_major_locator(FixedLocator([1.2, 1.5, 1.8, 2.1])); ax.yaxis.set_major_locator(FixedLocator([0.5, 1, 2, 4, 6]))
    for axis in (ax.xaxis, ax.yaxis):
        axis.set_major_formatter(ScalarFormatter()); axis.set_minor_formatter(NullFormatter())
    ax.set_xlabel("separation d (median over the run)"); ax.set_ylabel("orbit rate (mean dθ/dt)")
    ax.set_title("Recovering the orbit law from four runs")
    ax.grid(color=GRID, lw=0.6, which="both"); ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=7.5)
    save(fig, "fig_orbit_law.png")


# ---------------------------------------------------------------- explainer: field -> numbers -> law -> rule
G1_DEFAULT = 20  # engine DEFAULTS.G1; the sweep JSON stores only the parameters that vary


def spin_rate(c):
    """Point-vortex orbit rate of a sweep case at its launch separation, (G1 + G2) / (2 pi d0^2)."""
    return G1_DEFAULT * (1 + c["ratio"]) / (2 * np.pi * c["d0"] ** 2)


def fig_explainer():
    eq = load_equations()
    fig, axs = plt.subplots(2, 2, figsize=(10, 8.4), gridspec_kw={"wspace": 0.3, "hspace": 0.38})
    axs = axs.ravel()
    # A: the vector field the camera gives
    run = Run("orbit")
    z = np.load(run.dir / "out" / "estfields.npz")
    tr = np.load(run.dir / "out" / "tracks.npz")
    k = len(z["t"]) // 3
    R = z["u"].shape[-1]
    L = run.L
    st = R // 16
    yy, xx = np.mgrid[st // 2:R:st, st // 2:R:st]
    a = axs[0]
    a.imshow(run.frame(k), extent=(0, L, L, 0))
    a.quiver(xx * L / R, yy * L / R, z["u"][k][st // 2::st, st // 2::st], -z["v"][k][st // 2::st, st // 2::st],
             color="white", edgecolor=INK, linewidth=0.5, width=0.007, headwidth=4)
    j = np.argmin(np.abs(tr["t"] - z["t"][k]))
    a.plot([tr["xA"][j], tr["xB"][j]], [tr["yA"][j], tr["yB"][j]], "o", color=S2, ms=8, mec="white", mew=1.4)
    a.set_xlim(0, L); a.set_ylim(L, 0); a.set_xticks([]); a.set_yticks([])
    for sp in a.spines.values():
        sp.set_visible(False)
    a.set_title("1. Film colours → flow arrows → two cores")
    # B: the cores become two numbers: separation and angle
    t = tr["t"] / run.meta["torb"]
    for (xa, ya, xb, yb, col, lab) in [(tr["txA"], tr["tyA"], tr["txB"], tr["tyB"], INK, "simulation tracker"),
                                       (tr["xA"], tr["yA"], tr["xB"], tr["yB"], S1, "camera pipeline")]:
        ok = np.isfinite(xa) & np.isfinite(xb)
        th = np.unwrap(np.arctan2(yb[ok] - ya[ok], xb[ok] - xa[ok]))
        th = np.abs(th - th[0]) / (2 * np.pi)
        axs[1].plot(t[ok], th, color=col, lw=1.8 if col == INK else 0, marker=None if col == INK else "o", ms=3, label=lab)
    axs[1].set_xlabel("time / orbit period"); axs[1].set_ylabel("turns completed")
    axs[1].set_title("2. Track the angle: its slope is the spin rate")
    axs[1].grid(color=GRID, lw=0.6); axs[1].set_axisbelow(True); axs[1].legend(frameon=False, fontsize=7.5)
    # C: spin rate vs separation across runs gives the equation
    dd = np.linspace(1.1, 2.25, 80)
    pr = eq["camera"]["per_run"]
    r = np.array(pr["runs"])
    axs[2].plot(dd, eq["theory"]["coefficient"] * dd ** -2, color=S2, lw=2, label="theory: (Γ₁+Γ₂) / 2πd²")
    axs[2].plot(r[:, 0], r[:, 1], "o", color=S1, ms=8, mec="white", mew=1.2, zorder=3, label="four camera runs")
    axs[2].plot(dd, pr["prefactor"] * dd ** pr["exponent"], color=S1, lw=1.4, ls="--",
                label=f"fit: {pr['prefactor']:.1f} d^{pr['exponent']:.1f}")
    axs[2].set_xlabel("separation d"); axs[2].set_ylabel("spin rate dθ/dt")
    axs[2].set_title("3. Compare runs: closer pairs spin faster")
    axs[2].grid(color=GRID, lw=0.6); axs[2].set_axisbelow(True); axs[2].legend(frameon=False, fontsize=7.5)
    # D: the law turns into a rule: shear against spin rate decides escape
    C = [c for c in load_sweep("shear") if c["shear"] >= 0]
    for out in ["orbit", "merger", "escape"]:
        cs = [c for c in C if c["outcome"] == out]
        axs[3].plot([c["shear"] / spin_rate(c) for c in cs], [c["ab"] for c in cs], "o",
                    color=OUTC[out][0], ms=7, mec="white", mew=1.2, ls="", label=LABEL[out])
    esc = [c["shear"] / spin_rate(c) for c in C if c["outcome"] == "escape"]
    stay = [c["shear"] / spin_rate(c) for c in C if c["outcome"] != "escape"]
    xb = 0.5 * (min(esc) + max(stay))
    axs[3].axvline(xb, color=INK, lw=1.2, ls="--")
    axs[3].text(xb + 0.06, 0.125, f"escape above ≈ {xb:.1f}", fontsize=8, color=INK)
    axs[3].set_xlabel("shear ÷ spin rate"); axs[3].set_ylabel("core size / separation, a / d₀")
    axs[3].set_title("4. The rule: shear beats spin → escape")
    axs[3].grid(color=GRID, lw=0.6); axs[3].set_axisbelow(True)
    axs[3].legend(frameon=False, fontsize=7.5, loc="upper right")
    save(fig, "fig_explainer.png")


def copy_hardware():
    import shutil
    for n in ["side_view.png", "wiring.png", "top_view.png", "cad_cradle.png"]:
        shutil.copy(ROOT / "hardware" / "img" / n, FIG / f"hw_{n}")


if __name__ == "__main__":
    FIG.mkdir(parents=True, exist_ok=True)
    only = sys.argv[1:]
    for fn in [fig_teaser, fig_outcome_maps, fig_pipeline, fig_flow_error, fig_tracks, fig_orbit_law, fig_explainer, copy_hardware]:
        if not only or fn.__name__ in only:
            fn()
