// Tier 3 fixture: boot, serial markers, and one button-to-LED transition.
// This is simulation evidence only; see sim/esp32-blink/manifest.json.

#include <Arduino.h>

namespace {
constexpr uint8_t kLedPin = 2;
constexpr uint8_t kButtonPin = 5;
constexpr uint32_t kDebounceMs = 20;

bool gLedOn = false;
bool gLastReading = HIGH;
bool gStableReading = HIGH;
uint32_t gLastChangeMs = 0;

void publish(const char* event) {
  Serial.print("level=INFO event=");
  Serial.println(event);
}
}  // namespace

void setup() {
  pinMode(kLedPin, OUTPUT);
  pinMode(kButtonPin, INPUT_PULLUP);
  digitalWrite(kLedPin, LOW);

  Serial.begin(115200);
  delay(100);
  publish("boot board=esp32-devkit-v1 tier=simulation");
  Serial.println("READY");
}

void loop() {
  const bool reading = digitalRead(kButtonPin);
  if (reading != gLastReading) {
    gLastChangeMs = millis();
    gLastReading = reading;
  }

  if (millis() - gLastChangeMs >= kDebounceMs && reading != gStableReading) {
    gStableReading = reading;
    if (gStableReading == LOW) {
      gLedOn = !gLedOn;
      digitalWrite(kLedPin, gLedOn ? HIGH : LOW);
      publish("button state=pressed");
    }
  }

  delay(5);
}
