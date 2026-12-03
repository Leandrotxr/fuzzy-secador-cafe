# ESP32 – controlador fuzzy do secador de café

Versão embarcada (C++) do mesmo controlador do `python/fuzzy.py`, com a planta simulada dentro do ESP32 e comunicação MQTT. Atende a Seção 4.8.1 do enunciado: uma função para cada etapa (`lerSensor`, `fuzzificar`, `inferir`, `defuzzificar`, `atuar` e `publicar`).

```
esp32/
├── secador_fuzzy/
│   ├── secador_fuzzy.ino   # sketch
│   ├── diagram.json        # ESP32 DevKitC v4 + LED com resistor de 220 Ω no pino 18
│   └── libraries.txt       # PubSubClient
└── teste/                  # roda o sketch no PC e compara com o Python
```

## Como rodar no Wokwi

1. Abra https://wokwi.com e crie um projeto novo com **ESP32** (Arduino).
2. Copie o conteúdo de `secador_fuzzy.ino` para o `sketch.ino` do Wokwi.
3. Na aba `diagram.json`, cole o `diagram.json` desta pasta.
4. Clique em **Library Manager** (ou crie o arquivo `libraries.txt`) e adicione `PubSubClient`.
5. Clique em **Start**. O ESP32 conecta na rede `Wokwi-GUEST` (sem senha) e no `broker.hivemq.com:1883`.
6. O Serial Monitor mostra a telemetria de cada passo (1 s), e o brilho do LED acompanha a potência u.

Com o ESP32 rodando, o dashboard do Node-RED funciona do mesmo jeito que com o `controlador_mqtt.py`, porque os tópicos são os mesmos. **Rode só um dos dois de cada vez**, senão os dois publicam na mesma telemetria.

| Tópico | Sentido | Conteúdo |
| --- | --- | --- |
| `c213/secador-cafe/telemetria` | ESP32 publica | JSON `{"k","pv","sp","e","de","u"}` a cada passo |
| `c213/secador-cafe/setpoint` | ESP32 assina | novo SP, aceito só entre 20 e 55 °C |
| `c213/secador-cafe/perturbacao` | ESP32 assina | valor somado à temperatura (ex.: `-3`) |

Payload que não é número é ignorado. Ao trocar o SP, o sketch recalcula `eAnterior = temperatura − SP`, como no Python. Se o MQTT cair, o controle continua a cada 1 s e o sketch tenta reconectar a cada 5 s.

O PWM funciona nos cores 2.x e 3.x do ESP32 (`ledcAttach`/`ledcWrite(pino)` no 3.x, `ledcSetup`/`ledcAttachPin`/`ledcWrite(canal)` no 2.x).

## Teste no PC (sem placa)

A pasta `teste/` tem headers falsos de `Arduino.h`, `WiFi.h` e `PubSubClient.h` (em `teste/mock/`). O `teste_sketch.cpp` inclui o `.ino` e roda:

- uma grade de 9801 pares (e, Δe), de −30 a +30 °C e de −4 a +4 °C/passo;
- os ensaios dos 3 SPs (partindo de 25 °C, 150 passos, com o SP enviado como mensagem MQTT);
- a perturbação (partindo de 40 °C, −3 °C no passo 30);
- verificações do callback (faixa do SP, payload inválido) e da reconexão a cada 5 s.

Na pasta `esp32/teste`:

```bash
g++ -std=c++17 -O2 -Wall -Wextra -static -Imock -x c++ teste_sketch.cpp -o teste_sketch
./teste_sketch
python comparar_com_python.py
```

O `comparar_com_python.py` compara a grade com `fuzzy.controlar` e os ensaios com `dados/*.csv`. Resultado: diferença máxima de u de 0,00045 % na grade (o ESP32 calcula em `float`, o Python em `double`) e de no máximo 0,005 °C de PV nos ensaios (a telemetria vai com 2 casas decimais).
