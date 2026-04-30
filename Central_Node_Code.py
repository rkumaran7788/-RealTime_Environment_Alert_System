#include <WiFi.h>
#include <esp_now.h>
#include <string.h>


typedef struct message {
  int tagID;
  int alertLevel;
  int gasValue;
  float temperature;
} message;

message incomingMsg;
message outgoingMsg;

#define TAG_COUNT 2

bool tagAlert[3] = {false, false, false};

// 🔁 Replace with your actual MACs
uint8_t tag1MAC[] = {0x48, 0x3F, 0xDA, 0x3A, 0xB3, 0xC7};
uint8_t tag2MAC[] = {0xF4, 0xCF, 0xA2, 0x76, 0xAD, 0x6A};

unsigned long lastBroadcast = 0;
#define BROADCAST_INTERVAL 1000

void OnDataRecv(const uint8_t *mac, const uint8_t *incomingData, int len)
{
  memcpy(&incomingMsg, incomingData, sizeof(incomingMsg));

  if (incomingMsg.tagID < 3)
  {
    tagAlert[incomingMsg.tagID] = (incomingMsg.alec:\Users\VIKRAMLAKSHMAN\Documents\Arduino\esp8266 watch\esp8266\esp8266.inortLevel == 1);
  }

  // Debug print (only on alert)
  if (incomingMsg.alertLevel == 1)
  {
    Serial.print("Tag ");
    Serial.print(incomingMsg.tagID);
    Serial.print(" | Gas: ");
    Serial.print(incomingMsg.gasValue);
    Serial.print(" | Temp: ");
    Serial.println(incomingMsg.temperature);
  }
}

void sendWarning()
{
  int triggered = 0;

  for (int i = 1; i <= TAG_COUNT; i++)
  {
    if (tagAlert[i])
    {
      triggered = i;
      break;
    }
  }

  // Reset-safe logic
  if (triggered == 0)
  {
    outgoingMsg.tagID = 0;
    outgoingMsg.alertLevel = 0;
  }
  else
  {
    outgoingMsg.tagID = triggered;
    outgoingMsg.alertLevel = 1;
  }

  esp_now_send(tag1MAC, (uint8_t *)&outgoingMsg, sizeof(outgoingMsg));
  esp_now_send(tag2MAC, (uint8_t *)&outgoingMsg, sizeof(outgoingMsg));
}


void setup()
{
  Serial.begin(115200);
  delay(1000);

  Serial.println("ESP32 Central Ready");

  WiFi.mode(WIFI_STA);

  if (esp_now_init() != ESP_OK)
  {
    Serial.println("ESP-NOW Init Failed");
    return;
  }

  esp_now_register_recv_cb(OnDataRecv);

  esp_now_peer_info_t peerInfo = {};
  peerInfo.channel = 0;
  peerInfo.encrypt = false;

  // Add Tag 1
  memcpy(peerInfo.peer_addr, tag1MAC, 6);
  if (esp_now_add_peer(&peerInfo) != ESP_OK)
  {
    Serial.println("Failed to add Tag1");
  }

  // Add Tag 2
  memcpy(peerInfo.peer_addr, tag2MAC, 6);
  if (esp_now_add_peer(&peerInfo) != ESP_OK)
  {
    Serial.println("Failed to add Tag2");
  }
}


void loop()
{
  if (millis() - lastBroadcast > BROADCAST_INTERVAL)
  {
    sendWarning();
    lastBroadcast = millis();
  }
}