#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <DHTesp.h>
#include "secrets.h"   // IOTHUB_HOST, SAS_TOKEN

const char* DEVICE_ID = "s01-2026512885";
const unsigned long INTERVAL_MS = 30000;
WiFiClientSecure tls;
PubSubClient mqtt(tls);
DHTesp dht;
unsigned long lastSend = 0;

void connectMqtt() {                       // runs only when the link is down
  String user = String(IOTHUB_HOST) + "/" + DEVICE_ID + "/?api-version=2021-04-12";
  while (!mqtt.connected()) {
    Serial.println("Connecting to IoT Hub...");
    if (!mqtt.connect(DEVICE_ID, user.c_str(), SAS_TOKEN)) {
      Serial.printf("MQTT failed, rc=%d\n", mqtt.state());
      delay(5000);
    }
  }
  Serial.println("Connected");
}

void setup() {
  Serial.begin(115200);
  dht.setup(15, DHTesp::DHT22);            // DHT22 data on GPIO15
  WiFi.begin("Wokwi-GUEST", "", 6);
  while (WiFi.status() != WL_CONNECTED) delay(300);
  configTime(0, 0, "pool.ntp.org");
  tls.setInsecure();                       // simulator only: no certificate check
  mqtt.setServer(IOTHUB_HOST, 8883);
  mqtt.setBufferSize(512);
  mqtt.setKeepAlive(60);
}

void loop() {
  if (!mqtt.connected()) connectMqtt();
  mqtt.loop();
  if (lastSend && millis() - lastSend < INTERVAL_MS) return;
  lastSend = millis();
  TempAndHumidity d = dht.getTempAndHumidity();
  if (isnan(d.temperature) || isnan(d.humidity)) return;
  char body[200], topic[128];
  snprintf(body, sizeof body,
    "{\"deviceId\":\"%s\",\"scenario\":\"S01\",\"temperature\":%.1f,\"humidity\":%.1f}",
    DEVICE_ID, d.temperature, d.humidity);
  snprintf(topic, sizeof topic,
    "devices/%s/messages/events/$.ct=application%%2Fjson&$.ce=utf-8", DEVICE_ID);
  Serial.printf("%s %s\n", mqtt.publish(topic, body) ? "Sent" : "Send failed", body);
}
