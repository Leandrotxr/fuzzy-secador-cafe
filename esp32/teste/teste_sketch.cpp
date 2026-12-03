// teste_sketch.cpp — roda o secador_fuzzy.ino no PC, com Arduino/WiFi/MQTT falsos.
//
// Gera em <saida>/ (padrão: saida/):
//   grade.csv           u do fuzzy para uma grade de pares (e, Δe), u anterior = 0
//   sp1/2/3.jsonl       telemetria publicada nos ensaios dos 3 SPs (25 °C, 150 passos,
//                       SP enviado como mensagem MQTT antes do primeiro passo)
//   perturbacao.jsonl   parte de 40 °C em SP2 e recebe -3 °C no passo 30
// e confere o callback (faixa do SP, payload inválido) e a reconexão do MQTT.
// O comparar_com_python.py compara esses arquivos com o fuzzy.py e com dados/*.csv.
//
// Compilar (na pasta esp32/teste):
//   g++ -std=c++17 -O2 -Wall -Wextra -Imock -x c++ teste_sketch.cpp -o teste_sketch

#include <cmath>
#include <cstdio>
#include <filesystem>
#include <string>

#include "Arduino.h"
#include "WiFi.h"

unsigned long mock_millis = 0;
int mock_ultimo_duty = -1;
bool mock_serial_verboso = false;
MockSerial Serial;
MockWiFi WiFi;

#include "../secador_fuzzy/secador_fuzzy.ino"

static int falhas = 0;
#define CONFERIR(cond, msg)                                   \
  do {                                                        \
    if (cond) {                                               \
      printf("  ok    %s\n", msg);                            \
    } else {                                                  \
      printf("  FALHA %s (linha %d)\n", msg, __LINE__);       \
      falhas++;                                               \
    }                                                         \
  } while (0)

// Coloca o sketch no estado inicial e roda o setup()
static void reiniciar(float t0) {
  mock_millis = 0;
  temperatura = t0;
  setpoint = 35.0f;
  uAnterior = 0.0f;
  k = 0;
  mqtt.aceitar_conexao = true;
  mqtt.publicadas.clear();
  setup();
}

// Avança 1 s e chama o loop() uma vez: entrega as mensagens da fila e dá um passo
static void umPasso() {
  mock_millis += PERIODO_MS;
  loop();
}

static void salvarTelemetria(const std::string &caminho) {
  FILE *f = fopen(caminho.c_str(), "w");
  for (auto &m : mqtt.publicadas)
    if (m.topico == TOPICO_TELEMETRIA) fprintf(f, "%s\n", m.payload.c_str());
  fclose(f);
}

static void testarGrade(const std::string &pasta) {
  FILE *f = fopen((pasta + "/grade.csv").c_str(), "w");
  fprintf(f, "e,de,u\n");
  int n = 0;
  for (int i = 0; i <= 120; i++) {          // e de -30 a +30 °C, passo 0,5
    float e = -30.0f + i * 0.5f;
    for (int j = 0; j <= 80; j++) {         // Δe de -4 a +4 °C/passo, passo 0,1
      float de = -4.0f + j * 0.1f;
      float muE[N_TERMOS], muDe[N_TERMOS], corte[N_TERMOS];
      fuzzificar(e, de, muE, muDe);
      inferir(muE, muDe, corte);
      float u = defuzzificar(corte, 0.0f);
      fprintf(f, "%.9g,%.9g,%.9g\n", e, de, u);
      n++;
    }
  }
  fclose(f);
  printf("Grade: %d pares (e, Δe) -> %s/grade.csv\n", n, pasta.c_str());
}

static void ensaioSetpoint(const std::string &pasta, int indice, const char *sp) {
  reiniciar(T_AMB);
  mqtt.enfileirar(TOPICO_SETPOINT, sp);     // SP chega pelo MQTT antes do passo 0
  for (int i = 0; i < 150; i++) umPasso();
  std::string caminho = pasta + "/sp" + std::to_string(indice) + ".jsonl";
  salvarTelemetria(caminho);
  printf("SP%d = %s °C: PV final = %.2f °C, u final = %.2f %% -> %s\n",
         indice, sp, temperatura, uAnterior, caminho.c_str());
}

static void ensaioPerturbacao(const std::string &pasta) {
  reiniciar(40.0f);
  mqtt.enfileirar(TOPICO_SETPOINT, "40");
  for (int i = 0; i < 120; i++) {
    if (i == 30) mqtt.enfileirar(TOPICO_PERTURBACAO, "-3");   // porta aberta
    umPasso();
  }
  salvarTelemetria(pasta + "/perturbacao.jsonl");
  printf("Perturbação de -3 °C em k = 30 -> %s/perturbacao.jsonl\n", pasta.c_str());
}

static void testarCallback() {
  printf("Callback MQTT:\n");
  reiniciar(T_AMB);
  umPasso();

  mqtt.enfileirar(TOPICO_SETPOINT, "abc");
  umPasso();
  CONFERIR(setpoint == 35.0f, "payload não numérico é ignorado");

  mqtt.enfileirar(TOPICO_SETPOINT, "60");
  mqtt.enfileirar(TOPICO_SETPOINT, "19.9");
  umPasso();
  CONFERIR(setpoint == 35.0f, "SP fora de 20-55 °C é ignorado");

  mqtt.enfileirar(TOPICO_SETPOINT, "nan");
  mqtt.enfileirar(TOPICO_PERTURBACAO, "inf");
  float antes = temperatura;
  mqtt.loop();
  CONFERIR(setpoint == 35.0f && temperatura == antes, "nan e inf são ignorados");

  mqtt.enfileirar(TOPICO_SETPOINT, " 45 ");
  mqtt.loop();
  CONFERIR(setpoint == 45.0f, "SP com espaços em volta é aceito");
  CONFERIR(eAnterior == temperatura - setpoint, "eAnterior recalculado na troca de SP");

  mqtt.enfileirar(TOPICO_SETPOINT, "55");
  mqtt.loop();
  CONFERIR(setpoint == 55.0f, "SP no limite (55 °C) é aceito");

  antes = temperatura;
  mqtt.enfileirar(TOPICO_PERTURBACAO, "-3");
  mqtt.loop();
  CONFERIR(std::fabs(temperatura - (antes - 3.0f)) < 1e-5f, "perturbação soma o valor à temperatura");

  umPasso();
  CONFERIR(mock_ultimo_duty == (int)lroundf(uAnterior * 255.0f / 100.0f), "duty do PWM = u em 8 bits");
}

static void testarReconexao() {
  printf("Reconexão MQTT:\n");
  reiniciar(T_AMB);
  CONFERIR(mqtt.tentativas >= 1 && mqtt.connected(), "conecta já no setup()");

  mqtt.derrubar();
  mqtt.aceitar_conexao = false;
  int tentativasAntes = mqtt.tentativas;
  unsigned long kAntes = k;
  for (int i = 0; i < 120; i++) {           // 12 s em voltas de 100 ms
    mock_millis += 100;
    loop();
  }
  int tentativas = mqtt.tentativas - tentativasAntes;
  CONFERIR(k - kAntes == 12, "controle segue a 1 passo/s sem MQTT");
  CONFERIR(tentativas == 2, "reconecta a cada 5 s (2 tentativas em 12 s)");

  mqtt.aceitar_conexao = true;
  for (int i = 0; i < 50; i++) {
    mock_millis += 100;
    loop();
  }
  CONFERIR(mqtt.connected(), "volta a conectar quando o broker aceita");
}

int main(int argc, char **argv) {
  std::string pasta = argc > 1 ? argv[1] : "saida";
  std::filesystem::create_directories(pasta);

  reiniciar(T_AMB);        // setup() prepara as curvas da saída usadas pela grade
  testarGrade(pasta);
  ensaioSetpoint(pasta, 1, "35");
  ensaioSetpoint(pasta, 2, "40");
  ensaioSetpoint(pasta, 3, "45");
  ensaioPerturbacao(pasta);
  testarCallback();
  testarReconexao();

  printf("\n%s (%d falha%s)\n", falhas ? "TESTE FALHOU" : "Teste do sketch OK",
         falhas, falhas == 1 ? "" : "s");
  return falhas ? 1 : 0;
}
