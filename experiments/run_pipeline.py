"""Run the deterministic pipeline (steps 3-5) on recorded runs and score it against the truth.

    node experiments/record.mjs            # first: frames + truth fields into experiments/data/
    python3 experiments/run_pipeline.py    # then: this script
  python3 experiments/run_pipeline.py --track-only   # re-run tracking and fits on saved flow fields

Writes
  experiments/results/pipeline.json   per-case flow and tracking errors
  experiments/results/equations.json  equations recovered by sparse regression
  experiments/data/<case>/out/*.npz   arrays for the figures (gitignored)
"""
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pipeline import flow, posterize, sindy, vortices  # noqa: E402
from pipeline.frames import Run  # noqa: E402

RES = ROOT / "experiments" / "results"
CASES = ["orbit", "merger", "strain", "escape", "orbit_plain"]
FAMILY = ["fam_12", "fam_15", "fam_18", "fam_21"]
HS = dict(alpha=0.15, levels=3, warps=3, iters=150)  # flow settings used everywhere
PALETTE_K = 8
BORDER = 8  # pixels excluded from scoring at the frame edge


def to_render(F, N, R):
    """Periodic bilinear interpolation of an N x N grid field (nodes at i*dx) to R x R pixel centres."""
    yy, xx = np.mgrid[0:R, 0:R]
    gx, gy = (xx + 0.5) * N / R, (yy + 0.5) * N / R
    Fp = np.pad(F, ((0, 1), (0, 1)), mode="wrap")
    x0, y0 = np.floor(gx).astype(int), np.floor(gy).astype(int)
    fx, fy = gx - x0, gy - y0
    return (Fp[y0, x0] * (1 - fx) + Fp[y0, x0 + 1] * fx) * (1 - fy) + (Fp[y0 + 1, x0] * (1 - fx) + Fp[y0 + 1, x0 + 1] * fx) * fy


def prep(img, palette=None):
    if palette is not None:
        img = posterize.apply_palette(img, palette)[1]
    return flow.gaussian_blur(img.astype(float) / 255.0, 1.5)


def analyze(name, raw_every=4):
    run = Run(name)
    R, N, L = run.R, run.N, run.L
    h = L / R
    pal = posterize.fit_palette(run.frame(0), k=PALETTE_K)
    mask = np.zeros((R, R), bool)
    mask[BORDER:-BORDER, BORDER:-BORDER] = True
    out = {"t": [], "rel_post": [], "wcorr_post": [], "t_raw": [], "rel_raw": [], "wcorr_raw": []}
    prev = prep(run.frame(0), pal)
    est_w, est_u, est_v = [], [], []
    sample_k = run.frames // 3
    for k in range(run.frames - 1):
        nxt = prep(run.frame(k + 1), pal)
        dtf = run.times[k + 1] - run.times[k]
        s = h / dtf
        u, v = flow.horn_schunck(prev, nxt, **HS)
        U, V = u * s, v * s
        _, ut0, vt0 = run.field(k)
        _, ut1, vt1 = run.field(k + 1)
        UT, VT = to_render(0.5 * (ut0 + ut1), N, R), to_render(0.5 * (vt0 + vt1), N, R)
        rel = np.sqrt(((U - UT) ** 2 + (V - VT) ** 2)[mask].mean() / (UT ** 2 + VT ** 2)[mask].mean())
        we, wt = vortices.vorticity(U, V, h), vortices.vorticity(UT, VT, h)
        out["t"].append(0.5 * (run.times[k] + run.times[k + 1]))
        out["rel_post"].append(float(rel))
        out["wcorr_post"].append(float(np.corrcoef(we[mask], wt[mask])[0, 1]))
        est_w.append(we.astype(np.float32)); est_u.append(U.astype(np.float32)); est_v.append(V.astype(np.float32))
        if k % raw_every == 0:
            ur, vr = flow.horn_schunck(prep(run.frame(k)), prep(run.frame(k + 1)), **HS)
            Ur, Vr = ur * s, vr * s
            out["t_raw"].append(out["t"][-1])
            out["rel_raw"].append(float(np.sqrt(((Ur - UT) ** 2 + (Vr - VT) ** 2)[mask].mean() / (UT ** 2 + VT ** 2)[mask].mean())))
            out["wcorr_raw"].append(float(np.corrcoef(vortices.vorticity(Ur, Vr, h)[mask], wt[mask])[0, 1]))
        if k == sample_k:
            od = run.dir / "out"
            od.mkdir(exist_ok=True)
            lab, post = posterize.apply_palette(run.frame(k), pal)
            np.savez_compressed(od / "sample.npz", frame=run.frame(k), post=post, U=U, V=V, UT=UT, VT=VT, we=we, wt=wt,
                                palette=pal, t=out["t"][-1], k=k)
        prev = nxt
    od = run.dir / "out"
    od.mkdir(exist_ok=True)
    np.savez_compressed(od / "flowscore.npz", t=out["t"], rel_post=out["rel_post"], wcorr_post=out["wcorr_post"],
                        t_raw=out["t_raw"], rel_raw=out["rel_raw"], wcorr_raw=out["wcorr_raw"])
    np.savez_compressed(od / "estfields.npz", w=np.array(est_w), u=np.array(est_u), v=np.array(est_v), t=np.array(out["t"]))
    return {
        "case": name, "frames": run.frames, "outcome_truth": run.meta["classify"]["outcome"],
        "flow_rel_rms_post_median": float(np.median(out["rel_post"])),
        "flow_rel_rms_raw_median": float(np.median(out["rel_raw"])),
        "vort_corr_post_median": float(np.median(out["wcorr_post"])),
        "vort_corr_raw_median": float(np.median(out["wcorr_raw"])),
    }


def track(name):
    """Vortex cores from the camera-derived vorticity: smoothed over 3 frames and 3 px,
    up to 6 candidates per frame, nearest-neighbour identity with a jump gate of one core radius."""
    run = Run(name)
    R, L = run.R, run.L
    h = L / R
    z = np.load(run.dir / "out" / "estfields.npz")
    t = z["t"]
    W = vortices.smooth_in_time(z["w"].astype(float), half=1)
    cands = []
    for w in W:
        cs = vortices.find_cores(w, sign=1.0, frac=0.25, smooth=3.0, k=6, border=BORDER)
        cands.append([((x + 0.5) * h, (y + 0.5) * h, p) for x, y, p in cs])
    tr = run.truth_tracks()
    wrap = lambda a: np.mod(a, L)
    start = ((wrap(tr["xA"][0]), wrap(tr["yA"][0])), (wrap(tr["xB"][0]), wrap(tr["yB"][0])))
    d0 = run.meta["params"]["d0"]
    xA, yA, xB, yB, n = vortices.track_pair(cands, start, gate=run.meta["params"]["a1"])
    txA, tyA = wrap(np.interp(t, tr["t"], tr["xA"])), wrap(np.interp(t, tr["t"], tr["yA"]))
    txB, tyB = wrap(np.interp(t, tr["t"], tr["xB"])), wrap(np.interp(t, tr["t"], tr["yB"]))
    tn = np.round(np.interp(t, tr["t"], tr["n"]))
    # speed gain: least-squares slope of camera velocity on true velocity (1 = unbiased)
    gains = []
    for k in range(len(t)):
        _, ua, va = run.field(k)
        _, ub, vb = run.field(k + 1)
        UT, VT = to_render(0.5 * (ua + ub), run.N, R), to_render(0.5 * (va + vb), run.N, R)
        U, V = z["u"][k].astype(float), z["v"][k].astype(float)
        sl = (slice(BORDER, -BORDER), slice(BORDER, -BORDER))
        gains.append(float((U[sl] * UT[sl] + V[sl] * VT[sl]).sum() / (UT[sl] ** 2 + VT[sl] ** 2).sum()))
    both = (n >= 2) & (tn >= 2)
    pos_err = np.r_[np.hypot(xA - txA, yA - tyA)[both], np.hypot(xB - txB, yB - tyB)[both]]
    np.savez_compressed(run.dir / "out" / "tracks.npz", t=t, xA=xA, yA=yA, xB=xB, yB=yB, n=n,
                        txA=txA, tyA=tyA, txB=txB, tyB=tyB, tn=tn)
    return {
        "core_pos_err_median": float(np.median(pos_err)) if len(pos_err) else None,
        "core_pos_err_in_core_radii": float(np.median(pos_err) / run.meta["params"]["a1"]) if len(pos_err) else None,
        "frames_with_two_cores_est": int((n >= 2).sum()), "frames_with_two_cores_truth": int((tn >= 2).sum()),
        "outcome_est": classify_tracks(t, xA, yA, xB, yB, n, d0),
        "speed_gain_median": float(np.median(gains)),
    }


def classify_tracks(t, xA, yA, xB, yB, n, d0):
    """The engine's outcome rules applied to camera-derived tracks (no circulation, so merger vs
    straining-out is not separated: both report as 'inelastic')."""
    d = np.where(n >= 2, np.hypot(xB - xA, yB - yA), 0.0)
    if np.any((n >= 2) & (d > 1.5 * d0)):
        return "escape"
    close = (n < 2) | (d < 0.3 * d0)
    run_len, best = 0, 0
    for c in close:
        run_len = run_len + 1 if c else 0
        best = max(best, run_len)
    return "inelastic" if best >= len(t) // 6 else "orbit"


def orbit_law():
    """Step 5a: recover the orbit law d(theta)/dt = f(d) from camera tracks of the orbit family."""
    rows_est, rows_true = [], []
    per_run = {"camera": [], "truth": []}  # (median d, mean orbit rate) per run
    for name in FAMILY:
        run = Run(name)
        z = np.load(run.dir / "out" / "tracks.npz")
        ok = z["n"] >= 2
        t, dx, dy = z["t"][ok], (z["xB"] - z["xA"])[ok], (z["yB"] - z["yA"])[ok]
        d, th = np.hypot(dx, dy), np.unwrap(np.arctan2(dy, dx))
        _, dth = sindy.smooth_derivative(t, th, window=9, order=2)
        _, dd = sindy.smooth_derivative(t, d, window=9, order=2)
        rows_est += list(zip(d[4:-4], dth[4:-4], dd[4:-4]))
        per_run["camera"].append((float(np.median(d)), float(np.polyfit(t, th, 1)[0])))
        tr = run.truth_tracks()
        ok = tr["n"] >= 2
        tt, D, TH = tr["t"][ok], tr["d"][ok], tr["th"][ok]
        _, dT = sindy.smooth_derivative(tt, TH, window=9, order=2)
        _, dD = sindy.smooth_derivative(tt, D, window=9, order=2)
        rows_true += list(zip(D[4:-4], dT[4:-4], dD[4:-4]))
        per_run["truth"].append((float(np.median(D)), float(np.polyfit(tt, TH, 1)[0])))
    res = {}
    G = Run(FAMILY[0]).meta["params"]
    gtot = G["G1"] * (1 + G["ratio"])
    for label, rows in (("camera", rows_est), ("truth", rows_true)):
        a = np.array(rows)
        d, dth, dd = a[:, 0], a[:, 1], a[:, 2]
        theta, names = sindy.poly_library(d, [-3, -2, -1, 0, 1])
        xi = sindy.stlsq(theta, dth, threshold=0.1)
        p, logC = np.polyfit(np.log(d), np.log(np.abs(dth)), 1)
        xi_d = sindy.stlsq(theta, dd, threshold=0.1)
        res[label] = {
            "dtheta_dt": sindy.fit_report(theta, dth, xi, names),
            "power_law": {"exponent": float(p), "prefactor": float(np.exp(logC))},
            "dd_dt_rms": float(np.sqrt(np.mean(dd ** 2))), "dd_dt_terms": sindy.fit_report(theta, dd, xi_d, names)["terms"],
            "d_range": [float(d.min()), float(d.max())],
        }
        pr = np.array(per_run[label])
        ok = pr[:, 1] > 0
        pe, pc = np.polyfit(np.log(pr[ok, 0]), np.log(pr[ok, 1]), 1) if ok.sum() >= 2 else (np.nan, np.nan)
        res[label]["per_run"] = {"runs": per_run[label], "exponent": float(pe), "prefactor": float(np.exp(pc)),
                                 "runs_used": int(ok.sum())}
    res["theory"] = {"law": "dtheta/dt = (G1+G2) / (2 pi d^2)", "coefficient": gtot / (2 * np.pi), "exponent": -2}
    return res


def vorticity_equation(name="merger", every=3):
    """Step 5b: recover w_t = c1 u w_x + c2 v w_y + c3 lap(w) + ... (truth fields and camera fields)."""
    run = Run(name)
    nu = run.meta["nu"]
    names = ["w", "u*w_x", "v*w_y", "lap(w)", "w_x", "w_y"]
    # truth (spectral derivatives on the periodic grid)
    rows, ys = [], []
    for k in range(1, run.frames - 1, every):
        wm, _, _ = run.field(k - 1)
        wp, _, _ = run.field(k + 1)
        w, u, v = run.field(k)
        wt = (wp - wm) / (run.times[k + 1] - run.times[k - 1])
        wx, wy, lap = sindy.spectral_derivatives(w, run.L)
        th = np.stack([w, u * wx, v * wy, lap, wx, wy], -1).reshape(-1, 6)
        rows.append(th[::3]); ys.append(wt.reshape(-1)[::3])
    T, Y = np.concatenate(rows), np.concatenate(ys)
    truth = sindy.fit_report(T, Y, sindy.stlsq(T, Y, threshold=0.02), names)
    # camera (finite differences on Horn-Schunck fields at render resolution, interior only)
    z = np.load(run.dir / "out" / "estfields.npz")
    W, U, V, t = z["w"].astype(float), z["u"].astype(float), z["v"].astype(float), z["t"]
    h = run.L / run.R
    rows, ys = [], []
    b = BORDER + 4
    for k in range(1, len(t) - 1, every):
        w = flow.gaussian_blur(W[k], 2.0)
        wt = (flow.gaussian_blur(W[k + 1], 2.0) - flow.gaussian_blur(W[k - 1], 2.0)) / (t[k + 1] - t[k - 1])
        p = np.pad(w, 1, mode="edge")
        wx = (p[1:-1, 2:] - p[1:-1, :-2]) / (2 * h)
        wy = (p[2:, 1:-1] - p[:-2, 1:-1]) / (2 * h)
        lap = (p[1:-1, 2:] + p[1:-1, :-2] + p[2:, 1:-1] + p[:-2, 1:-1] - 4 * w) / h ** 2
        th = np.stack([w, U[k] * wx, V[k] * wy, lap, wx, wy], -1)[b:-b, b:-b].reshape(-1, 6)
        rows.append(th[::5]); ys.append(wt[b:-b, b:-b].reshape(-1)[::5])
    T, Y = np.concatenate(rows), np.concatenate(ys)
    camera = sindy.fit_report(T, Y, sindy.stlsq(T, Y, threshold=0.02), names)
    return {"case": name, "expected": {"u*w_x": -1.0, "v*w_y": -1.0, "lap(w)": nu}, "truth": truth, "camera": camera}


def main(argv):
    track_only = "--track-only" in argv
    argv = [a for a in argv if a != "--track-only"]
    cases = argv or CASES + FAMILY
    RES.mkdir(parents=True, exist_ok=True)
    pj = RES / "pipeline.json"
    summ = json.loads(pj.read_text()) if pj.exists() else {}
    if not track_only:  # optical flow is the slow part: one case per CPU
        import multiprocessing as mp
        with mp.Pool(min(len(cases), mp.cpu_count())) as pool:
            for c, r in zip(cases, pool.map(analyze, cases)):
                summ[c] = r
    for c in cases:
        print("pipeline:", c, flush=True)
        summ[c].update(track(c))
        print(json.dumps(summ[c]), flush=True)
        pj.write_text(json.dumps(summ, indent=1))
    eq = {"orbit_law": orbit_law(), "vorticity_equation": {c: vorticity_equation(c) for c in ("orbit", "merger")}}
    (RES / "equations.json").write_text(json.dumps(eq, indent=1))
    print(json.dumps(eq, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
