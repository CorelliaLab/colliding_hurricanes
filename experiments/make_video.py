"""Render media/colliding-hurricanes.mp4 from the recorded runs (no screen recording).

    node experiments/record.mjs && python3 experiments/run_pipeline.py && python3 experiments/make_video.py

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
    f.text(0.5, 0.56, title, ha="center", va="center", fontsize=34, family="serif", color=INK)
    f.text(0.5, 0.43, sub, ha="center", va="center", fontsize=15, color=MUTE)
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


def main():
    out = ROOT / "media" / "colliding-hurricanes.mp4"
    with tempfile.TemporaryDirectory() as d:
        wr = Writer(d)
        card(wr, "Colliding Hurricanes", "Two vortices on a soap film: orbit, merge, tear apart, or escape")
        segment(wr, "orbit", 1, "Far apart, they orbit (the Fujiwhara dance)")
        segment(wr, "merger", 2, "Close together, they merge")
        segment(wr, "strain", 3, "A weak vortex gets torn into a spiral arm", step=2)
        segment(wr, "escape", 4, "A background shear pulls them apart")
        pipeline_segment(wr)
        card(wr, "A $45 classroom rig, a phone, and open code",
             "Von Simmons · Claude Opus 5.5 (Anthropic), AI collaborator\ngithub.com/CorelliaLab/colliding_hurricanes", secs=4)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", f"{d}/f_%05d.png",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "26", "-preset", "slow",
                        "-movflags", "+faststart", str(out)], check=True)
        shutil.copy(pathlib.Path(d) / "f_00120.png", ROOT / "media" / "poster.png")
    print("wrote", out, f"{out.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
