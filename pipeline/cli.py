"""Analyse a folder of frames from a real (or simulated) bubble video.

    python3 -m pipeline.cli FRAMES_DIR --fps 30 --out OUT_DIR [--palette 8] [--alpha 0.15] [--sign 1] [--gate 20]

FRAMES_DIR holds PNG/JPG/PPM frames in name order (e.g. from
`ffmpeg -i run.mp4 -vf "fps=30,scale=384:-1" frames/run_%04d.png`).

Writes to OUT_DIR:
  posterized_####.png   the posterized frames (step 3)
  flow_####.png         vorticity from optical flow with velocity arrows (step 4)
  fields.npz            u, v, vorticity per frame pair, in pixels and pixels/second
  tracks.csv            the two tracked same-sign cores per frame, and their separation
  orbit_fit.txt         orbit rate, a point-vortex circulation estimate and, when the
                        separation varies enough, a sparse fit of d(theta)/dt vs d (step 5)

Everything is in pixel units: you can convert with your own scale (mm per pixel).
Deterministic: same frames and options, same output.
"""
import argparse
import pathlib
import sys

import numpy as np

from . import flow, posterize, sindy, vortices
from .frames import read_png_or_jpg, read_ppm


def load(path):
    return read_ppm(path) if path.suffix.lower() == ".ppm" else read_png_or_jpg(path)


def save_png(path, arr):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.imsave(path, arr)


def flow_png(path, img, u, v, w, cores):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    h, wd = w.shape
    fig, ax = plt.subplots(figsize=(4, 4 * h / wd), dpi=120)
    m = np.percentile(np.abs(w), 99) or 1
    ax.imshow(w, cmap="RdBu_r", vmin=-m, vmax=m)
    s = max(1, wd // 24)
    yy, xx = np.mgrid[0:h:s, 0:wd:s]
    ax.quiver(xx, yy, u[::s, ::s], -v[::s, ::s], color="k", width=0.003, scale=None)
    for x, y, _ in cores:
        ax.plot(x, y, "o", mfc="none", mec="#d9a441", ms=10, mew=2)
    ax.axis("off")
    fig.savefig(path, bbox_inches="tight", pad_inches=0)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("frames")
    ap.add_argument("--fps", type=float, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--palette", type=int, default=8, help="number of posterization colours")
    ap.add_argument("--alpha", type=float, default=0.15, help="Horn-Schunck smoothness")
    ap.add_argument("--sign", type=float, default=1.0, help="+1 to track counter-clockwise cores in image coords, -1 for clockwise")
    ap.add_argument("--gate", type=float, default=20.0, help="max core jump between frames, pixels")
    ap.add_argument("--raw", action="store_true", help="compute flow on the raw frames instead of the posterized ones")
    a = ap.parse_args(argv)
    files = sorted(p for p in pathlib.Path(a.frames).iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg", ".ppm"))
    if len(files) < 2:
        sys.exit("need at least two frames")
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    pal = posterize.fit_palette(load(files[0]), k=a.palette)
    prep = lambda img: flow.gaussian_blur(img.astype(float) / 255.0, 1.5)
    prev_img = load(files[0])
    prev_post = posterize.apply_palette(prev_img, pal)[1]
    save_png(out / "posterized_0000.png", prev_post)
    U, V, W, rows, d_t, d_th, d_d = [], [], [], [], [], [], []
    for k in range(1, len(files)):
        img = load(files[k])
        post = posterize.apply_palette(img, pal)[1]
        save_png(out / f"posterized_{k:04d}.png", post)
        A, B = (prev_img, img) if a.raw else (prev_post, post)
        u, v = flow.horn_schunck(prep(A), prep(B), alpha=a.alpha)
        u, v = u * a.fps, v * a.fps  # pixels per second
        U.append(u.astype(np.float32)); V.append(v.astype(np.float32))
        W.append(vortices.vorticity(u, v).astype(np.float32))
        prev_img, prev_post = img, post
    # cores: vorticity smoothed over 3 frames, up to 6 candidates per frame
    Ws = vortices.smooth_in_time(np.array(W, float), half=1)
    for k, w in enumerate(Ws):
        cs = vortices.find_cores(w, sign=a.sign, frac=0.25, smooth=3.0, k=6)
        rows.append(((k + 0.5) / a.fps, cs))
        flow_png(out / f"flow_{k:04d}.png", None, U[k], V[k], w, cs[:2])
    np.savez_compressed(out / "fields.npz", u=np.array(U), v=np.array(V), w=np.array(W), fps=a.fps)
    # follow the two cores by nearest-neighbour identity (start: first frame with two cores)
    first = next((cs for _, cs in rows if len(cs) >= 2), None)
    if first is None:
        sys.exit("never found two cores; try --sign -1 or a different --palette")
    xA, yA, xB, yB, n = vortices.track_pair([cs for _, cs in rows], (first[0][:2], first[1][:2]), gate=a.gate)
    sep = np.where(n >= 2, np.hypot(xB - xA, yB - yA), np.nan)
    arr = np.column_stack([[t for t, _ in rows], xA, yA, xB, yB, n, sep])
    np.savetxt(out / "tracks.csv", arr, delimiter=",", fmt="%.4f",
               header="t_s,xA_px,yA_px,xB_px,yB_px,cores_found,separation_px", comments="")
    # Step 5 on the tracks: orbit law fit, if two cores were seen in enough frames.
    ok = np.isfinite(arr[:, 6])
    if ok.sum() >= 12:
        t, dx, dy = arr[ok, 0], arr[ok, 3] - arr[ok, 1], arr[ok, 4] - arr[ok, 2]
        d, th = np.hypot(dx, dy), np.unwrap(np.arctan2(dy, dx))
        _, dth = sindy.smooth_derivative(t, th, window=9)
        omega = float(np.polyfit(t, th, 1)[0])
        lines = [f"two cores in {int(ok.sum())} of {len(arr)} frames",
                 f"mean separation d = {d.mean():.1f} px (range {d.min():.1f}-{d.max():.1f})",
                 f"mean orbit rate = {omega:+.3f} rad/s",
                 f"point-vortex estimate of total circulation G1+G2 = 2 pi d^2 omega = {2 * np.pi * d.mean() ** 2 * omega:+.4g} px^2/s"]
        if d.max() > 1.3 * d.min():
            theta, names = sindy.poly_library(d, [-3, -2, -1, 0, 1])
            rep = sindy.fit_report(theta, dth, sindy.stlsq(theta, dth, threshold=0.1), names)
            lines += ["sparse fit of d(theta)/dt against powers of d:"] + [f"  {n:>5}: {c:+.4g}" for n, c in rep["terms"].items()]
            lines += [f"  R^2 = {rep['r2']:.3f}", "point-vortex theory predicts a single d^-2 term"]
        else:
            lines += ["separation barely changed, so the d-dependence can't be fitted from this clip;",
                      "pool several clips with different separations (see experiments/run_pipeline.py: orbit_law)"]
        (out / "orbit_fit.txt").write_text("\n".join(lines) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    main()
