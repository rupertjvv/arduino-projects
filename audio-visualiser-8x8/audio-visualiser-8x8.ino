/*
 * audio-visualiser-8x8.ino - Scrolling sound level meter on an 8x8 LED matrix.
 *
 * Reads the microphone on A0 as a peak to peak spread over 50 ms, turns that
 * into a column height and scrolls the columns right to left. The matrix is
 * multiplexed one column at a time, so only 16 pins drive all 64 LEDs:
 *  - setup()
 *  - loop()
 *
 * Author: Rupert
 */

// The 8 Row Pins (Anodes) connected via 1k resistors
// Matrix Pins: 9, 14, 8, 12, 1, 7, 2, 5
int rowPins[8] = {2, 3, 4, 5, 6, 7, 8, 9};

// The 8 Column Pins (Cathodes) connected directly with jumper wires
// Matrix Pins: 13, 3, 4, 10, 6, 11, 15, 16
int colPins[8] = {10, 11, 12, 13, A1, A2, A3, A4};

// Height of each of the 8 columns, shifted left every frame to scroll
int colHeights[8] = {0, 0, 0, 0, 0, 0, 0, 0};

// Rupert - Created function, sets every pin as an output with all LEDs off
void setup() {
  for (int i = 0; i < 8; i++) {
    pinMode(rowPins[i], OUTPUT);
    pinMode(colPins[i], OUTPUT);

    // rows off are LOW, columns off are HIGH (common cathode)
    digitalWrite(rowPins[i], LOW);
    digitalWrite(colPins[i], HIGH);
  }
}

// Rupert - Created function, samples the mic for one window then draws a few frames
void loop() {
  // track min and max over 50ms, a single read lands anywhere in the waveform
  int maxVal = 0;
  int minVal = 1024;
  unsigned long startTime = millis();

  while (millis() - startTime < 50) {
    int val = analogRead(A0);
    if (val > maxVal) maxVal = val;
    if (val < minVal) minVal = val;
  }

  int peakToPeak = maxVal - minVal;

  // TWEAK THIS: 300 suits my mic at normal volume, tools/mic_calibrate.py measures it for another one
  int newVolumeLevel = map(peakToPeak, 0, 300, 0, 8);

  // a loud noise can map above 8
  newVolumeLevel = constrain(newVolumeLevel, 0, 8);

  // shift the old columns left and put the new level on the right
  for (int i = 0; i < 7; i++) {
    colHeights[i] = colHeights[i + 1];
  }
  colHeights[7] = newVolumeLevel;

  // drawing the frame 5 times sets the scroll speed, more is slower
  for (int frames = 0; frames < 5; frames++) {
    for (int c = 0; c < 8; c++) {

      // LOW lets this column sink current
      digitalWrite(colPins[c], LOW);

      for (int r = 0; r < 8; r++) {
        if (r < colHeights[c]) {
          digitalWrite(rowPins[r], HIGH);
        } else {
          digitalWrite(rowPins[r], LOW);
        }
      }

      // 1ms per column is fast enough for persistence of vision
      delay(1);

      digitalWrite(colPins[c], HIGH);
    }
  }
}
