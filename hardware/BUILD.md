# Build and run the rig: a guide for teachers

About two hours to build and one class period for the first experiment. No soldering is needed. The parts list is in [`bom.csv`](bom.csv) (core parts about $45), and the design reasoning is in [`DESIGN.md`](DESIGN.md).

> **Status:** this guide comes from a design that **has not yet been built**. Steps marked `TODO(builder)` need someone with the parts in hand to confirm them. If you build it, please open an issue or pull request with what you changed. That is how this project improves.

## What you need besides the parts list

A laptop with the Arduino IDE (free), a USB cable for the Arduino, scissors, a ruler, a drinking straw, and a phone that records 60 fps video. A 3D printer helps but isn't required.

## 0. Kitchen warm-up (no electronics)

Do this before buying any electronics. It needs only the soap solution from step 1, a pie pan, a bowl, a kettle and a phone.

1. Fill a bowl with hot tap water, not boiling (about 50 to 60 °C). Rest the pie pan on the bowl so its base sits in the warm water.
2. Pour in about 3 mm of soap solution and blow a half bubble with a straw (see step 7).
3. Put the clear box over it, turn on the diffuse light and film from above.

Warm film rises from the rim toward the top, and the colours should start to swirl. You may see vortices form on their own, which is what the published experiments report for uniform heating. If you get swirls, your soap, light and camera are good enough, and the heater pads only have to make those vortices appear **where and when you choose**. `TODO(builder)`: confirm a water temperature that gives visible swirls without popping the bubble in under a minute.

## 1. Make the soap solution (do this the day before)

Start recipe (`TODO(builder)`: tune it):

| Ingredient | Amount |
| --- | --- |
| Distilled water | 400 mL |
| Dish soap (plain, no lotion) | 40 mL |
| Glycerin | 20 mL |

Stir gently so it doesn't foam. Let it rest overnight with the lid on. Old solution usually makes longer-lived bubbles. More glycerin gives longer bubble life and slower, more damped flow.

## 2. Build the cradle

**With a 3D printer:** print `cad/cradle.stl` in **PETG**, 3 walls, 20% infill. Don't use PLA: it softens near the pads' temperature.

**Without one:** cut a 19 cm disc from a cork trivet or several layers of corrugated card topped with cork. Put the pie pan on it upside down and trace the bottom's outline. Then use a protractor to mark four pad positions 48 mm from the centre, at 0°, 60°, 90° and 120°. Cut a 25 × 20 mm pocket at each mark, deep enough that a pad sits flush with the surface.

## 3. Fit the heater pads

1. Put a 25 × 20 mm piece of cork in the bottom of each pocket, then the PTC pad on top with its wires running out along the channel.
2. Tape a thermistor beside pad 0° and another beside the pad you'll use first as pad B. The thermistors measure the pan just next to the pad, not the pad itself.
3. Seat the pie pan in the cradle. The pads should press on the underside of the pan. Tape the pan rim down at two points with Kapton tape.

## 4. Wire the electronics on the breadboard

Follow `img/wiring.png` and the pin table in `DESIGN.md`. Then check these five things before plugging in:

- [ ] The 12 V supply goes **only** to VIN, the pad tops and the barrel-jack terminal, never to a 5 V pin.
- [ ] Each MOSFET is wired gate–drain–source from left to right with the label facing you (IRLZ44N). The source goes to GND.
- [ ] Each gate has a 10 kΩ resistor to GND.
- [ ] The 3-way switch's common terminal goes to MOSFET B's drain, and its three outer terminals go to the 60°, 90° and 120° pads.
- [ ] The sync LED sits where the phone will see it, at the edge of the pan.

## 5. Load the firmware

Open `firmware/collider/collider.ino` in the Arduino IDE, pick your board (Nano, or "ATmega328P (Old Bootloader)" for many clones) and upload. Open the Serial Monitor at **115200 baud**. You should see a header line, then CSV rows ten times a second. Both temperatures should be near room temperature.

Type `set base 0` and press Enter. Turn both knobs to zero, then press FIRE. The LED should flash, and the duty columns should change for a few seconds and then return to zero.

## 6. Set up the camera and light

1. Put black felt under the cradle and behind it.
2. Mount the phone lens-down about 25 cm above the pan's centre: on a tripod arm, or on a ruler bridged across two stacks of books.
3. Light: a ring light round the phone, or a desk lamp shining down through a sheet of baking paper held above the shield. You want an even white glow reflected in the bubble, not a bright spot.
4. Put the clear box over everything except the phone. If the box has a lid, cut a hole for the lens.
5. In the camera app, lock focus and exposure on the pan (long-press on most phones), choose 1080p at 60 fps, and turn off HDR.

## 7. Blow the bubble

1. Pour about 3 mm of solution into the pan.
2. Wet the straw, touch it to the solution near the centre, and blow slowly. Stand the dome gauge behind the pan and stop when the bubble's outline fills the arc (about 10 cm across).
3. Pull the straw out sideways. Put the shield back on.

## 8. First experiments (one class period)

Work in order. Each step answers a question that the next one depends on.

| # | Do this | Look for | Record |
| --- | --- | --- | --- |
| 1 | `set base 20`, wait 2 minutes | Slow colour bands rising from the edge, which is convection | Video, 30 s |
| 2 | Fire pad A alone: `set pb 0`, `set pa 100`, FIRE | Does one swirl form? Two of opposite spin? None? | Video plus serial log, 10 tries |
| 3 | Same as 2 with pad B on the 120° switch setting | Does it match 2? | 10 tries |
| 4 | Both pads, equal power, Δφ = 120° | Two swirls that meet near the top: do they orbit, merge, or bounce apart? | 10 tries |
| 5 | Repeat 4 with Δφ = 90° and 60° | Does a smaller separation give more merging? (The sim predicts it does.) | 10 tries each |
| 6 | Δφ = 90°, `pb` at 50%, 30%, 15% | Does the weaker vortex get torn into a spiral arm (straining out)? | 10 tries each |

Copy each serial log into a text file named after the video (for example `run04_dphi90.csv`).

## 9. Analyse the video

On any computer with Python 3 and numpy:

```bash
ffmpeg -i run04.mp4 -vf "fps=30,scale=384:-1" frames/run04_%04d.png
python3 -m pipeline.cli frames/ --fps 30 --out out/run04
```

The tool posterizes every frame, computes the flow between frames, marks the vortex cores, and writes `tracks.csv` (positions and separation over time) plus PNGs you can show in class. The same steps on simulated frames are in `experiments/run_pipeline.py`.

## Troubleshooting

| Problem | Try |
| --- | --- |
| Bubble pops in seconds | Older solution, more glycerin, lower base power, check for drafts |
| No colours, just grey | The light must reflect off the bubble into the lens. Move the lamp, and use a broader diffuser. |
| Colours but no motion | Raise the base power. Check that the pad actually heats (look at the serial log). |
| Everything swirls at once | Too much base heat. Lower the base power so only the launches drive the flow. |
| Temperature reads `nan` | The thermistor is unplugged or the divider is miswired. The sketch cuts power, which is intended. |

## Safety reminders

The pads reach about 80 °C. Low-voltage DC only. Keep liquids away from the breadboard. Adults handle the 3D printer and any soldering.
