"""Write paper/numbers.tex: every number the paper quotes, computed from results files.

    python3 experiments/paper_numbers.py
"""
import csv
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
RES = ROOT / "experiments" / "results"
INELASTIC = ("merger", "straining-out")


def load(name):
    return json.loads((RES / name).read_text())


def crit_ab(cases, key, val):
    """Smallest a/d0 that gives an inelastic outcome in the row key == val."""
    row = sorted((c for c in cases if c[key] == val), key=lambda c: c["ab"])
    for c in row:
        if c["outcome"] in INELASTIC:
            return c["ab"]
    return None


def main():
    N = {}
    Re = load("outcome_Re.json")["cases"]
    Res = sorted({c["Re"] for c in Re})
    N["ReHigh"], N["ReLow"] = f"{Res[-1]:,}".replace(",", "{,}"), f"{Res[0]:,}".replace(",", "{,}")
    N["critHighRe"] = f"{crit_ab(Re, 'Re', Res[-1]):.2f}"
    N["critMidRe"] = f"{crit_ab(Re, 'Re', 8000):.2f}"
    N["critTenK"] = f"{crit_ab(load('outcome_ratio.json')['cases'], 'ratio', 1.0):.2f}"
    N["nRuns"] = str(sum(len(load(f"outcome_{s}.json")["cases"]) for s in ("ratio", "shear", "Re")))

    ratio = load("outcome_ratio.json")["cases"]
    # weakest ratio at which the pair still merges (gamma >= 0.5) at a/d0 = 0.24
    at = sorted((c for c in ratio if abs(c["ab"] - 0.24) < 1e-9), key=lambda c: c["ratio"])
    N["ratioStrain"] = f"{max(c['ratio'] for c in at if c['outcome'] == 'straining-out'):.1f}"
    N["ratioMerge"] = f"{min(c['ratio'] for c in at if c['outcome'] == 'merger'):.1f}"

    shear = load("outcome_shear.json")["cases"]
    esc = [c["shear"] for c in shear if c["outcome"] == "escape"]
    N["shearEscMin"] = f"{min(esc):g}"
    N["fracEscPos"] = f"{100 * sum(c['outcome'] == 'escape' for c in shear if c['shear'] > 0) / sum(c['shear'] > 0 for c in shear):.0f}"
    N["fracInelNeg"] = f"{100 * sum(c['outcome'] in INELASTIC for c in shear if c['shear'] < 0) / sum(c['shear'] < 0 for c in shear):.0f}"
    # explainer: escape compared with the pair's point-vortex spin rate (G1 + G2) / (2 pi d0^2), G1 = engine default 20
    spin = lambda c: 20 * (1 + c["ratio"]) / (2 * 3.141592653589793 * c["d0"] ** 2)
    pos = [c for c in shear if c["shear"] > 0]
    N["spinEscMin"] = f"{min(c['shear'] / spin(c) for c in pos if c['outcome'] == 'escape'):.2f}"
    N["spinStayMax"] = f"{max(c['shear'] / spin(c) for c in pos if c['outcome'] != 'escape'):.2f}"
    eqs = load("equations.json")["orbit_law"]
    gam = sorted(2 * 3.141592653589793 * d * d * w for d, w in eqs["camera"]["per_run"]["runs"])
    N["gammaCamLo"], N["gammaCamHi"] = f"{gam[0]:.0f}", f"{gam[-1]:.0f}"
    N["gammaTrue"] = "40"

    P = load("pipeline.json")
    for case, tag in [("merger", "Merger"), ("orbit", "Orbit"), ("strain", "Strain"), ("escape", "Escape"), ("orbit_plain", "Plain")]:
        p = P[case]
        N[f"flowPost{tag}"] = f"{100 * p['flow_rel_rms_post_median']:.0f}"
        N[f"flowRaw{tag}"] = f"{100 * p['flow_rel_rms_raw_median']:.0f}"
        N[f"wcorrPost{tag}"] = f"{p['vort_corr_post_median']:.2f}"
        N[f"wcorrRaw{tag}"] = f"{p['vort_corr_raw_median']:.2f}"
        if p.get("core_pos_err_in_core_radii") is not None:
            N[f"coreErr{tag}"] = f"{p['core_pos_err_in_core_radii']:.1f}"
    main_cases = ["orbit", "merger", "strain", "escape"]
    truth_map = {"merger": "inelastic", "straining-out": "inelastic"}
    N["outcomeMatch"] = str(sum(truth_map.get(P[c]["outcome_truth"], P[c]["outcome_truth"]) == P[c]["outcome_est"] for c in main_cases))
    N["outcomeTotal"] = str(len(main_cases))

    E = load("equations.json")
    ol = E["orbit_law"]
    N["theoryCoef"] = f"{ol['theory']['coefficient']:.2f}"
    for lab, tag in [("truth", "Truth"), ("camera", "Cam")]:
        N[f"orbitExp{tag}"] = f"{ol[lab]['per_run']['exponent']:.1f}"
        N[f"orbitPre{tag}"] = f"{ol[lab]['per_run']['prefactor']:.1f}"
        N[f"localExp{tag}"] = f"{ol[lab]['power_law']['exponent']:.1f}"
        N[f"orbitRsq{tag}"] = f"{ol[lab]['dtheta_dt']['r2']:.2f}"
        N[f"orbitNterms{tag}"] = str(len(ol[lab]["dtheta_dt"]["terms"]))
    for case, ctag in [("orbit", "Orb"), ("merger", "Mrg")]:
        ve = E["vorticity_equation"][case]
        N[f"nuTrue{ctag}"] = f"{ve['expected']['lap(w)']:.3f}"
        for lab, tag in [("truth", "Truth"), ("camera", "Cam")]:
            t = ve[lab]["terms"]
            N[f"pdeUwx{tag}{ctag}"] = f"{t.get('u*w_x', 0):.2f}"
            N[f"pdeVwy{tag}{ctag}"] = f"{t.get('v*w_y', 0):.2f}"
            N[f"pdeLap{tag}{ctag}"] = f"{t.get('lap(w)', 0):.4f}"
            N[f"pdeRsq{tag}{ctag}"] = f"{ve[lab]['r2']:.2f}"
            N[f"pdeNterms{tag}{ctag}"] = str(len(t))
    gains = [P[c]["speed_gain_median"] for c in main_cases]
    N["gainMin"], N["gainMax"] = f"{100 * min(gains):.0f}", f"{100 * max(gains):.0f}"

    rows = list(csv.DictReader(open(ROOT / "hardware" / "bom.csv")))
    core = sum(float(r["total_usd"]) for r in rows if r["tier"] == "core")
    allc = sum(float(r["total_usd"]) for r in rows)
    N["bomCore"], N["bomAll"] = f"{core:.0f}", f"{allc:.0f}"

    lines = ["% Generated by experiments/paper_numbers.py. Do not edit by hand."]
    for k, v in N.items():
        lines.append(f"\\newcommand{{\\n{k[0].upper() + k[1:]}}}{{{v}}}")
    (ROOT / "paper" / "numbers.tex").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
