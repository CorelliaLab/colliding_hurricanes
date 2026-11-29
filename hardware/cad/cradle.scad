// Colliding Hurricanes rig: heater cradle.
// Holds a 6-inch aluminium pie pan (the bubble base) above four 12 V PTC heater pads.
// Pads sit at azimuths 0, 60, 90 and 120 degrees, so pad 0 plus any one of the others
// gives a vortex launch separation of 60, 90 or 120 degrees.
// Print in PETG (not PLA: the pads reach ~70-80 C). Units: mm.
// All dimensions are first guesses to check against the parts you buy (TODO(builder)).

pan_bottom_d = 122;   // outside diameter of the pie pan's flat bottom
pan_top_d    = 155;   // rim diameter
pan_depth    = 26;
pad_l = 25; pad_w = 20; pad_t = 5;   // PTC pad incl. aluminium shell
pad_r = 48;           // radius of pad centres (just inside the bubble's foot)
pad_angles = [0, 60, 90, 120];
base_d = 190; base_h = 14; wall = 3;
lip_h = 6;            // pan bottom rests on the pads plus this ring of lip

$fn = 96;

module pad_pocket() {
  // pocket open at the top so the pad presses on the pan; 1.5 mm cork underneath
  translate([-pad_l/2, -pad_w/2, base_h - pad_t]) cube([pad_l, pad_w, pad_t + 1]);
}
module wire_channel(a) {
  rotate([0, 0, a]) translate([pad_r, -3, base_h - pad_t - 3]) cube([base_d/2 - pad_r + 1, 6, 4]);
}

difference() {
  union() {
    cylinder(d = base_d, h = base_h);
    // lip ring that centres the pan
    translate([0, 0, base_h]) difference() {
      cylinder(d = pan_bottom_d + 2*wall + 1, h = lip_h);
      translate([0, 0, -1]) cylinder(d = pan_bottom_d + 1, h = lip_h + 2);
    }
  }
  for (a = pad_angles) rotate([0, 0, a]) translate([pad_r, 0, 0]) pad_pocket();
  for (a = pad_angles) wire_channel(a);
  // central insulating air gap so the pan is heated only at the pads
  translate([0, 0, base_h - 4]) cylinder(d = 2*pad_r - pad_l - 6, h = 5);
  // degree scale: a notch every 10 degrees, a deeper notch every 30
  for (a = [0 : 10 : 350]) rotate([0, 0, a]) translate([base_d/2 - (a % 30 == 0 ? 8 : 4), -0.6, base_h - 1])
    cube([10, 1.2, 2]);
  // pad labels (engraved numbers 0, 60, 90, 120)
  for (a = pad_angles) rotate([0, 0, a]) translate([pad_r + 22, 0, base_h - 0.8])
    rotate([0, 0, 90]) linear_extrude(1) text(str(a), size = 6, halign = "center", valign = "center");
  // cable exit and thermistor holes (one per pad, beside it)
  for (a = pad_angles) rotate([0, 0, a + 9]) translate([pad_r, 0, -1]) cylinder(d = 3.2, h = base_h + 2);
}
