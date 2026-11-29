"""Step 5: derive equations by sparse regression (SINDy-style, sequentially thresholded least squares).

Deterministic: plain least squares and a fixed threshold schedule.
"""
import numpy as np


def stlsq(theta, y, threshold=0.1, iters=10):
    """Solve y ~ theta @ xi with small coefficients pruned.

    Columns are normalised first, so `threshold` is relative to the largest
    normalised coefficient. Returns xi in the original column scale.
    """
    norms = np.linalg.norm(theta, axis=0)
    norms[norms == 0] = 1
    T = theta / norms
    xi = np.linalg.lstsq(T, y, rcond=None)[0]
    for _ in range(iters):
        small = np.abs(xi) < threshold * np.abs(xi).max()
        xi[small] = 0
        big = ~small
        if not big.any():
            break
        xi[big] = np.linalg.lstsq(T[:, big], y, rcond=None)[0]
    return xi / norms


def fit_report(theta, y, xi, names):
    pred = theta @ xi
    r2 = 1 - np.sum((y - pred) ** 2) / np.sum((y - y.mean()) ** 2)
    terms = {n: float(c) for n, c in zip(names, xi) if c != 0}
    return {"terms": terms, "r2": float(r2), "n": int(len(y))}


def smooth_derivative(t, x, window=7, order=2):
    """Local polynomial (Savitzky-Golay style) fit; returns smoothed x and dx/dt."""
    n, h = len(x), window // 2
    xs, dx = np.empty(n), np.empty(n)
    for i in range(n):
        a, b = max(0, i - h), min(n, i + h + 1)
        tt = t[a:b] - t[i]
        c = np.polyfit(tt, x[a:b], min(order, b - a - 1))
        xs[i], dx[i] = c[-1], c[-2] if len(c) > 1 else 0.0
    return xs, dx


def poly_library(d, powers):
    cols = [d ** p for p in powers]
    names = ["1" if p == 0 else (f"d^{p}" if p != 1 else "d") for p in powers]
    return np.stack(cols, 1), names


def spectral_derivatives(w, L):
    """Spectral derivatives of a periodic field (used on truth fields only)."""
    n = w.shape[0]
    k = np.fft.fftfreq(n, d=L / n) * 2 * np.pi
    KX, KY = np.meshgrid(k, k)
    W = np.fft.fft2(w)
    d = lambda F: np.real(np.fft.ifft2(F))
    return d(1j * KX * W), d(1j * KY * W), d(-(KX ** 2 + KY ** 2) * W)
