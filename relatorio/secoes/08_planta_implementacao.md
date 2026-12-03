# 8. Modelagem e Implementação da Planta (Seções 4.8 e 4.8.1)

## 8.1 Modelo

A planta é o modelo térmico de primeira ordem do material de calibração:

$$T[k] = a\,T[k-1] + b\,u[k] + (1-a)\,T_{amb}$$

Com u fixo, a temperatura de regime é

$$T_\infty = T_{amb} + \frac{b\,u}{1-a}$$

O significado físico de cada termo está na Seção 11.

## 8.2 Calibração pelo setpoint médio

1. Setpoint médio: SPméd = 40 °C.
2. Potência desejada nesse ponto: uméd = 50 %, que é o centro da saída do fuzzy.
3. Inércia: a = 0,90.
4. Ganho:

$$b = \frac{(1-a)\,(SP_{med} - T_{amb})}{u_{med}} = \frac{0{,}10 \cdot 15}{50} = 0{,}03$$

Para conferir, a potência que mantém a planta em cada set point é

$$u = \frac{(SP - T_{amb})\,(1-a)}{b}$$

A Tabela \ref{tab:calibracao} mostra essa conta para os três SPs (saída de `python planta.py`).

Table: Verificação da calibração \label{tab:calibracao}

| Set point | Valor | u em regime | Satura? |
| --- | --- | --- | --- |
| SP1 | 35 °C | 33,3 % | não |
| SP2 | 40 °C | 50,0 % | não |
| SP3 | 45 °C | 66,7 % | não |
| u = 100 % | — | T∞ = 55 °C (acima de SP3) | — |
| u = 0 % | — | T∞ = 25 °C (abaixo de SP1) | — |

Os três set points ficam bem longe da saturação, e a planta consegue tanto ultrapassar SP3 quanto ficar abaixo de SP1. Há autoridade de controle nos dois sentidos.

A Figura \ref{fig:malha-aberta} mostra a planta em malha aberta com u fixo em 33, 50 e 67 %: ela estabiliza em 35, 40 e 45 °C, o que confirma a calibração.

\begin{figure}[H]
\centering
\includegraphics[width=0.8\textwidth]{figuras/planta_malha_aberta.png}
\caption{Planta em malha aberta com u fixo em 33, 50 e 67 \%.}
\label{fig:malha-aberta}
\end{figure}

## 8.3 Arquitetura do código

A Tabela \ref{tab:arquivos} lista os arquivos do repositório.

Table: Arquivos do código \label{tab:arquivos}

| Arquivo | Função |
| ------------------------------------ | ------------------------------------------------- |
| `python/planta.py` | classe `Planta` (método `passo(u)`), calibração e ensaio em malha aberta |
| `python/fuzzy.py` | `trimf`, `trapmf`, `fuzzificar`, `inferir`, `defuzzificar`, `controlar` |
| `python/graficos_pertinencia.py` | figuras das funções de pertinência |
| `python/diagrama_blocos.py` | figura do diagrama de blocos da malha (Figura \ref{fig:blocos}) |
| `python/simulacao.py` | malha fechada offline; gera `dados/sp1.csv`, `sp2.csv`, `sp3.csv` e `perturbacao.csv` |
| `python/controlador_mqtt.py` | laço em tempo real com MQTT |
| `python/analise.py` | métricas (tr, ts, Mp, ess), malha aberta com perturbação e gráficos |
| `esp32/secador_fuzzy/` | versão em C++ para o ESP32 (Seção 8.5) |
| `esp32/teste/` | teste do sketch no PC, comparado com o Python |

No `controlador_mqtt.py`, cada etapa do laço é uma função da classe `Controlador`:

- `ler_sensor()`: devolve a temperatura atual. Na simulação, o sensor é o próprio estado da planta.
- `controlar(e, de)`: chama `fuzzificar` -> `inferir` -> `defuzzificar` (com a saída anterior, para o caso de nenhuma regra disparar) e satura em 0–100 %.
- `atuar(u)`: dá um passo da planta com a potência u. Na planta real, seria o PWM no relé.
- `publicar(cliente, topico, amostra)`: publica a telemetria em JSON.

O método `passo()` lê o sensor, calcula e = PV − SP e Δe = e − e[k−1], chama `controlar` e `atuar` e devolve a amostra. O laço principal publica essa amostra com `ctrl.publicar(...)`. O período é mantido com `time.monotonic()`, sem acumular atraso, que é o equivalente do `millis()` no ESP32. As mensagens MQTT chegam em outra thread, então a troca de SP e a perturbação passam por um lock. A publicação fica fora do lock, para a rede não atrasar o recebimento de comandos.

## 8.4 Comunicação MQTT

Broker: `broker.hivemq.com:1883`. A Tabela \ref{tab:topicos} mostra os tópicos, que são os mesmos no Python, no ESP32 e no Node-RED.

Table: Tópicos MQTT \label{tab:topicos}

| Tópico | Publicado por | Conteúdo |
| ----------------------------------- | ------------- | ------------------------------------------- |
| `c213/secador-cafe/telemetria` | controlador | JSON `{"k", "pv", "sp", "e", "de", "u"}` a cada passo |
| `c213/secador-cafe/setpoint` | dashboard | valor do SP ativo, ex.: `45` (aceito só entre 20 e 55 °C) |
| `c213/secador-cafe/perturbacao` | dashboard | degrau de temperatura, ex.: `-3` (porta aberta) |

A malha fecha dentro do controlador. O dashboard só lê a telemetria e envia comandos, então o controle continua mesmo se o Node-RED cair.

## 8.5 Implementação no ESP32

O mesmo controlador foi escrito em C++ para o ESP32 (`esp32/secador_fuzzy/secador_fuzzy.ino`), para rodar no simulador Wokwi. A planta continua simulada, agora dentro do próprio ESP32, e um LED no pino 18 mostra a potência pelo brilho (PWM de 8 bits). O ESP32 conecta na rede `Wokwi-GUEST` e no mesmo broker e tópicos do Python, então o dashboard funciona com qualquer um dos dois. A Tabela \ref{tab:funcoes-esp32} mostra uma função para cada etapa pedida no enunciado.

Table: Funções do sketch do ESP32 \label{tab:funcoes-esp32}

| Função | O que faz |
| ------------- | ------------------------------------------------------------ |
| `lerSensor()` | devolve a temperatura; na simulação, o estado da planta |
| `fuzzificar()` | limita e a ±25 °C e Δe a ±3 °C/passo e calcula a pertinência dos 5 termos de cada entrada |
| `inferir()` | força de cada regra = min(μe, μΔe); a altura de corte de cada termo de saída é o max das forças das regras que levam a ele |
| `defuzzificar()` | agrega as curvas cortadas com max e calcula o centroide em 1001 pontos (0 a 100 % de 0,1 em 0,1); área zero mantém o u anterior; satura em 0–100 % |
| `atuar()` | escreve o PWM no LED e dá um passo da planta, T = a·T + b·u + (1 − a)·Tamb |
| `publicar()` | publica o JSON `{"k","pv","sp","e","de","u"}` na telemetria |

O período de 1 s é controlado com `millis()`, sem `delay()` no `loop()`. O callback do MQTT só aceita SP entre 20 e 55 °C e, ao trocar o SP, recalcula `eAnterior = temperatura − SP`, como no Python. A perturbação soma o valor recebido à temperatura, e payload que não é número é ignorado. O MQTT é conectado já no `setup()`; se cair, o sketch tenta de novo a cada 5 s, e o controle continua rodando nesse meio tempo. O PWM usa `ledcAttach` no core 3.x do ESP32 e `ledcSetup`/`ledcAttachPin` no core 2.x.

Para conferir o sketch sem a placa, ele foi compilado no PC com versões falsas das bibliotecas `Arduino.h`, `WiFi.h` e `PubSubClient.h` (`esp32/teste/`) e comparado com o Python. A Tabela \ref{tab:teste-esp32} mostra o resultado.

Table: Comparação entre o ESP32 (rodado no PC) e o Python \label{tab:teste-esp32}

| Teste | Diferença máxima |
| ------------------------------------------- | --------------- |
| Grade de 9801 pares (e, Δe), de −30 a +30 °C e −4 a +4 °C/passo | 0,00045 % em u |
| SP1, SP2 e SP3 (25 °C, 150 passos, SP enviado por MQTT) | 0,005 °C em PV |
| Perturbação de −3 °C em SP2 | 0,004 °C em PV |

A pequena diferença na grade vem de o ESP32 calcular em `float` (precisão simples) e o Python em `double`. Nos ensaios, a diferença é só o arredondamento da telemetria, que vai com 2 casas decimais. O teste também confere que SP fora da faixa e payload inválido são ignorados e que, sem broker, o controle segue a 1 passo por segundo enquanto o sketch tenta reconectar a cada 5 s.

O sketch também foi rodado no Wokwi com o `diagram.json` do repositório e a biblioteca PubSubClient: ele compila, conecta na rede `Wokwi-GUEST` e no HiveMQ, e a telemetria dos primeiros passos de SP1 (u = 90,74; 50,00; 64,63; 59,30 e 62,25 %) é a mesma do Python.
