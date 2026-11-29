# Colliding Hurricanes rig: system design

A classroom rig for making two vortices on a half soap bubble and steering them into each other. Core parts cost about **$45** (`bom.csv`, tier `core`). With every upgrade the total is about **$108**, under the $150 ceiling. The phone, a lamp and a stack of books are borrowed, not bought.

**Prices are estimates and have not been checked against live listings** (`TODO(author)`: check before ordering). Everything else here is a first design that **has not been built yet**. The rig settings are matched to simulation parameters only as hypotheses (see [How the knobs map to the sim](#how-the-knobs-map-to-the-sim)).

Step-by-step assembly and a first-day lesson plan are in [`BUILD.md`](BUILD.md).

## A kitchen rig, not a lab rig

The bubble experiments this builds on were done with research equipment: a machined, temperature-controlled base, careful control of the surrounding air, and scientific cameras. Most schools can't buy or maintain that. This design aims for the other end. **If you can bake a pie and use a 3D printer, you can build it.**

| Need | Lab version (approximate) | This rig |
| --- | --- | --- |
| Heating the base | Machined metal base held at a set temperature | Disposable pie pan and self-limiting 12 V heater pads that can't overheat |
| Control | Lab temperature controller | A $5 Arduino, two knobs and a button |
| Power | Bench supplies | A 12 V wall adapter. No mains wiring and no soldering. |
| Draft shield | Enclosed setup | A clear storage box or cake dome |
| Camera | Scientific camera | A phone on a stack of books |
| Analysis | Custom lab code | The open pipeline in this repo, which runs on a laptop |
| Parts | Machine shop, specialist suppliers | Grocery store, pharmacy (glycerin) and common online listings |
| Printed part | None | One cradle, about 110 g of PETG. A cardboard template works too. |

The lab column describes the general class of setup, not one paper's exact apparatus.

There is also a **no-electronics Step 0** in [`BUILD.md`](BUILD.md#0-kitchen-warm-up-no-electronics): a bubble on a pie pan resting on a bowl of hot tap water. It heats the whole base at once, the way the published experiments do, so you can practise the soap recipe, the lighting and the filming before you build anything. Swapping the soap film for a thin oil layer on a water bath is another variant on the same pan (bom.csv, upgrade tier), useful for practising flow tracking on a surface that doesn't pop.

## The idea in one picture

![Side view](img/side_view.png)

Kellay's group showed that a half bubble heated at its base convects like an atmosphere. Warm film rises from the equator toward the pole, and long-lived, isolated vortices form that behave statistically like hurricanes (Seychelles et al. 2008; Meuel et al. 2013). They used uniform heating, so vortices appeared wherever they liked.

This rig makes the heating **local and timed**. Two small heater pads sit under the rim of the pan at chosen azimuths. When a pad fires, it sends a warm plume up that side of the bubble. Plumes from two pads rise along two meridians and converge toward the pole, which is where we expect the two vortices to meet. The phone looks straight down at the pole.

**This mechanism is a hypothesis.** The first job for a builder is to find out whether a single pad makes a single vortex at all (see [Risks](#risks-and-the-first-bench-tests)).

## Architecture

| Block | Parts | Job |
| --- | --- | --- |
| Base | 6-inch aluminium pie pan, about 3 mm of soap solution, half bubble about 100 mm across | The "planet". A thin pan spreads heat poorly, so the hot spots stay local. |
| Heaters | Four 12 V PTC pads at 0°, 60°, 90° and 120° under the pan rim | Pad A (0°) is always one vortex source. A 3-way switch picks which other pad is B, so the launch separation Δφ is 60°, 90° or 120°. |
| Drivers | Two IRLZ44N logic-level MOSFETs, PWM from the Arduino | Set each pad's power from 0 to 100%. |
| Sensing | Two 10 k NTC thermistors taped beside the active pads | Log the pad temperatures and cut power above 90 °C. |
| Controls | Two knobs (power A and B), a FIRE button, USB serial | Set the launch parameters by hand or from a laptop. |
| Sync | White LED in the camera's view, lit for 300 ms at FIRE | Line up the video frames with the temperature log. |
| Imaging | Phone above the pole, diffuse white light, black felt, clear draft shield | Thin-film interference colours show film thickness. Their motion is what the pipeline turns into velocity. |
| Mechanics | Printed PETG cradle (`cad/cradle.scad`) and a dome profile gauge (`cad/dome_gauge.scad`) | Fix the pad positions and repeat the bubble size from run to run. |

![Top view and parameter map](img/top_view.png)

## How the knobs map to the sim

The simulation (`sims/v1-vortex-pair.html`) is a flat, doubly periodic 2D toy. A bubble is a curved, stratified, thermally driven film. Treat every row below as a hypothesis to measure.

| Rig setting | Sim parameter | Why we guess this | How to check |
| --- | --- | --- | --- |
| Pad B azimuth Δφ (60/90/120°) | Separation `d0` | Plumes rise along different meridians and meet near the pole. Their spacing when the vortices form sets `d0`. | Track both cores; measure the separation at the first frame that shows two cores. |
| Power ratio P_B/P_A | Strength ratio `ratio` = Γ₂/Γ₁ | Vortex intensity grows with the temperature difference that drives it (Meuel et al. 2013). | Fit Γ from the camera-derived vorticity of each core (pipeline step 4). |
| Launch delay | Timing (phase of the pair) | A head start lets one vortex form and move first. | Compare tracks with delay 0 and delay > 0. |
| Pad size, launch length | Core radius `a` | A longer, wider plume should make a fatter core. | Okubo–Weiss core area vs launch length. |
| Base heat; turntable upgrade | Background `shear` | Uniform base heating sets up a mean circulation, and rotation adds a Coriolis-like effect. Neither is the sim's shear exactly. | Measure the mean flow with no launch. |
| Soap and glycerol mix | Reynolds number `Re` | Glycerol thickens the film and raises its viscosity. | Compare how fast an isolated vortex decays. |

## Electrical

![Wiring](img/wiring.png)

### Pin table (Arduino Nano or Uno)

| Pin | Connects to | Notes |
| --- | --- | --- |
| VIN | +12 V | The Nano's regulator drops this to 5 V. Logic draws under 50 mA. |
| GND | Supply ground and MOSFET sources | One common ground. |
| D9 (PWM) | 220 Ω → gate of MOSFET A | 10 kΩ from gate to GND keeps the pad off during reset. |
| D10 (PWM) | 220 Ω → gate of MOSFET B | Same. The drain goes to the common pole of the 3-way switch. |
| A0, A1 | Thermistor dividers (5 V – NTC – pin – 10 kΩ – GND) | Beta 3950 conversion is in the sketch. |
| A2, A3 | Knob wipers | Set the launch power when `knobs=1`. |
| D2 | FIRE button to GND | Internal pull-up. |
| D13 | 330 Ω → sync LED → GND | Put the LED at the edge of the camera's view. |

### Power budget

| Load | Estimate | Basis |
| --- | --- | --- |
| One PTC pad, cold start | ~10 W (0.8 A) | PTC resistance is lowest when cold (typical listing value; measure yours) |
| One PTC pad near its set temperature | ~3–5 W | Self-limiting behaviour |
| Two pads at once, worst case | ~20 W (1.7 A) | Both cold, both at 100% |
| Arduino | <0.5 W | |
| **Supply** | **12 V 3 A (36 W)** | About 40% headroom over the worst case |

At 1 A an IRLZ44N with 5 V on its gate dissipates well under 0.1 W, so it needs no heat sink.

### Firmware

`firmware/collider/collider.ino` (no libraries):

- Each pad runs at a **base** duty between launches. Pressing FIRE (or sending `fire` over serial) runs pad A at power `pa` for `ta` ms and pad B at `pb` for `tb` ms, with B starting `delay` ms after A. A negative delay fires B first.
- It logs `ms,phase,TA_C,TB_C,dutyA,dutyB` as CSV at 10 Hz. Open the Arduino Serial Plotter to watch it live, or copy the log into a file for analysis.
- Either pad shuts off if its thermistor reads above 90 °C or reads open.

## Mechanical

![Cradle](img/cad_cradle.png)

- **`cad/cradle.scad`**: a 190 mm disc with four pad pockets at a 48 mm radius (0°, 60°, 90°, 120°), wire channels, a thermistor hole beside each pad, a lip that centres the pan, an insulating air gap under the pan's centre, and degree marks every 10°. Print it in **PETG** (PLA softens near 60 °C). The STL is next to the source. No printer? Trace the pockets onto a cork mat instead (`BUILD.md`).
- **`cad/dome_gauge.scad`**: a card with a 100 mm half-circle window. Stand it behind the pan and blow until the bubble fills the arc. It never touches the film, because a wet contact would pin the flow.
- All dimensions are first guesses to check against the parts you actually buy. They are marked `TODO(builder)` in the source.

## Optics

- Thin-film colours are seen in **reflection**. You need a broad, even, white source that the bubble reflects into the lens: a ring light round the phone, or a lamp shining on a sheet of baking paper above the shield. A point source gives a single glare spot. Our spoofed frames include one to stress the pipeline.
- Black felt under and behind the bubble.
- Lock focus and exposure on the phone. Use 60 fps or faster at 1080p. Turn off HDR and beauty filters, because the pipeline wants the raw colours.
- Keep the phone parallel to the pan. The pipeline assumes a flat view of the polar cap, which is an approximation (open question 3).

## Risks and the first bench tests

In order of how likely each one is to sink the design:

1. **Does a single pad make a single, coherent vortex?** Kellay's vortices came from uniform heating. A local plume might make a vortex *pair* of opposite sign (as a jet does), or nothing coherent at all. **Test:** fire pad A alone 10 times and record what forms. If you get pairs, that's still interesting: two pads then make four vortices, and you can study pair–pair collisions instead.
2. **Bubble lifetime.** Heated bubbles evaporate and burst. Kellay's bubbles lasted long enough for many vortex lifetimes. Ours may not. **Test:** time bubble life against base power and glycerol fraction.
3. **Repeatability.** Room drafts, solution age and pan temperature all drift. **Test:** with fixed settings, measure the spread of the separation at first contact over 10 runs.
4. **Imaging.** Colour bands only show velocity *across* the bands (the aperture problem). Large uniform-colour areas carry no information. **Test:** run the pipeline (`pipeline/cli.py`) on a real clip and check that the Okubo–Weiss cores match the spirals you can see.
5. **Heat getting into the cradle.** PETG is fine to about 75 °C, and the pads self-limit near 80 °C. Cork under each pad is the margin. **Test:** touch-check the cradle after 10 minutes at full power.

## Safety

- The PTC pads get hot enough to burn (about 80 °C). Mount them before powering up, and let them cool before handling.
- Everything on the bench runs at 12 V DC from a plug-in adapter. No mains wiring is exposed.
- Keep the soap solution and the electronics apart. The breadboard sits outside the draft shield.
- No open flames, no hot plates.
- Adult supervision for the soldering if you choose to solder (a breadboard build needs none).

## References

The design leans on Seychelles et al. (2008), Meuel et al. (2013) and Kellay (2017) for the heated-bubble physics. Full entries are in `paper/refs.bib`.
