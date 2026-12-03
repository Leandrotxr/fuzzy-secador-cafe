// Arduino.h falso: só o necessário para compilar secador_fuzzy.ino no PC.
#pragma once

#include <cstdarg>
#include <cstdint>
#include <cstdio>
#include <cstring>

#ifndef ESP_ARDUINO_VERSION_MAJOR
#define ESP_ARDUINO_VERSION_MAJOR 3   // compile com -DESP_ARDUINO_VERSION_MAJOR=2 para testar o core 2.x
#endif

typedef uint8_t byte;

// Relógio controlado pelo teste
extern unsigned long mock_millis;
inline unsigned long millis() { return mock_millis; }
inline void delay(unsigned long ms) { mock_millis += ms; }
inline uint32_t esp_random() { return 0x1234abcdu; }

// PWM: guarda o último duty escrito para o teste conferir
extern int mock_ultimo_duty;
#if ESP_ARDUINO_VERSION_MAJOR >= 3
inline bool ledcAttach(int, int, int) { return true; }
inline bool ledcWrite(int, int duty) { mock_ultimo_duty = duty; return true; }
#else
inline double ledcSetup(int, double freq, int) { return freq; }
inline void ledcAttachPin(int, int) {}
inline void ledcWrite(int, int duty) { mock_ultimo_duty = duty; }
#endif

// Serial: descarta a saída, a menos que mock_serial_verboso = true
extern bool mock_serial_verboso;
struct MockSerial {
  void begin(unsigned long) {}
  void print(const char *s) { if (mock_serial_verboso) fputs(s, stdout); }
  void println(const char *s = "") { if (mock_serial_verboso) { fputs(s, stdout); fputc('\n', stdout); } }
  int printf(const char *fmt, ...) {
    if (!mock_serial_verboso) return 0;
    va_list args;
    va_start(args, fmt);
    int n = vprintf(fmt, args);
    va_end(args);
    return n;
  }
};
extern MockSerial Serial;
