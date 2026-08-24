#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <DHT.h>
#include <ArduinoJSON.h>
#include "secrets.h"
#include <ESP32Servo.h>

const int DHTPIN = 13;
const int BUZZER_PIN = 26;
const int LED_PIN = 27;
const int DHTTYPE = DHT22;
const int SERVO_PIN = 33;

const char* TELEMETRY_TOPIC = "warehouse/esp32/telemetry";
const char* ALERT_TOPIC = "warehouse/esp32/alert";
const char* STATUS_TOPIC = "warehouse/esp32/status";
const char* CONTROL_TOPIC = "warehouse/esp32/control";

const float TEMP_LIMIT = 37.0;
const float HUM_LIMIT = 70.0;
const int SERVO_ALERT_ANGLE = 90;
const int SERVO_NORMAL_ANGLE = 0;

WiFiClientSecure wifiClient;
PubSubClient mqtt(wifiClient);
DHT dht(DHTPIN, DHTTYPE);
Servo servo;

unsigned long lastPublish = 0;
const unsigned long publishInterval = 5000;

bool alertAcknowledged = false;
bool alertActive = false;

void connectWiFi() {

  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  wifiClient.setCACert(CA_CERT);

  Serial.print("Connecting WiFi");

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println("\nWiFi Connected");
}

void publishStatus() {
  JsonDocument doc;
  doc["deviceId"] = "esp32";
  doc["status"] = "ONLINE";
  doc["alert"] = alertActive;
  doc["timestamp"] = millis();

  char payload[128];
  serializeJson(doc, payload);

  mqtt.publish(STATUS_TOPIC, payload, true);
}

void connectMQTT() {
  
  while (!mqtt.connected()) {

    Serial.print("Connecting MQTT...");

    if (mqtt.connect("esp32", MQTT_USER, MQTT_PASSWORD)) {
      
      Serial.println("Connected");

      alertActive = false;
      publishStatus();
      mqtt.subscribe(CONTROL_TOPIC);
    } else {
      
      Serial.print("Failed: ");
      Serial.println(mqtt.state());
      
      delay(3000);
    }
  }
}

void publishTelemetry(float temperature, float humidity) {

  JsonDocument doc;
  doc["deviceId"] = "esp32";
  doc["temperature"] = temperature;
  doc["humidity"] = humidity;
  doc["timestamp"] = millis();

  char payload[128];
  serializeJson(doc, payload);

  mqtt.publish(TELEMETRY_TOPIC, payload);
}

void publishAlert(float temperature, float humidity) {

  String type = "BOTH";

  if (temperature > TEMP_LIMIT && humidity <= HUM_LIMIT)
    type = "TEMPERATURE";

  if (humidity > HUM_LIMIT && temperature <= TEMP_LIMIT)
    type = "HUMIDITY";

  JsonDocument doc;
  doc["deviceId"] = "esp32";
  doc["type"] = type;
  doc["temperature"] = temperature;
  doc["humidity"] = humidity;
  doc["message"] = "Threshold exceeded";
  doc["timestamp"] = millis();

  char payload[192];
  serializeJson(doc, payload);

  servo.write(SERVO_ALERT_ANGLE);
  mqtt.publish(ALERT_TOPIC, payload);
}

void turnOffAlert() {

  digitalWrite(LED_PIN, LOW);
  digitalWrite(BUZZER_PIN, LOW);

  servo.write(SERVO_NORMAL_ANGLE);
  Serial.println("Alert deactivated");
}

void onMessageReceived(char* topic, byte* payload, unsigned int length) {

  if (strcmp(topic, CONTROL_TOPIC) != 0)
    return;

  JsonDocument doc;

  DeserializationError error = deserializeJson(doc, payload, length);

  if (error) {
    Serial.println("Invalid JSON");
    return;
  }

  const char* deviceId = doc["deviceId"];
  const char* command = doc["command"];

  if (strcmp(deviceId, "esp32") != 0)
    return;

  if (strcmp(command, "OFF") == 0) {
    alertAcknowledged = true;
    turnOffAlert();
    if (alertActive) {
      alertActive = false;
      publishStatus();
    }
  }
}

void setup() {

  Serial.begin(115200);
  pinMode(BUZZER_PIN, OUTPUT);
  pinMode(LED_PIN, OUTPUT);
  servo.attach(SERVO_PIN);
  
  turnOffAlert();
  dht.begin();
  connectWiFi();
  mqtt.setServer(MQTT_SERVER, MQTT_PORT);
  mqtt.setCallback(onMessageReceived);
}

void loop() {

  if (WiFi.status() != WL_CONNECTED)
    connectWiFi();

  if (!mqtt.connected())
    connectMQTT();

  mqtt.loop();

  if (millis() - lastPublish < publishInterval)
    return;

  lastPublish = millis();

  float temperature = dht.readTemperature();
  float humidity = dht.readHumidity();

  if (isnan(temperature) || isnan(humidity))
    return;

  bool alert =
      temperature > TEMP_LIMIT ||
      humidity > HUM_LIMIT;

  publishTelemetry(temperature, humidity);

  if (alert && !alertAcknowledged) {
    digitalWrite(BUZZER_PIN, HIGH);
    digitalWrite(LED_PIN, HIGH);
    if (!alertActive) {
      alertActive = true;
      publishStatus();
    }
    publishAlert(temperature, humidity);
  } else if (!alert) {
    alertAcknowledged = false;
    turnOffAlert();
    if (alertActive) {
      alertActive = false;
      publishStatus();
    }
  }

  Serial.println("-------------------------");
  Serial.printf("Temperature: %.2f °C", temperature);
  Serial.println();
  Serial.printf("Humidity: %.2f %%", humidity);
  Serial.println();
  Serial.printf("Alert: %s", alert ? "YES" : "NO");
  Serial.println();
}