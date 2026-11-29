// Colliding Hurricanes rig firmware (Arduino Nano or Uno).
// Two PTC heater pads launch two warm plumes into a half soap bubble. You set each pad's
// power and the delay between them; the sketch logs temperatures over USB serial as CSV
// and flashes a sync LED that the camera sees, so video frames can be lined up with the log.
//
// Pins (see hardware/DESIGN.md):
//   D9  -> MOSFET A gate (pad at 0 deg)        D10 -> MOSFET B gate (pad at 60/90/120 deg via switch)
//   A0  <- thermistor A divider               A1  <- thermistor B divider
//   A2  <- power knob A                       A3  <- power knob B
//   D2  <- FIRE button (to GND)               D13 -> sync LED (in camera view)
//
// Serial (115200 baud), one command per line:
//   fire                 run one launch
//   set pa 80            pad A launch power, % (also set by knob A if knobs=1)
//   set pb 60            pad B launch power, %
//   set ta 4000          pad A launch length, ms
//   set tb 4000          pad B launch length, ms
//   set delay 0          delay from A start to B start, ms (negative: B first)
//   set base 15          base power on both pads between launches, %
//   set knobs 1          1: knobs set pa/pb, 0: serial values only
//   show                 print settings
// Everything here is a starting point to tune on the bench. TODO(builder).

const int PIN_A = 9, PIN_B = 10, PIN_TA = A0, PIN_TB = A1, PIN_KA = A2, PIN_KB = A3, PIN_BTN = 2, PIN_LED = 13;
const float T_CUTOFF = 90.0;              // C: pads switch off above this (PTC pads self-limit near 80 C anyway)
const float R_FIXED = 10000.0, R0 = 10000.0, T0 = 298.15, BETA = 3950.0;  // 10k NTC, beta 3950

int pa = 80, pb = 80, base = 15;          // percent
long ta = 4000, tb = 4000, dly = 0;       // ms
bool knobs = true;
long tFire = -1;                          // millis() at launch, -1 when idle
unsigned long lastLog = 0;

float readTempC(int pin) {
  int raw = analogRead(pin);              // thermistor from 5 V to pin, R_FIXED from pin to GND
  if (raw <= 0 || raw >= 1023) return NAN;
  float r = R_FIXED * (1023.0 / raw - 1.0);
  return 1.0 / (log(r / R0) / BETA + 1.0 / T0) - 273.15;
}

int dutyFor(bool isA, long now) {
  if (tFire < 0) return base;
  long t = now - tFire;
  long start = isA ? (dly < 0 ? -dly : 0) : (dly > 0 ? dly : 0);
  long len = isA ? ta : tb;
  return (t >= start && t < start + len) ? (isA ? pa : pb) : base;
}

void show() {
  Serial.print(F("# pa=")); Serial.print(pa); Serial.print(F(" pb=")); Serial.print(pb);
  Serial.print(F(" ta=")); Serial.print(ta); Serial.print(F(" tb=")); Serial.print(tb);
  Serial.print(F(" delay=")); Serial.print(dly); Serial.print(F(" base=")); Serial.print(base);
  Serial.print(F(" knobs=")); Serial.println(knobs);
}

void fire() {
  tFire = millis();
  Serial.print(F("# FIRE ")); show();
}

void handleSerial() {
  static String line;
  while (Serial.available()) {
    char c = Serial.read();
    if (c != '\n' && c != '\r') { line += c; continue; }
    line.trim();
    if (line == "fire") fire();
    else if (line == "show") show();
    else if (line.startsWith("set ")) {
      int sp = line.indexOf(' ', 4);
      String k = line.substring(4, sp); long v = line.substring(sp + 1).toInt();
      if (k == "pa") pa = constrain(v, 0, 100); else if (k == "pb") pb = constrain(v, 0, 100);
      else if (k == "ta") ta = v; else if (k == "tb") tb = v; else if (k == "delay") dly = v;
      else if (k == "base") base = constrain(v, 0, 100); else if (k == "knobs") knobs = v != 0;
      show();
    }
    line = "";
  }
}

void setup() {
  pinMode(PIN_A, OUTPUT); pinMode(PIN_B, OUTPUT); pinMode(PIN_LED, OUTPUT);
  pinMode(PIN_BTN, INPUT_PULLUP);
  Serial.begin(115200);
  Serial.println(F("# Colliding Hurricanes rig"));
  Serial.println(F("ms,phase,TA_C,TB_C,dutyA,dutyB"));
}

void loop() {
  unsigned long now = millis();
  handleSerial();
  if (knobs) { pa = map(analogRead(PIN_KA), 0, 1023, 0, 100); pb = map(analogRead(PIN_KB), 0, 1023, 0, 100); }
  static bool lastBtn = HIGH; bool b = digitalRead(PIN_BTN);
  if (lastBtn == HIGH && b == LOW && tFire < 0) fire();
  lastBtn = b;

  float TA = readTempC(PIN_TA), TB = readTempC(PIN_TB);
  int dA = dutyFor(true, now), dB = dutyFor(false, now);
  if (!(TA < T_CUTOFF)) dA = 0;           // also cuts power if the thermistor is unplugged (NAN)
  if (!(TB < T_CUTOFF)) dB = 0;
  analogWrite(PIN_A, map(dA, 0, 100, 0, 255));
  analogWrite(PIN_B, map(dB, 0, 100, 0, 255));

  // sync LED: on for the first 300 ms after FIRE
  digitalWrite(PIN_LED, (tFire >= 0 && (long)(now - tFire) < 300) ? HIGH : LOW);
  if (tFire >= 0 && (long)(now - tFire) > (abs(dly) + max(ta, tb) + 1000)) { tFire = -1; Serial.println(F("# DONE")); }

  if (now - lastLog >= 100) {             // 10 Hz CSV log
    lastLog = now;
    Serial.print(now); Serial.print(','); Serial.print(tFire >= 0 ? "launch" : "idle"); Serial.print(',');
    Serial.print(TA, 1); Serial.print(','); Serial.print(TB, 1); Serial.print(',');
    Serial.print(dA); Serial.print(','); Serial.println(dB);
  }
}
