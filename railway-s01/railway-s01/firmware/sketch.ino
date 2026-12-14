#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <DHTesp.h>
#include "secrets.h"   // API_URL, DEVICE_KEY

const char* DEVICE_ID = "s01-2026512885";
const unsigned long INTERVAL_MS = 30000;
WiFiClientSecure tls;
HTTPClient http;
DHTesp dht;
unsigned long lastSend = 0;

void setup() {
  Serial.begin(115200);
  dht.setup(15, DHTesp::DHT22);            // DHT22 data on GPIO15
  WiFi.begin("Wokwi-GUEST", "", 6);
  while (WiFi.status() != WL_CONNECTED) delay(300);
  configTime(0, 0, "pool.ntp.org");
  tls.setInsecure();                       // simulator only: no certificate check
  http.setReuse(true);
}

void loop() {
  if (lastSend && millis() - lastSend < INTERVAL_MS) return;
  lastSend = millis();
  TempAndHumidity d = dht.getTempAndHumidity();
  if (isnan(d.temperature) || isnan(d.humidity)) return;
  char body[200];
  snprintf(body, sizeof body,
    "{\"deviceId\":\"%s\",\"scenario\":\"S01\",\"temperature\":%.1f,\"humidity\":%.1f}",
    DEVICE_ID, d.temperature, d.humidity);
  http.begin(tls, API_URL);
  http.addHeader("Content-Type", "application/json; charset=utf-8");
  http.addHeader("X-Device-Key", DEVICE_KEY);
  int code = http.POST(body);
  Serial.printf("HTTP %d %s\n", code, body);
  http.end();
}
