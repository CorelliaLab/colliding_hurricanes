// Colliding Hurricanes rig: dome profile gauge.
// A flat card with a half-circle window. Stand it on the cradle edge behind the pan and,
// looking from the front, blow the half-bubble until its outline fills the arc. Nothing
// touches the film (a wet contact would pin it). PETG or PLA; or cut from card. Units: mm.
dome_d = 100;      // target half-bubble diameter (TODO(builder): tune for your pan)
pan_lift = 20;     // height of the pan's solution surface above the card's foot
w = 150; h = pan_lift + dome_d/2 + 20; t = 2;
$fn = 160;
difference() {
  cube([w, t, h]);
  // half-circle window centred on the solution surface
  translate([w/2, -1, pan_lift]) rotate([-90, 0, 0]) difference() {
    cylinder(d = dome_d + 2, h = t + 2);
    cylinder(d = dome_d - 2, h = t + 2);
  }
}
