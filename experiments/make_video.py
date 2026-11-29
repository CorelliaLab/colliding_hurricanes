"""Render media/colliding-hurricanes.mp4 from the recorded runs (no screen recording).

    node experiments/record.mjs && python3 experiments/run_pipeline.py && python3 experiments/make_video.py
    python3 experiments/make_video.py --gifs-only     # re-cut media/gifs/ from the existing video

1280x720, 30 fps, H.264, +faststart. Needs ffmpeg.
"""
import pathlib
import shutil
import subprocess
import sys
import tempfile

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pipeline import posterize  # noqa: E402
from pipeline.frames import Run  # noqa: E402

sys.path.insert(0, str(ROOT / "experiments"))
import plot as P  # noqa: E402  (shared loaders and spin_rate; figure style is reset below)

plt.rcdefaults()

W, H, DPI = 12.8, 7.2, 100
BG, INK, MUTE, ACC = "#f6f3ee", "#2b3440", "#6b7480", "#2e8f88"
FPS = 30


class Writer:
    def __init__(self, d):
        self.d, self.n = pathlib.Path(d), 0

    def fig(self):
        f = plt.figure(figsize=(W, H), dpi=DPI, facecolor=BG)
        return f

    def add(self, f, repeat=1):
        p = self.d / f"f_{self.n:05d}.png"
        f.savefig(p, dpi=DPI, facecolor=BG)
        plt.close(f)
        self.n += 1
        for _ in range(repeat - 1):
            shutil.copy(p, self.d / f"f_{self.n:05d}.png")
            self.n += 1


def card(wr, title, sub, secs=2.5):
    f = wr.fig()
    f.text(0.5, 0.6, title, ha="center", va="center", fontsize=34, family="serif", color=INK)
    f.text(0.5, 0.5, sub, ha="center", va="top", fontsize=15, color=MUTE, linespacing=1.6)
    wr.add(f, int(secs * FPS))


def segment(wr, case, num, caption, step=1, hold=0.6, repeat=2):
    run = Run(case)
    ks = list(range(0, run.frames, step))
    for i, k in enumerate(ks):
        f = wr.fig()
        a1 = f.add_axes([0.06, 0.12, 0.42, 0.75]); a2 = f.add_axes([0.52, 0.12, 0.42, 0.75])
        a1.imshow(run.frame(k), interpolation="bilinear")
        w, _, _ = run.field(k)
        m = np.abs(run.field(0)[0]).max()
        a2.imshow(w, cmap="RdBu_r", vmin=-m, vmax=m, interpolation="bilinear")
        for a in (a1, a2):
            a.set_xticks([]); a.set_yticks([])
            for s in a.spines.values():
                s.set_visible(False)
        f.text(0.06, 0.92, f"{num}. {caption}", fontsize=20, color=INK, family="serif")
        f.text(0.06, 0.06, "spoofed bubble (simulated camera)", fontsize=11, color=MUTE)
        f.text(0.52, 0.06, f"true vorticity   t = {run.times[k] / run.meta['torb']:.2f} orbit periods", fontsize=11, color=MUTE)
        wr.add(f, int(hold * FPS) if i == len(ks) - 1 else repeat)


def pipeline_segment(wr, case="merger", num=5, step=1, repeat=2):
    run = Run(case)
    z = np.load(run.dir / "out" / "estfields.npz")
    pal = posterize.fit_palette(run.frame(0), k=8)
    m = np.percentile(np.abs(z["w"]), 99.5)
    for k in range(0, len(z["t"]), step):
        f = wr.fig()
        axs = [f.add_axes([0.03 + 0.32 * i, 0.15, 0.3, 0.68]) for i in range(3)]
        axs[0].imshow(run.frame(k), interpolation="bilinear")
        axs[1].imshow(posterize.apply_palette(run.frame(k), pal)[1], interpolation="nearest")
        axs[2].imshow(z["w"][k], cmap="RdBu_r", vmin=-m, vmax=m, interpolation="bilinear")
        for a, t in zip(axs, ["camera frame", "posterized (8 colours)", "vorticity from optical flow"]):
            a.set_xticks([]); a.set_yticks([])
            for s in a.spines.values():
                s.set_visible(False)
            a.set_title(t, fontsize=12, color=MUTE)
        f.text(0.03, 0.9, f"{num}. Colours to flow, with deterministic code", fontsize=20, color=INK, family="serif")
        wr.add(f, repeat)


# ---------------------------------------------------------------- explainer: field -> numbers -> law -> rule
def _axes_style(a):
    a.set_facecolor(BG)
    for sp in ("top", "right"):
        a.spines[sp].set_visible(False)
    a.tick_params(labelsize=12, colors=MUTE)
    a.grid(color="#e2ddd4", lw=0.8)
    a.set_axisbelow(True)


def caption(f, num, title, body):
    f.text(0.06, 0.92, f"{num}. {title}", fontsize=20, color=INK, family="serif")
    f.text(0.06, 0.04, body, fontsize=13, color=MUTE)


def numbers_segment(wr, num=6, step=1, repeat=2):
    run = Run("orbit")
    z = np.load(run.dir / "out" / "estfields.npz")
    tr = np.load(run.dir / "out" / "tracks.npz")
    L, R = run.L, z["u"].shape[-1]
    st = R // 14
    yy, xx = np.mgrid[st // 2:R:st, st // 2:R:st]
    T = tr["t"] / run.meta["torb"]
    ok = np.isfinite(tr["xA"]) & np.isfinite(tr["xB"])
    th = np.full(len(T), np.nan)
    th[ok] = np.unwrap(np.arctan2(tr["yB"][ok] - tr["yA"][ok], tr["xB"][ok] - tr["xA"][ok]))
    th = np.abs(th - th[ok][0]) / (2 * np.pi)
    slope = np.polyfit(T[ok], th[ok], 1)
    for k in range(0, len(z["t"]), step):
        f = wr.fig()
        a = f.add_axes([0.06, 0.13, 0.42, 0.75])
        a.imshow(run.frame(k), extent=(0, L, L, 0))
        a.quiver(xx * L / R, yy * L / R, z["u"][k][st // 2::st, st // 2::st], -z["v"][k][st // 2::st, st // 2::st],
                 color="white", edgecolor=INK, linewidth=0.5, width=0.006, headwidth=4)
        j = int(np.argmin(np.abs(tr["t"] - z["t"][k])))
        if ok[j]:
            a.plot([tr["xA"][j], tr["xB"][j]], [tr["yA"][j], tr["yB"][j]], "-", color=INK, lw=2)
            a.plot([tr["xA"][j], tr["xB"][j]], [tr["yA"][j], tr["yB"][j]], "o", color="#f47230", ms=11, mec="white", mew=2)
        a.set_xlim(0, L); a.set_ylim(L, 0); a.set_xticks([]); a.set_yticks([])
        for sp in a.spines.values():
            sp.set_visible(False)
        b = f.add_axes([0.58, 0.2, 0.36, 0.62])
        _axes_style(b)
        b.plot(T[:j + 1], th[:j + 1], "o", color="#257de0", ms=4)
        if j > len(T) * 0.6:
            b.plot(T, np.polyval(slope, T), "--", color=INK, lw=1.5)
            b.text(0.05, 0.85, f"slope = spin rate", fontsize=14, color=INK)
        b.set_xlim(0, 1.02); b.set_ylim(-0.03, max(0.9, np.nanmax(th) + 0.05))
        b.set_xlabel("time (orbit periods)", fontsize=13, color=INK); b.set_ylabel("angle θ (turns)", fontsize=13, color=INK)
        caption(f, num, "From arrows to two numbers",
                "Where the arrows curl there is a core. Keep only the two cores: their distance d and the angle θ between them.")
        wr.add(f, repeat if k + step < len(z["t"]) else FPS * 2)


def law_segment(wr, num=7):
    eq = P.load_equations()
    pr, th = eq["camera"]["per_run"], eq["theory"]
    r = np.array(pr["runs"])
    dd = np.linspace(1.1, 2.25, 80)
    stages = [(i, False, False, 1.0) for i in range(1, 5)] + [(4, True, False, 3.0), (4, True, True, 5.0)]
    for n, fit, theory, secs in stages:
        f = wr.fig()
        b = f.add_axes([0.1, 0.17, 0.5, 0.68])
        _axes_style(b)
        b.plot(r[:n, 0], r[:n, 1], "o", color="#257de0", ms=14, mec="white", mew=2, zorder=3, label="one camera run each")
        if fit:
            b.plot(dd, pr["prefactor"] * dd ** pr["exponent"], "--", color="#257de0", lw=2,
                   label=f"fit: {pr['prefactor']:.1f} × $d^{{{pr['exponent']:.1f}}}$")
        if theory:
            b.plot(dd, th["coefficient"] * dd ** -2, color="#f47230", lw=2.5, label="theory: (Γ₁+Γ₂) / (2π d²)")
        b.set_xlim(1.05, 2.3); b.set_ylim(0, 5.6)
        b.set_xlabel("separation d", fontsize=13, color=INK); b.set_ylabel("spin rate dθ/dt", fontsize=13, color=INK)
        b.legend(frameon=False, fontsize=13, loc="upper right")
        notes = ["Each run gives one point:", "its separation and its spin rate."]
        if fit:
            notes += ["", "The points fall on a curve.", "Fitting the curve is the", "\"find the equation\" step."]
        if theory:
            notes += ["", "Theory has the same shape.", "Its height is the vortices'", "strength, so the curve", "measures them too. The camera", "sits low because it sees",
                      "the flow at about half speed."]
        f.text(0.66, 0.8, "\n".join(notes), fontsize=14, color=INK, va="top", linespacing=1.4)
        caption(f, num, "Many runs make one equation: closer pairs spin faster", "")
        wr.add(f, int(secs * FPS))


def rule_segment(wr, num=8):
    C = [c for c in P.load_sweep("shear") if c["shear"] >= 0]
    x = np.array([c["shear"] / P.spin_rate(c) for c in C])
    order = np.argsort(x)
    col = {"orbit": "#257de0", "merger": "#f47230", "escape": "#00b894"}
    esc = x[[c["outcome"] == "escape" for c in C]]
    stay = x[[c["outcome"] != "escape" for c in C]]
    xb = 0.5 * (esc.min() + stay.max())
    nfr = 90
    for i in range(nfr + 4 * FPS):
        show = order[:int(len(C) * min(1, (i + 1) / nfr))]
        f = wr.fig()
        b = f.add_axes([0.1, 0.17, 0.52, 0.68])
        _axes_style(b)
        for out, cc in col.items():
            sel = [k for k in show if C[k]["outcome"] == out]
            b.plot(x[sel], [C[k]["ab"] for k in sel], "o", color=cc, ms=11, mec="white", mew=1.5, ls="", label=out)
        b.set_xlim(-0.15, 4.3); b.set_ylim(0.11, 0.29)
        b.set_xlabel("background shear ÷ spin rate", fontsize=13, color=INK)
        b.set_ylabel("core size ÷ separation", fontsize=13, color=INK)
        b.legend(handles=[plt.Line2D([], [], marker="o", ls="", color=cc, ms=10, label=o) for o, cc in col.items()],
                 frameon=False, fontsize=13, loc="upper right")
        text = ["The spin rate is the pair's clock.", "Compare the background shear", "with it, one simulation per dot."]
        if i >= nfr:
            b.axvline(xb, color=INK, lw=1.8, ls="--")
            text += ["", f"Shear faster than about {xb:.1f}×", "the spin rate pulls them apart."]
        f.text(0.67, 0.8, "\n".join(text), fontsize=14, color=INK, va="top", linespacing=1.4)
        caption(f, num, "The rule: when shear beats spin, they escape", "Simulation results. On a real bubble the 0.4 is a hypothesis to test.")
        wr.add(f, 1)


def summary_card(wr):
    card(wr, "Each outcome is one ratio crossing a threshold",
         "core size ÷ separation above ~0.2  →  merge\n"
         "weak ÷ strong vortex small  →  the weak one is torn apart\n"
         "shear ÷ spin rate above ~0.4  →  escape\n\n"
         "(measured in the simulation; a real bubble will test them)", secs=6)


# One looping GIF per numbered segment (no title cards), cut by time from the finished video as the
# Open Perspective template asks: 640 px wide, 15 fps, 96-colour palette, bayer dither, each under ~20 s.
# Segment times are written to experiments/video_segments.json at render time.
SEG_FILE = ROOT / "experiments" / "video_segments.json"
GIFS = [("orbit", "1-far-apart-they-orbit"), ("merger", "2-close-together-they-merge"),
        ("strain", "3-a-weak-vortex-is-torn-apart"), ("escape", "4-shear-pulls-them-apart"),
        ("pipeline", "5-colours-to-flow"), ("numbers", "6-arrows-to-two-numbers"),
        ("law", "7-closer-pairs-spin-faster"), ("rule", "8-shear-beats-spin")]
GIF_MAX_S = 20


def make_gifs(video):
    import json
    segs = json.loads(SEG_FILE.read_text())
    gdir = ROOT / "media" / "gifs"
    gdir.mkdir(parents=True, exist_ok=True)
    for key, name in GIFS:
        t0, t1 = segs[key]
        speed = max(1.0, round((t1 - t0) / GIF_MAX_S + 0.49))  # 1x unless that would pass ~20 s
        vf = (f"setpts=PTS/{speed},fps=15,scale=640:-1:flags=lanczos,split[a][b];"
              "[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t0:.3f}", "-to", f"{t1:.3f}", "-i", str(video),
                        "-filter_complex", vf, "-loop", "0", str(gdir / f"{name}.gif")], check=True)
        g = gdir / f"{name}.gif"
        print(f"wrote media/gifs/{name}.gif  {(t1 - t0) / speed:.1f} s at {speed:g}x  {g.stat().st_size / 1e6:.1f} MB")


def main():
    out = ROOT / "media" / "colliding-hurricanes.mp4"
    marks = {}

    def mark(name, fn, *a, **k):
        n0 = wr.n
        fn(wr, *a, **k)
        marks[name] = (n0 / FPS, wr.n / FPS)

    with tempfile.TemporaryDirectory() as d:
        wr = Writer(d)
        card(wr, "Emulating the Fujiwhara Effect", "Colliding vortices on a soap bubble: orbit, merge, tear apart, or escape")
        mark("orbit", segment, "orbit", 1, "Far apart, they orbit (the Fujiwhara dance)")
        mark("merger", segment, "merger", 2, "Close together, they merge")
        mark("strain", segment, "strain", 3, "A weak vortex gets torn into a spiral arm", step=2)
        mark("escape", segment, "escape", 4, "A background shear pulls them apart")
        mark("pipeline", pipeline_segment)
        mark("numbers", numbers_segment)
        mark("law", law_segment)
        mark("rule", rule_segment)
        summary_card(wr)
        card(wr, "A $45 classroom rig, a phone, and open code",
             "Von Simmons · Claude Opus 5.5 (Anthropic), AI collaborator, medium reasoning effort\nNovember 28, 2026 · github.com/CorelliaLab/colliding_hurricanes", secs=4)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{d}/f_%05d.png",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "26", "-preset", "slow",
                        "-movflags", "+faststart", str(out)], check=True)
        shutil.copy(pathlib.Path(d) / "f_00120.png", ROOT / "media" / "poster.png")
    print("wrote", out, f"{out.stat().st_size / 1e6:.1f} MB")
    import json
    SEG_FILE.write_text(json.dumps({k: [round(a, 3), round(b, 3)] for k, (a, b) in marks.items()}, indent=1) + "\n")
    make_gifs(out)

if __name__ == "__main__":
    if "--gifs-only" in sys.argv:  # re-cut the GIFs from the existing video and segment times
        make_gifs(ROOT / "media" / "colliding-hurricanes.mp4")
    else:
        main()
