#include <ESP8266WiFi.h>
#include <espnow.h>
#include <Adafruit_NeoPixel.h>
#include <DHT.h>

#define TAG_ID 1  // change per tag

#define GAS_PIN A0
#define BUZZER D1
#define RGB_PIN D5

#define DHTPIN D4
#define DHTTYPE DHT11

#define LED_COUNT 16
#define ARC_SIZE 8
#define GAS_THRESHOLD 600

Adafruit_NeoPixel rgb(LED_COUNT, RGB_PIN, NEO_GRB + NEO_KHZ800);
DHT dht(DHTPIN, DHTTYPE);

uint8_t centralNode[] = {0x3C,0x8A,0x1F,0x81,0xAD,0x64};

typedef struct message {
  int tagID;
  int alertLevel;
  int gasValue;
  float temperature;
} message;

message incomingMsg, outgoingMsg;

unsigned long lastSend = 0;
unsigned long lastMove = 0;
unsigned long lastReceiveTime = 0;

bool localAlert = false;
int triggeredTagID = 0;

int arcStart = 0;

// ---------- OPTIMIZED LED ----------
void rotateArc(int r,int g,int b)
{
  if(millis() - lastMove > 150)   // slower = stable
  {
    int prev = (arcStart - 1 + LED_COUNT) % LED_COUNT;
    rgb.setPixelColor(prev, 0);

    int led = (arcStart + ARC_SIZE) % LED_COUNT;
    rgb.setPixelColor(led, rgb.Color(r,g,b));

    rgb.show();

    arcStart = (arcStart + 1) % LED_COUNT;
    lastMove = millis();
  }
}

// ---------- RECEIVE ----------
void OnDataRecv(uint8_t * mac,uint8_t *incomingData,uint8_t len)
{
  memcpy(&incomingMsg, incomingData, sizeof(incomingMsg));

  lastReceiveTime = millis();

  if(incomingMsg.alertLevel == 0)
    triggeredTagID = 0;
  else
    triggeredTagID = incomingMsg.tagID;
}

// ---------- SEND ----------
void sendData(int level)
{
  outgoingMsg.tagID = TAG_ID;
  outgoingMsg.alertLevel = level;
  outgoingMsg.gasValue = analogRead(GAS_PIN);
  outgoingMsg.temperature = dht.readTemperature();

  esp_now_send(centralNode,(uint8_t*)&outgoingMsg,sizeof(outgoingMsg));
}

// ---------- SETUP ----------
void setup()
{
  Serial.begin(115200);

  pinMode(BUZZER, OUTPUT);

  rgb.begin();
  rgb.show();

  dht.begin();

  WiFi.mode(WIFI_STA);
  WiFi.disconnect();

  if(esp_now_init()!=0){
    Serial.println("ESP-NOW Failed");
    return;
  }

  esp_now_set_self_role(ESP_NOW_ROLE_COMBO);
  esp_now_register_recv_cb(OnDataRecv);
  esp_now_add_peer(centralNode,ESP_NOW_ROLE_COMBO,0,NULL,0);

  Serial.println("Tag Ready");
}

// ---------- LOOP ----------
void loop()
{
  int gasValue = analogRead(GAS_PIN);
  localAlert = (gasValue > GAS_THRESHOLD);

  // 🔴 SELF ALERT
  if(localAlert)
  {
    rotateArc(255,0,0);
    digitalWrite(BUZZER,HIGH);

    if(millis() - lastSend > 3000) {
      sendData(1);
      lastSend = millis();
    }
  }

  // 🟠 OTHER ALERT
  else if(triggeredTagID != 0 && triggeredTagID != TAG_ID)
  {
    rotateArc(255,255,0);
    digitalWrite(BUZZER,LOW);
  }

  // 🟢 SAFE
  else
  {
    rotateArc(0,255,0);
    digitalWrite(BUZZER,LOW);

    if(millis() - lastSend > 4000) {
      sendData(0);
      lastSend = millis();
    }
  }

  // ⭐ FAILSAFE RESET
  if(millis() - lastReceiveTime > 3000)
  {
    triggeredTagID = 0;
  }

  yield();  // ⭐ critical for ESP8266 WiFi stability
}