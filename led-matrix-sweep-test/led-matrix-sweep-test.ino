/*
 * led-matrix-sweep-test.ino - Lights the 8x8 matrix one LED at a time.
 *
 * A wiring check to run before the visualiser. Each LED stays on for 100 ms,
 * column by column, so a pin in the wrong place shows up as a jump in the
 * sweep:
 *  - setup()
 *  - loop()
 *
 * Author: Rupert
 */

// The 8 Row Pins (Anodes) - Connected via 1k resistors
int rowPins[8] = {2, 3, 4, 5, 6, 7, 8, 9}; 

// The 8 Column Pins (Cathodes) - Connected directly
int colPins[8] = {10, 11, 12, 13, A1, A2, A3, A4}; 

// Rupert - Created function, sets every pin as an output with all LEDs off
void setup() {
  for (int i = 0; i < 8; i++) {
    pinMode(rowPins[i], OUTPUT);
    pinMode(colPins[i], OUTPUT);
    
    digitalWrite(rowPins[i], LOW);   // Rows OFF (LOW)
    digitalWrite(colPins[i], HIGH);  // Columns OFF (HIGH)
  }
}

// Rupert - Created function, sweeps each column left to right and each row top to bottom
void loop() {
  for (int c = 0; c < 8; c++) {
    digitalWrite(colPins[c], LOW);
    
    for (int r = 0; r < 8; r++) {
      digitalWrite(rowPins[r], HIGH);
      delay(100);                     // slow enough to follow by eye
      digitalWrite(rowPins[r], LOW);
    }
    
    digitalWrite(colPins[c], HIGH);
  }
}
