"""Step 3: posterize frames with a fixed, deterministic palette.

A K-colour palette is fitted once (k-means in RGB, initialised at luminance
quantiles, fixed iteration count) on a reference frame and then reused for every
frame, so a band keeps the same label over time. Output: label image (H, W) and
the posterized RGB image.
"""
import numpy as np

LUMA = np.array([0.2126, 0.7152, 0.0722])


def fit_palette(img, k=8, iters=25, subsample=2):
    x = img[::subsample, ::subsample].reshape(-1, 3).astype(float)
    lum = x @ LUMA
    order = np.argsort(lum, kind="stable")
    # deterministic init: mean colour of each luminance quantile slice
    chunks = np.array_split(order, k)
    c = np.array([x[ch].mean(axis=0) for ch in chunks])
    for _ in range(iters):
        lab = np.argmin(((x[:, None, :] - c[None]) ** 2).sum(-1), axis=1)
        for j in range(k):
            m = lab == j
            if m.any():
                c[j] = x[m].mean(axis=0)
    # sort palette by luminance so labels are ordered dark -> light
    c = c[np.argsort(c @ LUMA, kind="stable")]
    return c


def apply_palette(img, palette):
    x = img.reshape(-1, 3).astype(float)
    lab = np.argmin(((x[:, None, :] - palette[None]) ** 2).sum(-1), axis=1)
    lab = lab.reshape(img.shape[:2])
    return lab, palette[lab].round().clip(0, 255).astype(np.uint8)
