"""Step 4b: vector field -> vorticity, Okubo-Weiss parameter, vortex cores and tracks."""
import numpy as np
from .flow import gaussian_blur


def vorticity(u, v, h=1.0):
    """w = dv/dx - du/dy on a grid with spacing h (row index = y, column = x)."""
    p, q = np.pad(u, 1, mode="edge"), np.pad(v, 1, mode="edge")
    dvdx = (q[1:-1, 2:] - q[1:-1, :-2]) / (2 * h)
    dudy = (p[2:, 1:-1] - p[:-2, 1:-1]) / (2 * h)
    return dvdx - dudy


def okubo_weiss(u, v, h=1.0):
    """W = s_n^2 + s_s^2 - w^2. W < 0 marks rotation-dominated (vortex) regions."""
    p, q = np.pad(u, 1, mode="edge"), np.pad(v, 1, mode="edge")
    ux = (p[1:-1, 2:] - p[1:-1, :-2]) / (2 * h)
    uy = (p[2:, 1:-1] - p[:-2, 1:-1]) / (2 * h)
    vx = (q[1:-1, 2:] - q[1:-1, :-2]) / (2 * h)
    vy = (q[2:, 1:-1] - q[:-2, 1:-1]) / (2 * h)
    return (ux - vy) ** 2 + (vx + uy) ** 2 - (vx - uy) ** 2


def find_cores(w, sign=1.0, frac=0.3, smooth=2.0, k=2, border=4):
    """Local maxima of sign*w above frac*max, sub-pixel centroid. Returns [(x, y, peak)]."""
    s = sign * gaussian_blur(w, smooth)
    s[:border], s[-border:], s[:, :border], s[:, -border:] = 0, 0, 0, 0
    m = s.max()
    if m <= 0:
        return []
    p = np.pad(s, 1, mode="constant", constant_values=-np.inf)
    c = p[1:-1, 1:-1]
    isMax = np.ones_like(c, bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx or dy:
                isMax &= c >= p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx]
    ys, xs = np.nonzero(isMax & (c > frac * m))
    order = np.lexsort((xs, ys, -c[ys, xs]))[:k]
    out = []
    for i in order:
        y, x = ys[i], xs[i]
        y0, y1, x0, x1 = max(0, y - 3), min(s.shape[0], y + 4), max(0, x - 3), min(s.shape[1], x + 4)
        win = np.clip(s[y0:y1, x0:x1] - 0.5 * c[y, x], 0, None)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        out.append((float((xx * win).sum() / win.sum()), float((yy * win).sum() / win.sum()), float(c[y, x])))
    return out


def track_pair(core_lists, start, gate=np.inf):
    """Follow two cores through per-frame candidate lists.

    Each frame, A and B take the candidate pair (or single candidate) that minimises the
    total squared jump from their previous positions. A candidate further than the gate
    from a core is ignored; a core with no candidate holds its last position, and its
    gate widens by `gate` for every frame it stays unmatched.
    start: ((xA, yA), (xB, yB)). Returns arrays xA, yA, xB, yB, n, where n is the number
    of distinct cores matched this frame (1 when A and B share a candidate: merged).
    """
    A, B = np.array(start[0], float), np.array(start[1], float)
    missA = missB = 0
    rows = []
    for cs in core_lists:
        pts = [np.array(c[:2], float) for c in cs]
        dA = [np.hypot(*(p - A)) for p in pts]
        dB = [np.hypot(*(p - B)) for p in pts]
        gA, gB = gate * (1 + missA), gate * (1 + missB)  # a lost core's search radius grows
        best, choice = np.inf, (None, None)
        for i in range(len(pts)):
            for j in range(len(pts)):
                ia, jb = dA[i] <= gA, dB[j] <= gB
                if not (ia and jb):
                    continue
                cost = dA[i] ** 2 + dB[j] ** 2 + (0 if i != j else 1e-9)
                if cost < best:
                    best, choice = cost, (i, j)
        i, j = choice
        if i is None:  # fall back to single matches within the gate
            ia = int(np.argmin(dA)) if pts and min(dA) <= gA else None
            jb = int(np.argmin(dB)) if pts and min(dB) <= gB else None
            i, j = ia, jb
        if i is not None:
            A, missA = pts[i], 0
        else:
            missA += 1
        if j is not None:
            B, missB = pts[j], 0
        else:
            missB += 1
        n = 0 if (i is None and j is None) else (1 if (i is None or j is None or i == j) else 2)
        rows.append((A[0], A[1], B[0], B[1], n))
    r = np.array(rows)
    return r[:, 0], r[:, 1], r[:, 2], r[:, 3], r[:, 4]


def smooth_in_time(stack, half=1):
    """Running mean over 2*half+1 neighbouring frames (shorter at the ends)."""
    out = np.empty_like(stack)
    for k in range(len(stack)):
        out[k] = stack[max(0, k - half):k + half + 1].mean(axis=0)
    return out
