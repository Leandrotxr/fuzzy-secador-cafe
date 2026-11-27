# 8. Modelagem e Implementação da Planta (Seções 4.8 e 4.8.1)

## 8.1 Modelo

A planta é o modelo térmico de primeira ordem do material de calibração:

T[k] = a·T[k−1] + b·u[k] + (1 − a)·Tamb

Com u fixo, a temperatura de regime é T∞ = Tamb + b·u/(1 − a).

## 8.2 Calibração pelo setpoint médio

1. Setpoint médio: SPméd = 40 °C.
2. Potência desejada nesse ponto: uméd = 50 %, que é o centro da saída do fuzzy.
3. Inércia: a = 0,90.
4. Ganho: b = (1 − a)·(SPméd − Tamb)/uméd = 0,10 × 15 / 50 = **0,03**.

**Tabela 4 – Verificação da calibração** (saída de `python planta.py`)

| Set point | Valor | u em regime = (SP − Tamb)·(1 − a)/b | Satura? |
| --- | --- | --- | --- |
| SP1 | 35 °C | 33,3 % | não |
| SP2 | 40 °C | 50,0 % | não |
| SP3 | 45 °C | 66,7 % | não |
| u = 100 % | — | T∞ = 55 °C (acima de SP3) | — |
| u = 0 % | — | T∞ = 25 °C (abaixo de SP1) | — |

Os três set points ficam bem longe da saturação, e a planta consegue tanto ultrapassar SP3 quanto ficar abaixo de SP1. Há autoridade de controle nos dois sentidos.

A Figura `figuras/planta_malha_aberta.png` mostra a planta em malha aberta com u fixo em 33, 50 e 67 %: ela estabiliza em 35, 40 e 45 °C, o que confirma a calibração.

## 8.3 Arquitetura do código

| Arquivo | Função |
| --- | --- |
| `planta.py` | classe `Planta` (método `passo(u)`), calibração e ensaio em malha aberta |
| `fuzzy.py` | `trimf`, `trapmf`, `fuzzificar`, `inferir`, `defuzzificar`, `controlar` |
| `graficos_pertinencia.py` | figuras das funções de pertinência |
| `simulacao.py` | malha fechada offline, gera `dados/sp1.csv`, `sp2.csv`, `sp3.csv` e `perturbacao.csv` |
| `controlador_mqtt.py` | laço em tempo real com MQTT |
| `analise.py` | métricas (tr, ts, Mp, ess) e gráficos dos ensaios |

O laço do `controlador_mqtt.py` segue as etapas pedidas para o ESP32: leitura (`ler_sensor`), fuzzificação, inferência e defuzzificação (`controlar`), atuação (`atuar`) e publicação. O período é mantido com `time.monotonic()`, sem acumular atraso, que é o equivalente do `millis()` no ESP32. Mensagens MQTT chegam em outra thread, então a troca de SP e a perturbação passam por um lock.

## 8.4 Comunicação MQTT

Broker: `broker.hivemq.com:1883`.

| Tópico | Publicado por | Conteúdo |
| --- | --- | --- |
| `c213/grupoX/telemetria` | controlador | JSON `{"k", "pv", "sp", "e", "de", "u"}` a cada passo |
| `c213/grupoX/setpoint` | dashboard | valor do SP ativo, ex.: `45` (aceito só entre 20 e 55 °C) |
| `c213/grupoX/perturbacao` | dashboard | degrau de temperatura, ex.: `-3` (porta aberta) |

A malha fecha dentro do controlador. O dashboard só lê a telemetria e envia comandos, então o controle continua mesmo se o Node-RED cair.

# 11. Explicação da Planta (Seção 4.11)

- **a·T[k−1] (a = 0,90):** a inércia térmica do secador (ar, chapas e massa de grãos). A cada passo, a câmara guarda 90 % do estado anterior. Com Ts = 1 s, a = e^(−Ts/τ) dá **τ = −Ts/ln(a) ≈ 9,5 s**, e a acomodação em malha aberta fica em torno de 4τ ≈ 38 s.
- **b·u[k] (b = 0,03):** o calor injetado pela resistência: 0,03 °C por passo para cada 1 % de potência.
- **(1 − a)·Tamb:** a troca de calor com o ar externo, pela lei de resfriamento de Newton. Sem aquecimento, a temperatura cai exponencialmente até Tamb.
- **K = b/(1 − a) = 0,3 °C/%:** o ganho estático, que corresponde ao K da função de transferência K/(τs + 1) da aula 04. Cada 10 % de potência a mais sobe a temperatura de regime em 3 °C.
- **Perturbação:** a abertura da porta é simulada somando −3 °C ao estado da planta (`Planta.perturbar`), comandada pelo tópico `perturbacao`. Uma mudança no clima pode ser simulada alterando `t_amb`.
