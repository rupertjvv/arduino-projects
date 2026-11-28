/*
 * mic-level-serial.ino - Streams raw microphone readings over serial.
 *
 * One reading of A0 per line at 9600 baud, for the Serial Plotter or for
 * tools/mic_calibrate.py:
 *  - setup()
 *  - loop()
 *
 * Author: Rupert
 */

// Rupert - Created function, opens serial at 9600 baud
void setup() {
  Serial.begin(9600);
}

// Rupert - Created function, sends one raw reading every 10ms
void loop() {
  int micValue = analogRead(A0);
  Serial.println(micValue);
  
  // keeps the plotter readable
  delay(10); 
}
