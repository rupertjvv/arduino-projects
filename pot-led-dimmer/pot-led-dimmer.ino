/*
 * pot-led-dimmer.ino - Fades an LED on pin 9 with a potentiometer on A0.
 *
 * The pot is read ten times and averaged, because one reading jitters enough
 * to make the LED flicker:
 *  - readSmoothed()
 *  - setup()
 *  - loop()
 *
 * Author: Rupert
 */

#define POT_PIN  A0
#define LED_PIN  9

// Rupert - Created function, averages 10 readings of the pot
int readSmoothed() {
  long total = 0;
  for (int i = 0; i < 10; i++) {
    total += analogRead(POT_PIN);
    delay(2);
  }
  return total / 10;
}

// Rupert - Created function, sets up the LED pin and serial for the readout
void setup() {
  pinMode(LED_PIN, OUTPUT);
  Serial.begin(9600);
}

// Rupert - Created function, maps the pot to LED brightness and prints both
void loop() {
  int potValue = readSmoothed();
  
  // 200 to 800 is the travel my pot really has, not the nominal 0 to 1023
  int brightness = map(potValue, 200, 800, 0, 255);
  brightness = constrain(brightness, 0, 255); // clamp to safe range
  
  analogWrite(LED_PIN, brightness);

  Serial.print("Pot: ");
  Serial.print(potValue);
  Serial.print("  Brightness: ");
  Serial.println(brightness);

  delay(10);
}