// Engineer badge: your name, a QR code and a small game.
// Arduino Uno or Nano, SSD1306 OLED 128x64 (I2C), two buttons to GND.
//   Button A (D3): name / QR code     Button B (D2): play, then jump
#include <Wire.h>
#include <EEPROM.h>
#include <Adafruit_SSD1306.h>
#include <qrcode.h>

// ---- change these four lines ----
const char FIRST[] = "YOUR";                 // 7 letters at most
const char LAST[]  = "NAME";                 // 7 letters at most
const char UNDER[] = "Engineering student";  // 21 letters at most
const char LINK[]  = "https://example.com";  // 53 letters at most
// ---------------------------------
static_assert(sizeof FIRST <= 8 && sizeof LAST <= 8, "FIRST and LAST: 7 letters at most");
static_assert(sizeof UNDER <= 22, "UNDER: 21 letters at most");
static_assert(sizeof LINK <= 54, "LINK: 53 letters at most");

const byte BUTTON_A = 3, BUTTON_B = 2, GROUND = 57;
Adafruit_SSD1306 oled(128, 64, &Wire);
QRCode qr;
uint8_t squares[106];  // version 3 has 29 x 29 squares, one bit each
bool codePage = false;

// True once per press. The 30 ms wait filters out the bouncing of the contacts.
bool pressed(byte pin) {
  static bool down[2];
  static unsigned long since[2];
  byte i = pin == BUTTON_B;
  bool now = digitalRead(pin) == LOW;
  if (now == down[i] || millis() - since[i] < 30) return false;
  down[i] = now;
  since[i] = millis();
  return now;
}

void center(const char *text, byte size, byte y) {
  oled.setTextSize(size);
  oled.setCursor((128 - (int)strlen(text) * 6 * size + size) / 2, y);
  oled.print(text);
}

void showName() {
  oled.clearDisplay();
  center(FIRST, 3, 1);
  center(LAST, 3, 27);
  center(UNDER, 1, 55);
  oled.display();
}

void showCode() {
  oled.clearDisplay();
  oled.fillRect(0, 0, 64, 64, SSD1306_WHITE);  // phones want dark squares on a light ground
  for (byte y = 0; y < qr.size; y++)
    for (byte x = 0; x < qr.size; x++)
      if (qrcode_getModule(&qr, x, y)) oled.fillRect(3 + x * 2, 3 + y * 2, 2, 2, SSD1306_BLACK);
  oled.setTextSize(2);
  oled.setCursor(72, 16);
  oled.print(F("Scan"));
  oled.setCursor(72, 34);
  oled.print(F("me"));
  oled.display();
}

void drawGame(int height, int resistor, int score, int best) {
  oled.clearDisplay();
  oled.drawFastHLine(0, GROUND, 128, SSD1306_WHITE);
  oled.drawCircle(16, GROUND - 5 - height, 4, SSD1306_WHITE);     // the electron ...
  oled.drawFastHLine(14, GROUND - 5 - height, 5, SSD1306_WHITE);  // ... and its minus sign
  for (byte i = 0; i < 5; i++)                                    // the resistor: a zigzag, 15 x 10
    oled.drawLine(resistor + i * 3, GROUND - (i % 2 ? 10 : 1), resistor + i * 3 + 3, GROUND - (i % 2 ? 1 : 10), SSD1306_WHITE);
  oled.setTextSize(1);
  oled.setCursor(0, 0);
  oled.print(score);
  oled.setCursor(80, 0);
  oled.print(F("best "));
  oled.print(best);
}

// The electron jumps over resistors. Returns when button A is pressed.
void play() {
  int best = EEPROM.read(0) == 255 ? 0 : EEPROM.read(0);  // 255: never written
  while (true) {
    int height = 0, speed = 0, resistor = 128, score = 0;
    while (true) {
      if (pressed(BUTTON_A)) return;
      if (pressed(BUTTON_B) && height == 0) speed = 8;
      height += speed;
      if (height > 0) speed--;
      else height = speed = 0;
      resistor -= 3 + min(score / 4, 4);  // faster with every fourth one
      if (resistor < -15) {
        resistor = 128 + random(50);
        score++;
      }
      drawGame(height, resistor, score, best);
      oled.display();
      if (resistor > 0 && resistor < 18 && height < 8) break;
    }
    if (score > best) EEPROM.update(0, best = min(score, 254));
    drawGame(height, resistor, score, best);  // again, with the new best
    center("Zap!", 2, 14);
    center("B again   A name", 1, 34);
    oled.display();
    delay(500);  // a jump that came too late must not skip this page
    while (!pressed(BUTTON_B))
      if (pressed(BUTTON_A)) return;
  }
}

void setup() {
  pinMode(BUTTON_A, INPUT_PULLUP);
  pinMode(BUTTON_B, INPUT_PULLUP);
  pinMode(LED_BUILTIN, OUTPUT);
  if (!oled.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {  // no screen found: blink the board's own light
    for (;;) {
      digitalWrite(LED_BUILTIN, !digitalRead(LED_BUILTIN));
      delay(200);
    }
  }
  Wire.setClock(400000);
  oled.setTextColor(SSD1306_WHITE);
  showName();
  qrcode_initText(&qr, squares, 3, ECC_LOW, LINK);  // slow on an Uno, so only once
}

void loop() {
  if (pressed(BUTTON_A)) {
    codePage = !codePage;
    codePage ? showCode() : showName();
  }
  if (pressed(BUTTON_B)) {
    randomSeed(millis());
    play();
    codePage = false;
    showName();
  }
}
