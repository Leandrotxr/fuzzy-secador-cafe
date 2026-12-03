// WiFi.h falso: o Wi-Fi "conecta" na hora.
#pragma once

#include "Arduino.h"

#define WL_CONNECTED 3

struct MockWiFi {
  bool conectado = false;
  void begin(const char *, const char *, int = 0) { conectado = true; }
  int status() { return conectado ? WL_CONNECTED : 0; }
};
extern MockWiFi WiFi;

class WiFiClient {};
