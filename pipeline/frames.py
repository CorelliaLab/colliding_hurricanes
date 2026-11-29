"""Reading recorded runs: PPM frames, float32 truth fields, meta.json."""
import json
import pathlib
import numpy as np

DATA = pathlib.Path(__file__).resolve().parent.parent / "experiments" / "data"


def read_ppm(path):
    """Read a binary P6 PPM into an (H, W, 3) uint8 array."""
    raw = pathlib.Path(path).read_bytes()
    parts, i = [], 0
    while len(parts) < 4:  # magic, width, height, maxval (no comments in our files)
        while raw[i:i + 1].isspace():
            i += 1
        j = i
        while not raw[j:j + 1].isspace():
            j += 1
        parts.append(raw[i:j])
        i = j
    i += 1
    w, h = int(parts[1]), int(parts[2])
    return np.frombuffer(raw[i:i + w * h * 3], np.uint8).reshape(h, w, 3)


def read_png_or_jpg(path):
    """Read a real photo (PNG/JPG) as (H, W, 3) uint8. Uses matplotlib's reader."""
    import matplotlib.image as mpimg
    a = mpimg.imread(str(path))
    if a.dtype != np.uint8:
        a = np.clip(a[..., :3] * 255 + 0.5, 0, 255).astype(np.uint8)
    return a[..., :3]


class Run:
    """A recorded simulation run (see experiments/record.mjs)."""

    def __init__(self, name, root=DATA):
        self.dir = pathlib.Path(root) / name
        self.meta = json.loads((self.dir / "meta.json").read_text())
        self.name = name
        self.N, self.R, self.L = self.meta["N"], self.meta["R"], self.meta["L"]
        self.times = np.array(self.meta["times"])
        self.frames = self.meta["frames"]

    def frame(self, k):
        return read_ppm(self.dir / f"frame_{k:04d}.ppm")

    def field(self, k):
        """Truth fields (w, u, v), each (N, N), row index = y, column index = x."""
        a = np.fromfile(self.dir / f"field_{k:04d}.bin", dtype=np.float32).reshape(3, self.N, self.N)
        return a[0].astype(float), a[1].astype(float), a[2].astype(float)

    def truth_tracks(self):
        h = self.meta["hist"]
        keys = ["t", "n", "xA", "yA", "xB", "yB", "d", "th", "GA", "GB"]
        return {k: np.array([e[k] for e in h], float) for k in keys}
