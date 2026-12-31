// ColdSense ESP32 node: DS18B20 temperature + reed switch (door) -> HTTP POST -> cooling relay.
// Libraries: OneWire, DallasTemperature. NOT tested on real hardware; adjust pins and WiFi.
#include <WiFi.h>
#include <HTTPClient.h>
#include <OneWire.h>
#include <DallasTemperature.h>

const char* WIFI_SSID = "YOUR_WIFI";
const char* WIFI_PASS = "YOUR_PASSWORD";
const char* SERVER = "http://192.168.1.10:8000/api/ingest";   // laptop running server.py
const int PIN_TEMP = 4, PIN_DOOR = 5, PIN_RELAY = 26;
OneWire ow(PIN_TEMP);
DallasTemperature ds(&ow);

void setup() {
  pinMode(PIN_DOOR, INPUT_PULLUP);
  pinMode(PIN_RELAY, OUTPUT);
  ds.begin();
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) delay(300);
}

void loop() {
  ds.requestTemperatures();
  float t = ds.getTempCByIndex(0);
  bool door = digitalRead(PIN_DOOR) == HIGH;            // magnet away = door open
  HTTPClient http;
  http.begin(SERVER);
  http.addHeader("Content-Type", "application/json");
  String body = "{\"device\":\"truck-1\",\"cargo\":\"tomatoes\",\"temp\":" + String(t, 1) +
                ",\"door\":" + (door ? "true" : "false") + "}";
  if (http.POST(body) == 200) {
    String r = http.getString();
    digitalWrite(PIN_RELAY, r.indexOf("cool_") >= 0 ? HIGH : LOW);   // any cool_* command = compressor on
  }
  http.end();
  delay(5000);   // demo rate; the agent assumes ~15 min between readings in a real trip
}
