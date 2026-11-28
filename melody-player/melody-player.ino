/*
 * melody-player.ino - Plays a short melody on a piezo buzzer at startup.
 *
 * Notes are frequencies in Hz and durations are musical fractions, so 4 is a
 * quarter note and 2 a half note:
 *  - setup()
 *  - loop()
 *
 * Author: Rupert
 */

// Note frequencies (Hz)
#define NOTE_C4  262
#define NOTE_D4  294
#define NOTE_E4  330
#define NOTE_F4  349
#define NOTE_G4  392
#define NOTE_A4  440
#define NOTE_B4  494
#define NOTE_C5  523

int buzzerPin = 8;

// Melody: notes and durations (4 = quarter, 8 = eighth)
int melody[] = {
  NOTE_C4, NOTE_C4, NOTE_G4, NOTE_G4,
  NOTE_A4, NOTE_A4, NOTE_G4,
  NOTE_F4, NOTE_F4, NOTE_E4, NOTE_E4,
  NOTE_D4, NOTE_D4, NOTE_C4
};

int durations[] = {
  4, 4, 4, 4,
  4, 4, 2,
  4, 4, 4, 4,
  4, 4, 2
};

// Rupert - Created function, plays the melody once
void setup() {
  for (int i = 0; i < 14; i++) {
    int duration = 1000 / durations[i];
    tone(buzzerPin, melody[i], duration);

    // 30% gap so repeated notes stay separate
    delay(duration * 1.3);
    noTone(buzzerPin);
  }
}

// Rupert - Created function, left empty since the melody only plays once
void loop() {
}
