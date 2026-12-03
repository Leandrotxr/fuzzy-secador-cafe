/*
 * secador_fuzzy.ino — Controlador fuzzy PD do secador de café no ESP32 (Seção 4.8.1)
 *
 * Mesmo controlador do python/fuzzy.py (Mamdani, 5 termos, 25 regras, min/max,
 * centroide de 0 a 100 % em passos de 0,1 %) e mesma planta do python/planta.py:
 *
 *     T[k] = a·T[k-1] + b·u[k] + (1 - a)·Tamb,   a = 0,90, b = 0,03, Tamb = 25 °C
 *
 * Uma função por etapa: lerSensor(), fuzzificar(), inferir(), defuzzificar(),
 * atuar() e publicar(). Período de 1 s com millis(), sem delay() no loop.
 *
 * MQTT (broker.hivemq.com:1883), mesmo contrato do controlador_mqtt.py:
 *     c213/secador-cafe/telemetria   publica JSON {"k","pv","sp","e","de","u"}
 *     c213/secador-cafe/setpoint     assina  novo SP (aceito entre 20 e 55 °C)
 *     c213/secador-cafe/perturbacao  assina  degrau somado à temperatura (ex.: -3)
 *
 * O LED no pino 18 mostra a potência u (PWM de 8 bits).
 */

#include <WiFi.h>
#include <PubSubClient.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

// ---------------------------------------------------------------------------
// Configuração
// ---------------------------------------------------------------------------
const char *WIFI_SSID = "Wokwi-GUEST";
const char *WIFI_SENHA = "";
const char *BROKER = "broker.hivemq.com";
const int BROKER_PORTA = 1883;
const char *TOPICO_TELEMETRIA = "c213/secador-cafe/telemetria";
const char *TOPICO_SETPOINT = "c213/secador-cafe/setpoint";
const char *TOPICO_PERTURBACAO = "c213/secador-cafe/perturbacao";

const unsigned long PERIODO_MS = 1000;        // Ts = 1 s
const unsigned long RECONEXAO_MS = 5000;      // nova tentativa de MQTT a cada 5 s

const int PINO_LED = 18;
const int PWM_CANAL = 0;                      // só usado no core 2.x
const int PWM_FREQ = 5000;
const int PWM_BITS = 8;                       // duty de 0 a 255

// ---------------------------------------------------------------------------
// Planta (mesmos números do planta.py)
// ---------------------------------------------------------------------------
const float PLANTA_A = 0.90f;
const float T_AMB = 25.0f;
const float SP_MEDIO = 40.0f;
const float U_MEDIO = 50.0f;
const float PLANTA_B = (1.0f - PLANTA_A) * (SP_MEDIO - T_AMB) / U_MEDIO;   // 0,03

const float SP_MIN = 20.0f;                   // faixa física aceita para o SP
const float SP_MAX = 55.0f;

// ---------------------------------------------------------------------------
// Projeto fuzzy (mesmos pontos do fuzzy.py)
// ---------------------------------------------------------------------------
const float E_MIN = -25.0f, E_MAX = 25.0f;    // universo do erro (°C)
const float DE_MIN = -3.0f, DE_MAX = 3.0f;    // universo de Δe (°C/passo)
const float U_MIN = 0.0f, U_MAX = 100.0f;     // universo da saída (%)

const int N_TERMOS = 5;
const int N_PONTOS_U = 1001;                  // 0; 0,1; ...; 100 %
const float PASSO_U = 0.1f;

// Termos das entradas: índices 0 a 4 na ordem MN, PN, ZE, PP, MP.
// Termos da saída: nomes de uma letra (A, B, M) colidem facilmente com
// macros de bibliotecas, por isso o prefixo U_.
enum TermoSaida { U_MB = 0, U_B, U_M, U_A, U_MA };

// Função de pertinência: 3 pontos = triângulo, 4 pontos = trapézio
struct Termo {
  float p[4];
  int n;
};

const Termo TERMOS_E[N_TERMOS] = {
  {{-25, -25, -4, -2}, 4},  // MN
  {{-4, -2, 0, 0}, 3},      // PN
  {{-1, 0, 1, 0}, 3},       // ZE (tolerância de ±1 °C)
  {{0, 2, 4, 0}, 3},        // PP
  {{2, 4, 25, 25}, 4},      // MP
};

const Termo TERMOS_DE[N_TERMOS] = {
  {{-3, -3, -2, -1}, 4},    // MN
  {{-2, -1, 0, 0}, 3},      // PN
  {{-1, 0, 1, 0}, 3},       // ZE
  {{0, 1, 2, 0}, 3},        // PP
  {{1, 2, 3, 3}, 4},        // MP
};

const Termo TERMOS_U[N_TERMOS] = {
  {{0, 0, 10, 25}, 4},      // MB
  {{10, 30, 50, 0}, 3},     // B
  {{30, 50, 70, 0}, 3},     // M
  {{50, 70, 90, 0}, 3},     // A
  {{75, 90, 100, 100}, 4},  // MA
};

// REGRAS[termo de Δe][termo do erro] = termo da saída (Tabela de regras do relatório)
const unsigned char REGRAS[N_TERMOS][N_TERMOS] = {
  //  erro:  MN     PN     ZE    PP    MP
  {U_MA, U_MA, U_A, U_M, U_M},     // Δe MN (caindo rápido)
  {U_MA, U_A, U_M, U_M, U_B},      // Δe PN (caindo devagar)
  {U_MA, U_A, U_M, U_B, U_MB},     // Δe ZE (estável)
  {U_A, U_M, U_M, U_B, U_MB},      // Δe PP (subindo devagar)
  {U_M, U_M, U_B, U_MB, U_MB},     // Δe MP (subindo rápido)
};

// Curvas da saída calculadas uma vez no setup() (5 x 1001 floats = 20 kB)
float curvasU[N_TERMOS][N_PONTOS_U];

// ---------------------------------------------------------------------------
// Estado da malha
// ---------------------------------------------------------------------------
WiFiClient wifiCliente;
PubSubClient mqtt(wifiCliente);

float temperatura = T_AMB;        // estado da planta simulada (°C)
float setpoint = 35.0f;           // SP1 até chegar outro pelo MQTT
float eAnterior = T_AMB - 35.0f;  // e[k-1], recalculado a cada troca de SP
float uAnterior = 0.0f;           // saída anterior (usada se nenhuma regra disparar)
unsigned long k = 0;              // número do passo
unsigned long ultimoPasso = 0;
unsigned long ultimaTentativa = 0;

// ---------------------------------------------------------------------------
// Funções de pertinência (iguais ao trimf/trapmf do fuzzy.py)
// ---------------------------------------------------------------------------
float limitar(float x, float minimo, float maximo) {
  return x < minimo ? minimo : (x > maximo ? maximo : x);
}

float trimf(float x, float a, float b, float c) {
  float subida = (b != a) ? (x - a) / (b - a) : (x >= b ? 1.0f : 0.0f);
  float descida = (c != b) ? (c - x) / (c - b) : (x <= b ? 1.0f : 0.0f);
  return limitar(fminf(subida, descida), 0.0f, 1.0f);
}

// Lado vertical (a == b ou c == d) vira degrau, como no trapmf do Python:
// é assim que os termos das pontas ficam abertos no limite do universo.
float trapmf(float x, float a, float b, float c, float d) {
  float subida = (b != a) ? (x - a) / (b - a) : (x >= a ? 1.0f : 0.0f);
  float descida = (d != c) ? (d - x) / (d - c) : (x <= d ? 1.0f : 0.0f);
  return limitar(fminf(fminf(subida, 1.0f), descida), 0.0f, 1.0f);
}

float pertinencia(float x, const Termo &t) {
  return t.n == 3 ? trimf(x, t.p[0], t.p[1], t.p[2])
                  : trapmf(x, t.p[0], t.p[1], t.p[2], t.p[3]);
}

void prepararCurvasSaida() {
  for (int t = 0; t < N_TERMOS; t++)
    for (int i = 0; i < N_PONTOS_U; i++)
      curvasU[t][i] = pertinencia(U_MIN + i * PASSO_U, TERMOS_U[t]);
}

// ---------------------------------------------------------------------------
// Etapas do controlador
// ---------------------------------------------------------------------------

// Leitura: na simulação, o "sensor" devolve o estado da planta.
// Com o DS18B20 real, aqui entraria sensors.getTempCByIndex(0).
float lerSensor() {
  return temperatura;
}

// Fuzzificação: graus de pertinência dos 5 termos de e e dos 5 de Δe.
// As entradas são limitadas ao universo antes (e = -30 conta como MN).
void fuzzificar(float e, float de, float muE[N_TERMOS], float muDe[N_TERMOS]) {
  e = limitar(e, E_MIN, E_MAX);
  de = limitar(de, DE_MIN, DE_MAX);
  for (int t = 0; t < N_TERMOS; t++) {
    muE[t] = pertinencia(e, TERMOS_E[t]);
    muDe[t] = pertinencia(de, TERMOS_DE[t]);
  }
}

// Inferência Mamdani: força de cada regra = min(μe, μΔe); a altura de corte
// de cada termo de saída é o max das forças das regras que levam a ele.
void inferir(const float muE[N_TERMOS], const float muDe[N_TERMOS], float corte[N_TERMOS]) {
  for (int t = 0; t < N_TERMOS; t++) corte[t] = 0.0f;
  for (int iDe = 0; iDe < N_TERMOS; iDe++) {
    for (int iE = 0; iE < N_TERMOS; iE++) {
      float forca = fminf(muE[iE], muDe[iDe]);
      int saida = REGRAS[iDe][iE];
      if (forca > corte[saida]) corte[saida] = forca;
    }
  }
}

// Defuzzificação pelo centroide: agrega com max as curvas cortadas (min) e
// calcula u* = Σ μ(u)·u / Σ μ(u). Área zero -> mantém a saída anterior.
// A saída é saturada em 0–100 %.
float defuzzificar(const float corte[N_TERMOS], float uAnt) {
  float soma = 0.0f, somaPonderada = 0.0f;
  for (int i = 0; i < N_PONTOS_U; i++) {
    float mu = 0.0f;
    for (int t = 0; t < N_TERMOS; t++) {
      if (corte[t] > 0.0f) mu = fmaxf(mu, fminf(corte[t], curvasU[t][i]));
    }
    soma += mu;
    somaPonderada += mu * (U_MIN + i * PASSO_U);
  }
  float u = (soma == 0.0f) ? uAnt : somaPonderada / soma;
  return limitar(u, U_MIN, U_MAX);
}

// Atuação: PWM no LED (brilho = potência) e um passo da planta simulada.
// Na planta real, o mesmo PWM iria para o relé de estado sólido.
void atuar(float u) {
  int duty = (int)lroundf(u * 255.0f / 100.0f);
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcWrite(PINO_LED, duty);      // core 3.x: endereça pelo pino
#else
  ledcWrite(PWM_CANAL, duty);     // core 2.x: endereça pelo canal
#endif
  temperatura = PLANTA_A * temperatura + PLANTA_B * u + (1.0f - PLANTA_A) * T_AMB;
}

// Publicação da telemetria, no mesmo formato do controlador_mqtt.py.
bool publicar(unsigned long passo, float pv, float sp, float e, float de, float u) {
  char json[128];
  snprintf(json, sizeof(json),
           "{\"k\":%lu,\"pv\":%.2f,\"sp\":%.2f,\"e\":%.2f,\"de\":%.3f,\"u\":%.2f}",
           passo, pv, sp, e, de, u);
  Serial.println(json);
  if (!mqtt.connected()) return false;
  return mqtt.publish(TOPICO_TELEMETRIA, json);
}

// ---------------------------------------------------------------------------
// MQTT
// ---------------------------------------------------------------------------

// Converte o payload em número. Devolve false se não for um número válido.
bool lerNumero(const unsigned char *payload, unsigned int tamanho, float *valor) {
  char texto[32];
  if (tamanho == 0 || tamanho >= sizeof(texto)) return false;
  memcpy(texto, payload, tamanho);
  texto[tamanho] = '\0';
  char *fim;
  float v = strtof(texto, &fim);
  if (fim == texto) return false;                       // não começou com número
  while (*fim == ' ' || *fim == '\t' || *fim == '\r' || *fim == '\n') fim++;
  if (*fim != '\0' || !isfinite(v)) return false;       // sobrou texto, nan ou inf
  *valor = v;
  return true;
}

void aoReceber(char *topico, unsigned char *payload, unsigned int tamanho) {
  float valor;
  if (!lerNumero(payload, tamanho, &valor)) {
    Serial.printf("Ignorado payload inválido em %s\n", topico);
    return;
  }
  if (strcmp(topico, TOPICO_SETPOINT) == 0) {
    if (valor < SP_MIN || valor > SP_MAX) {
      Serial.printf("SP %.1f fora da faixa 20-55 °C, ignorado\n", valor);
      return;
    }
    setpoint = valor;
    // Recalcula e[k-1] com o SP novo; senão Δe = ΔSP num só passo e o fuzzy
    // veria uma variação que a temperatura não teve (igual ao Python).
    eAnterior = temperatura - setpoint;
    Serial.printf("-> novo set point: %.1f °C\n", setpoint);
  } else if (strcmp(topico, TOPICO_PERTURBACAO) == 0) {
    temperatura += valor;
    Serial.printf("-> perturbação: %+.1f °C\n", valor);
  }
}

// Uma tentativa de conexão (sem laço de espera).
bool conectarMqtt() {
  if (WiFi.status() != WL_CONNECTED) return false;
  char id[40];
  snprintf(id, sizeof(id), "secador-cafe-esp32-%08lx", (unsigned long)esp_random());
  if (!mqtt.connect(id)) {
    Serial.printf("MQTT: falhou (estado %d), nova tentativa em 5 s\n", mqtt.state());
    return false;
  }
  mqtt.subscribe(TOPICO_SETPOINT);
  mqtt.subscribe(TOPICO_PERTURBACAO);
  Serial.println("MQTT conectado, assinando setpoint e perturbacao");
  return true;
}

// Reconecta a cada 5 s sem travar o controle: o loop segue rodando entre as tentativas.
void manterMqtt() {
  if (mqtt.connected()) {
    mqtt.loop();
    return;
  }
  unsigned long agora = millis();
  if (agora - ultimaTentativa >= RECONEXAO_MS) {
    ultimaTentativa = agora;
    conectarMqtt();
  }
}

// ---------------------------------------------------------------------------
// Laço de controle
// ---------------------------------------------------------------------------
void passoControle() {
  float pv = lerSensor();
  float e = pv - setpoint;              // erro
  float de = e - eAnterior;             // variação do erro

  float muE[N_TERMOS], muDe[N_TERMOS], corte[N_TERMOS];
  fuzzificar(e, de, muE, muDe);
  inferir(muE, muDe, corte);
  float u = defuzzificar(corte, uAnterior);

  atuar(u);
  publicar(k, pv, setpoint, e, de, u);

  eAnterior = e;
  uAnterior = u;
  k++;
}

void setup() {
  Serial.begin(115200);
  prepararCurvasSaida();

#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttach(PINO_LED, PWM_FREQ, PWM_BITS);
#else
  ledcSetup(PWM_CANAL, PWM_FREQ, PWM_BITS);
  ledcAttachPin(PINO_LED, PWM_CANAL);
#endif

  Serial.print("Conectando ao Wi-Fi");
  WiFi.begin(WIFI_SSID, WIFI_SENHA, 6);   // canal 6 conecta mais rápido no Wokwi
  unsigned long inicio = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - inicio < 10000) {
    delay(250);
    Serial.print(".");
  }
  Serial.println(WiFi.status() == WL_CONNECTED ? " ok" : " sem Wi-Fi (o controle roda assim mesmo)");

  mqtt.setServer(BROKER, BROKER_PORTA);
  mqtt.setCallback(aoReceber);
  conectarMqtt();                         // primeira tentativa já no setup
  ultimaTentativa = millis();

  eAnterior = temperatura - setpoint;
  ultimoPasso = millis();
}

void loop() {
  manterMqtt();                           // recebe SP/perturbação ou reconecta
  if (millis() - ultimoPasso >= PERIODO_MS) {
    ultimoPasso += PERIODO_MS;            // período fixo, sem acumular atraso
    passoControle();
  }
}
