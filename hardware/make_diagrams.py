"""Draw the rig diagrams in hardware/img/ (deterministic; matplotlib only).

    python3 hardware/make_diagrams.py
"""
import pathlib

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Arc, Circle, FancyBboxPatch, Polygon, Rectangle, Wedge  # noqa: E402

OUT = pathlib.Path(__file__).resolve().parent / "img"
INK, MUTE, ACC, ACC2, WARM = "#2b3440", "#6b7480", "#2e8f88", "#b5653b", "#d9a441"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "text.color": INK, "axes.edgecolor": INK})


def box(ax, x, y, w, h, label, fc="#fffdf9", ec=INK, fs=8.5, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08", fc=fc, ec=ec, lw=1.2))
    ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=fs, weight="bold" if bold else "normal")


def wire(ax, pts, color=INK, lw=1.4):
    pts = np.array(pts)
    ax.plot(pts[:, 0], pts[:, 1], color=color, lw=lw, solid_capstyle="round", solid_joinstyle="round")


def dot(ax, x, y, color=INK):
    ax.add_patch(Circle((x, y), 0.05, color=color, zorder=5))


def wiring():
    fig, ax = plt.subplots(figsize=(10, 6.2))
    ax.set_xlim(0, 10); ax.set_ylim(0, 6.2); ax.axis("off")
    RED, BLK = "#c0392b", "#222"
    # supply
    box(ax, 0.2, 4.9, 1.7, 0.8, "12 V 3 A\nwall adapter")
    wire(ax, [(1.9, 5.45), (9.6, 5.45)], RED); ax.text(9.62, 5.45, "+12 V", va="center", color=RED, fontsize=8)
    wire(ax, [(1.9, 5.1), (2.3, 5.1), (2.3, 0.35), (9.6, 0.35)], BLK); ax.text(9.62, 0.35, "GND", va="center", fontsize=8)
    # Nano
    box(ax, 2.8, 1.4, 2.2, 3.4, "", fc="#eef5f4", ec=ACC)
    ax.text(3.9, 4.55, "Arduino Nano", ha="center", weight="bold")
    pins_l = ["VIN", "GND", "A0", "A1", "A2", "A3"]
    pins_r = ["D9", "D10", "D2", "D13", "5V"]
    for i, p in enumerate(pins_l):
        y = 4.15 - i * 0.5; ax.text(2.9, y, p, va="center", fontsize=8); dot(ax, 2.8, y)
    for i, p in enumerate(pins_r):
        y = 4.15 - i * 0.55; ax.text(4.9, y, p, va="center", ha="right", fontsize=8); dot(ax, 5.0, y)
    wire(ax, [(2.8, 4.15), (2.55, 4.15), (2.55, 5.45)], RED); dot(ax, 2.55, 5.45, RED)
    wire(ax, [(2.8, 3.65), (2.3, 3.65)], BLK); dot(ax, 2.3, 3.65, BLK)
    # sensors on the left: thermistors and knobs
    for i, (pin, lab) in enumerate([("A0", "NTC A 10k\n(beside pad 0°)"), ("A1", "NTC B 10k\n(beside pad B)"),
                                    ("A2", "knob A 10k"), ("A3", "knob B 10k")]):
        y = 3.15 - i * 0.5
        wire(ax, [(2.8, y), (2.45, y)], ACC2)
        ax.text(2.42, y, lab, ha="right", va="center", fontsize=7.2, color=ACC2)
    ax.text(0.2, 0.75, "Thermistor: 5 V — NTC — pin — 10 kΩ — GND.\nKnob: ends to 5 V and GND, wiper to pin.",
            fontsize=7.5, color=MUTE)
    # MOSFET channels
    for ch, (pin_y, x0, lab, pads) in enumerate([(4.15, 6.0, "A", ["pad 0°"]), (3.6, 8.0, "B", ["pad 60°", "pad 90°", "pad 120°"])]):
        gx = x0 + 0.1
        if ch == 0:
            wire(ax, [(5.0, pin_y), (5.4, pin_y), (5.4, 2.2), (gx, 2.2)], ACC)
            ax.text(5.5, 2.27, "220 Ω", fontsize=7, color=ACC)
        else:
            wire(ax, [(5.0, pin_y), (5.65, pin_y), (5.65, 1.25), (7.9, 1.25), (7.9, 2.1), (gx, 2.1)], ACC)
            ax.text(7.0, 1.3, "220 Ω", fontsize=7, color=ACC)
        box(ax, x0 + 0.1, 1.6, 1.2, 1.0, f"IRLZ44N\nMOSFET {lab}", fs=7.5)
        ax.text(x0 + 0.7, 1.45, "10 kΩ gate→GND", ha="center", fontsize=6.5, color=MUTE)
        wire(ax, [(x0 + 0.7, 1.6), (x0 + 0.7, 0.35)], BLK); dot(ax, x0 + 0.7, 0.35, BLK)
        if ch == 0:
            box(ax, x0 + 0.1, 3.6, 1.2, 0.7, "PTC pad\n0°", fc="#fbeee2", ec=ACC2, fs=7.5)
            wire(ax, [(x0 + 0.7, 4.3), (x0 + 0.7, 5.45)], RED); dot(ax, x0 + 0.7, 5.45, RED)
            wire(ax, [(x0 + 0.7, 3.6), (x0 + 0.7, 2.6)])
        else:
            box(ax, x0 + 0.1, 2.85, 1.2, 0.5, "3-way switch", fs=7.5)
            wire(ax, [(x0 + 0.7, 2.85), (x0 + 0.7, 2.6)])
            for j, p in enumerate(pads):
                px = x0 - 0.35 + j * 0.75
                box(ax, px, 4.0, 0.68, 0.6, "PTC\n" + p.split()[1], fc="#fbeee2", ec=ACC2, fs=7)
                wire(ax, [(px + 0.34, 4.6), (px + 0.34, 5.45)], RED); dot(ax, px + 0.34, 5.45, RED)
                wire(ax, [(px + 0.34, 4.0), (px + 0.34, 3.75), (x0 + 0.7, 3.35)])
    # button and LED
    wire(ax, [(5.0, 3.05), (5.25, 3.05), (5.25, 0.9)], INK); box(ax, 4.85, 0.55, 0.8, 0.35, "FIRE btn", fs=7)
    wire(ax, [(5.25, 0.55), (5.25, 0.35)], BLK)
    wire(ax, [(5.0, 2.5), (5.2, 2.5)], INK)
    ax.text(5.05, 2.62, "D13 → 330 Ω → sync LED → GND\n(LED sits in the camera view)", fontsize=6.3, color=MUTE)
    ax.set_title("Wiring: two PWM heater channels, two thermistors, two knobs, a FIRE button and a sync LED",
                 fontsize=10, loc="left", color=INK)
    fig.savefig(OUT / "wiring.png", dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def side_view():
    fig, ax = plt.subplots(figsize=(8, 6.4))
    ax.set_xlim(-160, 160); ax.set_ylim(-40, 420); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(Rectangle((-150, -30), 300, 12, fc="#222", ec="none")); ax.text(155, -24, "black felt", fontsize=8, va="center")
    ax.add_patch(Rectangle((-95, -18), 190, 14, fc="#cfd8dc", ec=INK, lw=1)); ax.text(155, -10, "printed cradle (PETG)", fontsize=8, va="center")
    for x in (-58, 38):
        ax.add_patch(Rectangle((x, -9), 20, 5, fc=ACC2, ec="none"))
    ax.text(-48, -40, "PTC pads", fontsize=8, ha="center", color=ACC2)
    ax.add_patch(Polygon([(-77, -4), (77, -4), (61, 22), (-61, 22)], closed=True, fc="#e0e0e0", ec=INK, lw=1, alpha=0.9))
    ax.add_patch(Polygon([(-61, -4), (61, -4), (61, 22), (-61, 22)], closed=True, fc="none", ec="none"))
    ax.add_patch(Rectangle((-60, -4), 120, 4, fc="#9ecae1", ec="none")); ax.text(155, 6, "pie pan + 3 mm soap solution", fontsize=8, va="center")
    th = np.linspace(0, np.pi, 100)
    ax.plot(50 * np.cos(th), 50 * np.sin(th), color=ACC, lw=2.2); ax.text(55, 45, "half bubble\nØ ~100 mm", color=ACC, fontsize=8)
    for x in (-48, 48):
        ax.annotate("", xy=(x * 0.55, 46), xytext=(x, 8), arrowprops=dict(arrowstyle="->", color=WARM, lw=1.5, connectionstyle="arc3,rad=-0.25" if x < 0 else "arc3,rad=0.25"))
    ax.text(0, 62, "warm plumes rise\nand meet near the top", ha="center", fontsize=7.5, color=WARM)
    ax.add_patch(Rectangle((-110, -4), 220, 170, fc="none", ec=MUTE, lw=1.2, ls="--")); ax.text(-158, 120, "clear draft\nshield (box)", fontsize=8, color=MUTE)
    ax.add_patch(Rectangle((-12, 300), 24, 10, fc=INK)); ax.text(20, 305, "phone, lens down (~25 cm above pan)", fontsize=8, va="center")
    ax.add_patch(Arc((0, 296), 90, 16, theta1=180, theta2=360, color=WARM, lw=3)); ax.text(-150, 290, "ring light\n(diffuse white)", fontsize=8, color=WARM)
    ax.plot([0, 0], [310, 400], color=MUTE, lw=2); ax.plot([0, 120], [400, 400], color=MUTE, lw=2); ax.text(60, 405, "tripod arm", fontsize=8, ha="center", color=MUTE)
    ax.plot([-6, -40], [298, 20], color="#999", lw=0.6, ls=":"); ax.plot([6, 40], [298, 20], color="#999", lw=0.6, ls=":")
    ax.set_title("Side view (to scale, mm)", loc="left", fontsize=10)
    fig.savefig(OUT / "side_view.png", dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def top_view():
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw={"width_ratios": [1, 1.5]})
    ax = axs[0]
    ax.set_xlim(-100, 100); ax.set_ylim(-100, 100); ax.set_aspect("equal"); ax.axis("off")
    ax.add_patch(Circle((0, 0), 95, fc="#cfd8dc", ec=INK)); ax.add_patch(Circle((0, 0), 61, fc="#e8eef1", ec=INK))
    ax.add_patch(Circle((0, 0), 50, fc="#e7f4f2", ec=ACC, lw=2))
    for a, c in [(0, ACC2), (60, ACC2), (90, ACC2), (120, ACC2)]:
        r = np.deg2rad(a); x, y = 48 * np.cos(r), 48 * np.sin(r)
        ax.add_patch(Rectangle((x - 10, y - 8), 20, 16, angle=0, fc=c, alpha=0.8, ec="none"))
        ax.text(76 * np.cos(r), 76 * np.sin(r), f"{a}°", ha="center", va="center", fontsize=9)
    ax.add_patch(Wedge((0, 0), 30, 0, 90, fc="none", ec=WARM, lw=1.5)); ax.text(14, 10, "Δφ", color=WARM, fontsize=10)
    ax.set_title("Top view: pad A at 0°, pad B at 60/90/120°", fontsize=9.5, loc="left")
    ax = axs[1]; ax.axis("off")
    rows = [("Rig setting", "Sim parameter", "Guessed link (to measure)"),
            ("pad B azimuth Δφ", "separation d₀", "plumes meet near the pole;\nlarger Δφ, larger d₀"),
            ("power ratio P_B / P_A", "strength ratio Γ₂/Γ₁", "hotter plume, stronger vortex\n(Meuel et al. 2013)"),
            ("launch delay", "timing / phase", "offsets the pair before\nthey meet"),
            ("pad size, launch length", "core radius a", "longer, wider plume,\nfatter core"),
            ("base heat; turntable\n(upgrade)", "background shear", "steering flow; rotation\nadds Coriolis"),
            ("soap / glycerol mix", "Reynolds number", "more glycerol, more\ndamping")]
    y = 0.97
    for i, r in enumerate(rows):
        for j, (txt, x) in enumerate(zip(r, (0.0, 0.36, 0.68))):
            ax.text(x, y, txt, fontsize=8, weight="bold" if i == 0 else "normal", va="top", color=INK if j < 2 else MUTE)
        y -= 0.135
    ax.set_title("How rig knobs map to the simulation (all links are hypotheses)", fontsize=9.5, loc="left")
    fig.savefig(OUT / "top_view.png", dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    wiring(); side_view(); top_view()
    print("wrote", sorted(p.name for p in OUT.glob("*.png")))
