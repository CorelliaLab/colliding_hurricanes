"""Step 4a: frames -> velocity field, by multiscale multichannel Horn-Schunck optical flow.

Deterministic: fixed pyramid depth, warps and iteration counts; edge-replicated
borders (a real camera frame is not periodic, so we don't assume it is).

Units: the flow comes out in pixels per frame. Multiply by (L / R) / dt_frame to
get domain units per unit time.
"""
import numpy as np


def _pad(a, r):
    return np.pad(a, [(r, r), (r, r)] + [(0, 0)] * (a.ndim - 2), mode="edge")


def gaussian_blur(img, sigma):
    if sigma <= 0:
        return img
    r = int(np.ceil(3 * sigma))
    x = np.arange(-r, r + 1)
    k = np.exp(-0.5 * (x / sigma) ** 2)
    k /= k.sum()
    p = _pad(img, r)
    h, w = img.shape[:2]
    tmp = sum(k[i] * p[:, i:i + w] for i in range(2 * r + 1))
    return sum(k[i] * tmp[i:i + h] for i in range(2 * r + 1))


def grad(img):
    p = _pad(img, 1)
    gx = 0.5 * (p[1:-1, 2:] - p[1:-1, :-2])
    gy = 0.5 * (p[2:, 1:-1] - p[:-2, 1:-1])
    return gx, gy


def warp(img, u, v):
    """Sample img at (x + u, y + v) with bilinear interpolation, clamped at the border."""
    h, w = img.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    return sample(img, xx + u, yy + v)


def sample(img, x, y):
    """Bilinear sample of img at arbitrary pixel coordinates (x, y), clamped at the border."""
    h, w = img.shape[:2]
    x = np.clip(x, 0, w - 1.000001)
    y = np.clip(y, 0, h - 1.000001)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - x0, y - y0
    if img.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    a = img[y0, x0] * (1 - fx) + img[y0, x0 + 1] * fx
    b = img[y0 + 1, x0] * (1 - fx) + img[y0 + 1, x0 + 1] * fx
    return a * (1 - fy) + b * fy


def _avg(f):
    p = np.pad(f, 1, mode="edge")
    return ((p[:-2, 1:-1] + p[2:, 1:-1] + p[1:-1, :-2] + p[1:-1, 2:]) / 6
            + (p[:-2, :-2] + p[:-2, 2:] + p[2:, :-2] + p[2:, 2:]) / 12)


def _down(img):
    b = gaussian_blur(img, 1.0)
    return b[::2, ::2]


def _up(f, shape):
    h, w = shape
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    return 2 * sample(f, (xx - 0.5) / 2, (yy - 0.5) / 2)  # coarse pixel centres, flow scaled by 2


def horn_schunck(I0, I1, alpha=0.08, levels=3, warps=3, iters=120, u0=None, v0=None):
    """Optical flow from I0 to I1. I0, I1: (H, W, C) float images in [0, 1]."""
    pyr = [(I0, I1)]
    for _ in range(levels - 1):
        a, b = pyr[-1]
        pyr.append((_down(a), _down(b)))
    h, w = pyr[-1][0].shape[:2]
    u = np.zeros((h, w)) if u0 is None else u0
    v = np.zeros((h, w)) if v0 is None else v0
    for lvl in range(levels - 1, -1, -1):
        A, B = pyr[lvl]
        if u.shape != A.shape[:2]:
            u, v = _up(u, A.shape[:2]), _up(v, A.shape[:2])
        for _ in range(warps):
            Bw = warp(B, u, v)
            gx, gy = grad(0.5 * (A + Bw))
            It = Bw - A - gx * u[..., None] - gy * v[..., None]  # linearised about current (u, v)
            Jxx, Jxy, Jyy = (gx * gx).sum(-1), (gx * gy).sum(-1), (gy * gy).sum(-1)
            bx, by = (gx * It).sum(-1), (gy * It).sum(-1)
            a2 = alpha * alpha
            det = (Jxx + a2) * (Jyy + a2) - Jxy * Jxy
            for _ in range(iters):
                ub, vb = _avg(u), _avg(v)
                rx, ry = a2 * ub - bx, a2 * vb - by
                u = ((Jyy + a2) * rx - Jxy * ry) / det
                v = ((Jxx + a2) * ry - Jxy * rx) / det
    return u, v
