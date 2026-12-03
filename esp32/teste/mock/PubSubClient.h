// PubSubClient.h falso: guarda o que foi publicado e entrega mensagens que o
// teste coloca na fila, dentro de loop(), como o cliente real faz.
#pragma once

#include <string>
#include <vector>

#include "WiFi.h"

typedef void (*MqttCallback)(char *, uint8_t *, unsigned int);

struct MensagemMock {
  std::string topico;
  std::string payload;
};

class PubSubClient {
 public:
  explicit PubSubClient(WiFiClient &) {}

  void setServer(const char *, int) {}
  void setCallback(MqttCallback cb) { callback_ = cb; }

  bool connect(const char *) {
    tentativas++;
    conectado_ = aceitar_conexao;
    return conectado_;
  }
  bool connected() { return conectado_; }
  int state() { return conectado_ ? 0 : -2; }
  bool subscribe(const char *topico) { assinados.push_back(topico); return true; }

  bool publish(const char *topico, const char *payload) {
    publicadas.push_back({topico, payload});
    return true;
  }

  bool loop() {
    std::vector<MensagemMock> fila;
    fila.swap(fila_);
    for (auto &m : fila) {
      std::vector<char> topico(m.topico.begin(), m.topico.end());
      topico.push_back('\0');
      std::vector<uint8_t> payload(m.payload.begin(), m.payload.end());
      callback_(topico.data(), payload.data(), (unsigned int)payload.size());
    }
    return conectado_;
  }

  // --- uso do teste ---
  void enfileirar(const std::string &topico, const std::string &payload) {
    fila_.push_back({topico, payload});
  }
  void derrubar() { conectado_ = false; }

  bool aceitar_conexao = true;
  int tentativas = 0;
  std::vector<std::string> assinados;
  std::vector<MensagemMock> publicadas;

 private:
  MqttCallback callback_ = nullptr;
  bool conectado_ = false;
  std::vector<MensagemMock> fila_;
};
