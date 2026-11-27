# Guia do Trabalho Final C213 – Controle Fuzzy Embarcado

> Gerado com o Claude (Anthropic) em 27/11/2026 a partir do enunciado, do material de calibração e das aulas 01–12. Versão editável: https://claude.ai/artifact/5QfbsbjrtechFaT2afMk2C

2026-11-27 · Leandro Teixeira

## Visão geral

O trabalho (NPJ2) é um controlador fuzzy PD (entradas: erro e variação do erro) controlando uma planta simulada ou real, com MQTT e dashboard. Ele vale 60% da NP1 e da NP2 (NP = NPJ1×0,4 + NPJ2×0,6, segundo a aula 01), então é a maior nota do semestre.

Regras que valem para tudo: grupo de 3, uma aplicação diferente por grupo (o professor precisa aprovar), uso de IA permitido só se declarado no relatório, entrega pelo Teams e atraso descontado por dia. Em Python é proibido usar a biblioteca skfuzzy: o fuzzy tem que ser escrito do zero.

| Critério                 | Pontos | Onde está neste guia |
|--------------------------|--------|----------------------|
| Projeto fuzzy            | 20     | Prioridade 4         |
| ESP32 / Simulação        | 20     | Prioridade 5         |
| Modelagem do sistema     | 15     | Prioridade 3         |
| Dashboard                | 15     | Prioridade 6         |
| Aplicação escolhida      | 10     | Prioridade 1         |
| Resultados e análise     | 10     | Prioridade 7         |
| Relatório e apresentação | 10     | Prioridades 8 e 9    |

**Por que esta ordem:** o próprio enunciado manda começar pela planta, porque sem planta calibrada não dá para ajustar o fuzzy. O fuzzy vem antes do código porque é ele que você implementa. Dashboard e análise dependem do sistema rodando. O relatório deve ser escrito durante o trabalho, não só no fim.

**Caminho recomendado (menos risco):** primeiro faça tudo em Python (planta + fuzzy + MQTT), que é exatamente o que a aula 12 mostra com o notebook temperaturavarerrocont.ipynb e o Node-RED. Depois, se der tempo, porte o mesmo controlador para um ESP32 no Wokwi em C/C++. O Python é útil de qualquer forma: é com ele que você gera os gráficos das funções de pertinência e testa as regras.

**Ainda em aberto:** a data de entrega não aparece no PDF. Confira no Teams e preencha o cronograma no fim deste guia.

## Prioridade 1 — Grupo, aplicação e aprovação (10 pts, seção 4.1)

Feche o grupo e mande a aplicação para o professor aprovar hoje: cada grupo precisa de uma diferente, e quem pede primeiro escolhe primeiro.

1.  Forme o grupo de 3 e defina quem cuida de quê (sugestão: um na planta e análise, um no fuzzy e código, um no MQTT e dashboard). Todos precisam saber explicar tudo, porque a nota é do grupo.

2.  Evite as aplicações que o próprio professor usa como exemplo: temperatura da sala e umidade do solo (dashboards do material de calibração), irrigação e persianas (aula 09) e nível de reservatório (exercício da aula 10). Muitos grupos vão pedir essas.

3.  Escolha uma aplicação com um sensor, um atuador e uma perturbação claros. Opções que encaixam no modelo de primeira ordem do professor:

    - Secador de grãos de café: temperatura do ar de secagem, resistência elétrica, perda para o ar externo (a aula 06 cita secador de café).

    - Chocadeira (incubadora de ovos): temperatura interna, lâmpada ou resistência, abertura da tampa.

    - Aquário: temperatura da água, aquecedor, troca de calor com o ambiente.

    - Fermentador de cerveja: temperatura do mosto, cinta aquecedora, temperatura ambiente.

    - Iluminação com LED + LDR: é a opção de planta real citada no enunciado, se vocês quiserem hardware de verdade.

4.  Escreva um parágrafo para o professor: o processo, o sensor (ex.: DS18B20 ou termopar MAX6675), o atuador (resistência via relé de estado sólido com PWM), a perturbação e por que é um problema de controle.

5.  Guarde esse texto: ele vira a seção 4.1 do relatório. Para tirar os 10 pontos, explique por que malha aberta não resolve (a perturbação muda a temperatura e só a realimentação corrige, como na aula 02).

**Exemplo usado no resto deste guia:** secador de café. Troque pelos números da aplicação aprovada; o método é o mesmo.

### Texto da aplicação (para o professor e para a seção 4.1)

**Controle fuzzy da temperatura do ar de secagem em um secador mecânico de café.** No Sul de Minas, região do Inatel, a secagem é uma das etapas pós-colheita que mais pesam na qualidade da bebida. No secador, um ventilador força ar aquecido por uma resistência elétrica através da massa de grãos. A variável controlada é a temperatura do ar na entrada da câmara (faixa de 20 a 55 °C), medida por um sensor DS18B20. A variável manipulada é a potência da resistência (0 a 100%), acionada por um relé de estado sólido com PWM. As perturbações são a temperatura do ar externo (15 a 30 °C ao longo do dia), a abertura da porta para revolver ou carregar os grãos e a entrada de café úmido, que absorve calor.

A temperatura precisa ficar num valor definido. Um estudo da UFLA recomenda 35 °C para cafés naturais especiais e mostra que a 45 °C predominam danos térmicos ([Borém et al., 2018, Coffee Science](https://educapes.capes.gov.br/handle/capes/1138524?mode=full)). Temperaturas mais altas secam mais rápido, por isso o produtor escolhe o ponto pelo tipo de café. Os set points são SP1 = 35 °C (café especial, secagem lenta), SP2 = 40 °C (intermediário) e SP3 = 45 °C (limite superior, secagem mais rápida de café comum).

É um problema de controle porque a mesma potência fixa leva a temperaturas diferentes quando o clima muda ou a porta é aberta. Em malha aberta, ninguém percebe o desvio. Com realimentação, o sensor mede a temperatura, o controlador compara com o set point e corrige a potência, mantendo o ar na faixa que preserva a qualidade do café. O controlador será fuzzy PD, com o erro e a variação do erro como entradas, e a planta será simulada por um modelo térmico de primeira ordem.

## Prioridade 2 — Repositório GitHub

Crie o repositório no primeiro dia e faça commits pequenos ao longo do trabalho: o histórico mostra que o grupo inteiro trabalhou, e evita perder código.

1.  Um integrante cria o repositório (ex.: `c213-fuzzy-secador-cafe`) e adiciona os outros dois como colaboradores. Deixe-o público na entrega, ou adicione o professor.

2.  Crie esta estrutura de pastas:


    c213-fuzzy-secador-cafe/
    ├── README.md            # descrição, integrantes, como rodar, link do vídeo
    ├── relatorio/
    │   ├── relatorio.pdf
    │   └── figuras/         # pertinência, diagrama de blocos, respostas
    ├── python/
    │   ├── planta.py        # modelo discreto + calibração
    │   ├── fuzzy.py         # pertinência, inferência, centroide (sem skfuzzy)
    │   ├── controlador_mqtt.py  # laço de controle + publicação MQTT
    │   ├── graficos_pertinencia.py
    │   ├── analise.py       # sobressinal, acomodação, erro em regime
    │   └── requirements.txt # numpy, matplotlib, paho-mqtt
    ├── esp32/               # opcional: versão embarcada
    │   ├── secador_fuzzy/secador_fuzzy.ino
    │   └── diagram.json     # projeto do Wokwi
    ├── nodered/
    │   └── flows.json       # dashboard exportado
    └── dados/
        └── sp1.csv, sp2.csv, sp3.csv  # ensaios gravados

3.  No README, coloque desde o início: nome da aplicação, integrantes e matrículas, como instalar (`pip install -r requirements.txt`), como rodar, quais tópicos MQTT são usados e um espaço reservado para o link do vídeo.

4.  Adicione um `.gitignore` para Python (`__pycache__/`, `.venv/`, `.ipynb_checkpoints/`).

5.  Comente o código em português, explicando o porquê, não só o quê. O enunciado pede "código-fonte completo e comentado".

## Prioridade 3 — Estudo do sistema, set points e planta (15 pts, seções 4.2, 4.3, 4.8 e 4.11)

Use o modelo de primeira ordem do material de calibração e calcule b pelo setpoint médio: no exemplo do secador isso dá a = 0,90 e b = 0,03, com o atuador entre 33% e 67% nos três set points.

### 3.1 Tabela de variáveis (entregável da 4.2)

| Variável                                | Papel            | Faixa                | Unidade |
|-----------------------------------------|------------------|----------------------|---------|
| Temperatura do ar de secagem            | Controlada (PV)  | 20 a 55              | °C      |
| Potência da resistência                 | Manipulada (u)   | 0 a 100              | %       |
| Temperatura externa (Tamb)              | Perturbação      | 15 a 30 (nominal 25) | °C      |
| Abertura da porta / carga de grão úmido | Perturbação      | queda de 3 a 5 °C    | °C      |
| Erro e = PV − SP                        | Entrada do fuzzy | −25 a +25            | °C      |
| Variação do erro Δe                     | Entrada do fuzzy | −3 a +3 por passo    | °C      |

O diagrama de blocos da malha é: SP → somador (e = PV − SP) → controlador fuzzy → atuador (resistência) → processo (secador) → PV, com o sensor fechando a realimentação e a perturbação entrando no processo. Desenhe-o no draw.io ou no PowerPoint com esses nomes, igual à aula 02.

### 3.2 Set points (4.3)

Escolha três valores baixo, médio e alto da faixa. Exemplo: SP1 = 35 °C, SP2 = 40 °C, SP3 = 45 °C, justificados no texto da Prioridade 1 (35 °C para café especial, 45 °C como limite antes do dano térmico).

### 3.3 Modelo da planta (4.8)

Para aplicação térmica, use a equação da sala do material de calibração:

``` latex
T[k] = a \cdot T[k-1] + b \cdot u[k] + (1-a) \cdot T_{amb}
```

O regime permanente com u fixo é a "régua" da calibração:

``` latex
T_\infty = T_{amb} + \frac{b \cdot u}{1-a}
```

### 3.4 Calibração pelo setpoint médio, passo a passo

1.  Setpoint médio: SPméd = 40 °C.

2.  Atuador-alvo nesse ponto: uméd = 50%.

3.  Inércia pelo realismo: a = 0,90.

4.  Ganho: b = (1 − a)·(SPméd − Tamb)/uméd = 0,10 × 15 / 50 = 0,03.

5.  Confira os três set points com u = (SP − Tamb)·(1 − a)/b: SP1 = 35 °C dá 33%, SP2 = 40 °C dá 50% e SP3 = 45 °C dá 67%. Nenhum satura.

6.  Confira os extremos: com 100%, T∞ = 25 + 0,03×100/0,10 = 55 °C, acima de SP3. Com 0%, a planta vai a 25 °C, abaixo de SP1. Há autoridade de controle nos dois sentidos.

7.  Rode a planta em malha aberta (u fixo em 33%, 50% e 67%) e mostre no relatório que ela estabiliza nesses valores. Esse gráfico prova a calibração.

8.  Coloque a tabela de verificação no relatório, como o professor fez na página 5 do material de calibração.

Se a aplicação não for térmica (ex.: nível, umidade), use a forma sem ambiente, h\[k\] = a·h\[k−1\] + b·u\[k\] − perturbação, e b = (1 − a)·SPméd/uméd.

### 3.5 Explicação física da planta (4.11)

Esta seção é obrigatória para simulação. Explique cada termo:

- **a·T\[k−1\]:** a inércia térmica. O secador guarda 90% do estado a cada passo. Com passo Ts = 1 s, a = e^(−Ts/τ) dá τ = −Ts/ln(a) ≈ 9,5 s, e acomodação em malha aberta ≈ 4τ ≈ 38 s (aula 04).

- **b·u\[k\]:** o calor injetado pela resistência. b = 0,03 significa 0,03 °C por passo para cada 1% de potência.

- **(1 − a)·Tamb:** a troca de calor com o ar externo (lei de resfriamento de Newton). Sem aquecimento, a temperatura cai até Tamb.

- **b/(1 − a) = 0,3 °C por %:** o ganho estático, equivalente ao K da função de transferência K/(τs + 1) da aula 04.

Inclua também uma perturbação comandável no código (ex.: Tamb cai de 25 para 18 °C, ou subtrair 3 °C de uma vez ao "abrir a porta"). Ela é ótima para o vídeo.

## Prioridade 4 — Projeto do controlador fuzzy (20 pts, seções 4.4 a 4.7)

Faça um fuzzy PD do tipo Mamdani com 5 termos por variável, 25 regras, min/max e centroide, seguindo a aula 11. Simulei a versão abaixo no secador do exemplo: não oscila, não passa do set point e fica com erro em regime de até 0,8 °C.

### 4.1 Entradas e saída (4.4)

- Erro: e\[k\] = PV\[k\] − SP (convenção das aulas 10 e 11). Erro negativo = abaixo do set point = precisa aquecer.

- Variação do erro: Δe\[k\] = e\[k\] − e\[k−1\] = PV\[k\] − PV\[k−1\] (SP constante). Δe negativo = temperatura caindo.

- Saída: potência absoluta da resistência, de 0 a 100%.

- Universos: e de −25 a +25 °C (PVmáx − SPmín = 55 − 35 = 20 e PVmín − SPmáx = 20 − 45 = −25, arredondado simétrico, como na aula 11); Δe de −3 a +3 °C por passo (o máximo que a planta varia em um passo: b·100 = 3 °C).

### 4.2 Funções de pertinência (4.5)

Os termos centrais são estreitos de propósito. O enunciado avisa que universo grande demais deixa o controlador ineficaz, então fora de ±4 °C basta saturar em MN ou MP. O ZE do erro usa a tolerância de ±1 °C.

| Variável      | Termo             | Tipo      | Pontos           |
|---------------|-------------------|-----------|------------------|
| Erro (°C)     | MN muito negativo | trapézio  | −25, −25, −4, −2 |
| Erro (°C)     | PN pouco negativo | triângulo | −4, −2, 0        |
| Erro (°C)     | ZE zero           | triângulo | −1, 0, 1         |
| Erro (°C)     | PP pouco positivo | triângulo | 0, 2, 4          |
| Erro (°C)     | MP muito positivo | trapézio  | 2, 4, 25, 25     |
| Δe (°C/passo) | MN                | trapézio  | −3, −3, −2, −1   |
| Δe (°C/passo) | PN                | triângulo | −2, −1, 0        |
| Δe (°C/passo) | ZE                | triângulo | −1, 0, 1         |
| Δe (°C/passo) | PP                | triângulo | 0, 1, 2          |
| Δe (°C/passo) | MP                | trapézio  | 1, 2, 3, 3       |
| Potência (%)  | MB muito baixa    | trapézio  | 0, 0, 10, 25     |
| Potência (%)  | B baixa           | triângulo | 10, 30, 50       |
| Potência (%)  | M média           | triângulo | 30, 50, 70       |
| Potência (%)  | A alta            | triângulo | 50, 70, 90       |
| Potência (%)  | MA muito alta     | trapézio  | 75, 90, 100, 100 |

Entregável: um gráfico por variável (3 no total), feito com matplotlib no `graficos_pertinencia.py`, com eixos e legendas como os da aula 11.

### 4.3 Base de regras (4.6)

Linhas = Δe, colunas = erro. A linha ZE é igual à da aula 11. Confiram as outras linhas com o slide da aula 11, porque o texto extraído do PDF saiu embaralhado.

| Δe \\ erro           | MN  | PN  | ZE  | PP  | MP  |
|----------------------|-----|-----|-----|-----|-----|
| MN (caindo rápido)   | MA  | MA  | A   | M   | M   |
| PN (caindo devagar)  | MA  | A   | M   | M   | B   |
| ZE (estável)         | MA  | A   | M   | B   | MB  |
| PP (subindo devagar) | A   | M   | M   | B   | MB  |
| MP (subindo rápido)  | M   | M   | B   | MB  | MB  |

Justifique pelos 4 quadrantes que o professor marcou na aula 11:

1.  **Erro − e Δe −** (abaixo do SP e caindo): pior caso, potência MA.

2.  **Erro − e Δe +** (abaixo, mas já subindo): está corrigindo sozinho, então A ou M para não passar do ponto (é isso que reduz o sobressinal).

3.  **Erro + e Δe −** (acima, mas já caindo): M ou B, deixa esfriar sem cortar tudo.

4.  **Erro + e Δe +** (acima e subindo): MB, corta o aquecimento.

O centro (ZE, ZE) dá M = 50%. Por isso a calibração pede atuador perto de 50% no setpoint médio: em SP2 o erro em regime fica praticamente zero. Em SP1 e SP3 sobra um erro de cerca de 0,8 °C, porque o fuzzy PD não tem ação integral (seção 8 do material de calibração). Explique isso no relatório: é característica do controlador, não erro do projeto.

Confira também que as 25 combinações têm regra e que toda entrada ativa pelo menos um termo. As funções acima se sobrepõem, então nunca há buraco.

### 4.4 Inferência e defuzzificação (4.7)

1.  **Fuzzificação:** calcule μ de cada um dos 5 termos para e e para Δe. Limite as entradas ao universo antes (`max(min(e, 25), -25)`).

2.  **Ativação (E lógico):** para cada regra, força = min(μ_e, μ_Δe), como na aula 09.

3.  **Implicação:** corte a função de saída da regra na altura da força (min).

4.  **Agregação:** junte todas as saídas cortadas com max.

5.  **Centroide:** discretize u de 0 a 100 com passo de 0,1 e calcule u\* = Σ μ(u)·u / Σ μ(u). Se Σ μ(u) = 0, mantenha a saída anterior.

6.  **Saturação:** limite u\* a 0–100%, como pede a seção 7 do enunciado.

**Valide o código antes de usar no seu projeto.** A aula 11 tem um exemplo resolvido: SP = 20 °C, PV = 18,3 °C, PV anterior = 19,7 °C (e = −1,7, Δe = −1,4) dá potência de 90,53%. Copie as funções de pertinência exatas do slide, rode seu código com essa entrada e confira se dá 90,53%. Se der, o fuzzy está certo. Coloque esse teste no relatório, porque prova que o fuzzy foi feito sem skfuzzy e está correto.

Também vale fazer à mão (ou no código, imprimindo passo a passo) um exemplo do seu próprio projeto, igual ao da aula 09: quais regras disparam, com que força, e o centroide final. Isso mostra domínio no relatório e no vídeo.

## Prioridade 5 — Implementação com MQTT (20 pts, seções 4.8 e 4.8.1)

Implemente primeiro em Python, com planta e controlador no mesmo laço publicando no MQTT, e só depois porte para ESP32 se der tempo. Os 20 pontos cobram código organizado e comunicação funcionando, e as duas opções são aceitas.

### 5.1 Contrato MQTT (combine isto antes de programar)

Broker público de teste: `broker.hivemq.com` ou `test.mosquitto.org`, porta 1883. Use um prefixo único para não misturar com outros grupos.

| Tópico                    | Quem publica | Conteúdo                                                                    |
|---------------------------|--------------|-----------------------------------------------------------------------------|
| `c213/grupoX/telemetria`  | controlador  | JSON `{"k":120,"pv":39.8,"sp":40,"e":-0.2,"de":0.05,"u":51.3}` a cada passo |
| `c213/grupoX/setpoint`    | dashboard    | número do SP ativo, ex.: `45`                                               |
| `c213/grupoX/perturbacao` | dashboard    | ex.: `-3` (queda de 3 °C, "abrir a porta")                                  |

### 5.2 Versão Python (recomendada como base)

1.  `planta.py`: classe `Planta(a, b, t_amb, t_inicial)` com o método `passo(u)`, que devolve a nova temperatura pela equação da Prioridade 3.

2.  `fuzzy.py`, só com numpy, sem skfuzzy:

    - `trimf(x, a, b, c)` e `trapmf(x, a, b, c, d)`;

    - `fuzzificar(e, de)`, que devolve dois dicionários termo → μ;

    - `inferir(mu_e, mu_de)`, que aplica as 25 regras (min) e agrega (max);

    - `defuzzificar(agregado)`, que calcula o centroide;

    - `controlar(e, de)`, que junta tudo e satura em 0–100.

3.  `controlador_mqtt.py`: o laço principal, organizado nas mesmas etapas que o enunciado pede para o ESP32 (leitura, fuzzificação, inferência, defuzzificação, atuação, publicação):

``` python
import json, time
import paho.mqtt.client as mqtt
from planta import Planta
from fuzzy import controlar

BROKER, PREFIXO = "broker.hivemq.com", "c213/grupoX"
planta = Planta(a=0.90, b=0.03, t_amb=25.0, t_inicial=25.0)
sp = 35.0                      # SP1 ao iniciar
e_anterior = planta.t - sp

def ao_receber(cliente, userdata, msg):
    global sp, e_anterior
    if msg.topic.endswith("/setpoint"):
        sp = float(msg.payload)          # dashboard trocou o SP
        e_anterior = planta.t - sp       # evita um pico falso em Δe
    elif msg.topic.endswith("/perturbacao"):
        planta.t += float(msg.payload)   # ex.: porta aberta = -3 °C

cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)  # paho-mqtt 2.x
cliente.on_message = ao_receber
cliente.connect(BROKER, 1883)
cliente.subscribe([(PREFIXO + "/setpoint", 0), (PREFIXO + "/perturbacao", 0)])
cliente.loop_start()

k = 0
while True:
    pv = planta.t                         # leitura (sensor simulado)
    e = pv - sp                           # erro
    de = e - e_anterior                   # variação do erro
    u = controlar(e, de)                  # fuzzificação + inferência + centroide
    planta.passo(u)                       # atuação
    cliente.publish(PREFIXO + "/telemetria", json.dumps(
        {"k": k, "pv": round(pv, 2), "sp": sp, "e": round(e, 2),
         "de": round(de, 3), "u": round(u, 2)}))   # publicação
    e_anterior, k = e, k + 1
    time.sleep(1.0)                       # Ts = 1 s (diminua para acelerar a demo)
```

4.  Grave os ensaios em CSV (um arquivo por SP, com colunas k, pv, sp, e, de, u). Esses arquivos alimentam a análise da Prioridade 7.

### 5.3 Versão ESP32 (Wokwi ou placa real)

1.  Crie um projeto ESP32 no [Wokwi](https://wokwi.com) e use a rede `Wokwi-GUEST` (sem senha) e a biblioteca PubSubClient para o MQTT.

2.  Escreva o `.ino` com uma função por etapa, exatamente os nomes que o enunciado cita: `lerSensor()` (na simulação, a planta discreta roda aqui), `fuzzificar()`, `inferir()`, `defuzzificar()`, `atuar()` (PWM com `ledcWrite`, e um LED cujo brilho mostra a potência) e `publicar()`.

3.  Use `millis()` para o período de amostragem, nunca `delay()` longo, e chame `client.loop()` a cada volta para não perder mensagens.

4.  A função de callback do MQTT atualiza o SP quando chega mensagem em `c213/grupoX/setpoint`.

5.  Rode o mesmo teste da aula 11 (90,53%) e os mesmos SPs do Python. Os resultados devem bater, e isso vira um parágrafo bom no relatório.

6.  Se forem usar planta real com LED + LDR: a leitura vem do LDR em `analogRead`, o atuador é o PWM do LED, e a calibração (a, b) é feita com ensaios de degrau em malha aberta (método da aula 07).

Salve o `diagram.json` do Wokwi e o link do projeto no repositório: são os "arquivos de simulação" dos entregáveis.

### 5.4 Arquitetura do sistema

![Arquitetura: controlador, broker MQTT e dashboard](figuras/arquitetura.png)

A malha de controle fecha inteira dentro do controlador. O dashboard só recebe a telemetria e publica set point e perturbação pelo broker, então o sistema continua controlando mesmo se o Node-RED cair. Use esta figura no relatório (seção 8) e no vídeo.

## Prioridade 6 — Dashboard Node-RED (15 pts, seção 4.9)

O dashboard precisa permitir alterar os três set points e mostrar, em tempo real, PV, erro, saída do controlador e gráficos da resposta no tempo. Use o Node-RED, como na aula 12.

1.  Instale o Node.js e o Node-RED: `npm install -g --unsafe-perm node-red` (comando da aula 12). Rode `node-red` e abra `http://localhost:1880`.

2.  Instale a paleta de dashboard pelo menu Manage palette. A aula 12 usa `node-red-contrib-ui-timelines-chart` junto do dashboard clássico. Se o `node-red-dashboard` clássico der problema na sua versão, use o `@flowfuse/node-red-dashboard` (Dashboard 2.0).

3.  Monte o fluxo de entrada: `mqtt in` (tópico `c213/grupoX/telemetria`, saída "parsed JSON object") → nó `function` que separa os campos em várias saídas (pv, sp, e, u) → um widget para cada.

4.  Widgets obrigatórios:

    - gauge ou texto com a PV atual;

    - gauge ou texto com o erro atual;

    - gauge com a potência do atuador (0–100%);

    - gráfico de linha com PV e SP juntos `(duas séries, cada uma com seu próprio msg.topic)`;

    - gráfico do erro e gráfico da saída u.

5.  Monte o fluxo de saída (alterar set points):

    - três campos numéricos (`ui numeric`) com os valores de SP1, SP2 e SP3, editáveis;

    - três botões "Aplicar SP1", "Aplicar SP2", "Aplicar SP3", que publicam o valor correspondente em `c213/grupoX/setpoint` via `mqtt out`. Guarde os valores em `flow.set()` dentro de um nó `function`.

6.  Extras que valem a pena na demonstração: um botão "Abrir porta" que publica `-3` em `c213/grupoX/perturbacao`, um texto mostrando o SP ativo e um botão para limpar os gráficos entre ensaios.

7.  Ajuste o gráfico para mostrar de 5 a 10 minutos e deixe o eixo Y fixo na faixa da PV (ex.: 20–60 °C), para as respostas ficarem comparáveis.

8.  Clique em Deploy, abra o dashboard (`http://localhost:1880/ui`, ou `/dashboard` no 2.0) e teste a troca dos três SPs.

9.  Exporte o fluxo (menu → Export → All flows → Download) e salve como `nodered/flows.json` no repositório.

10. Tire prints do dashboard rodando nos três SPs para o relatório.

## Prioridade 7 — Testes nos 3 set points e análise (10 pts, seção 4.10)

Rode um degrau para cada SP partindo do mesmo estado, grave em CSV e calcule as métricas no Python, sem medir no olho. Para o exemplo do secador, a simulação não teve sobressinal, acomodou entre 9 e 25 passos e ficou com erro em regime de até 0,8 °C.

1.  **Protocolo do ensaio:** comece com a planta em repouso (T = Tamb = 25 °C), aplique o SP e grave pelo menos 4 a 5 vezes o tempo de acomodação. Faça SP1, SP2 e SP3 nas mesmas condições.

2.  **Ensaio extra (recomendado):** com o sistema acomodado em SP2, aplique a perturbação (porta aberta) e meça quanto tempo leva para voltar. Isso mostra rejeição de perturbação, a principal vantagem da malha fechada (aula 02).

3.  **Métricas no `analise.py`**, com as definições da aula 05:

    - valor final y∞ = média dos últimos 10% das amostras;

    - sobressinal Mp(%) = (pico − y∞) / (y∞ − y0) × 100, normalizado pelo tamanho do degrau porque a resposta não começa do zero;

    - tempo de acomodação ts = último instante em que a PV sai da faixa de ±2% em torno de y∞;

    - tempo de subida tr = de 10% a 90% do degrau;

    - erro em regime ess = SP − y∞.

4.  **Gráficos (entregável):** um gráfico por SP com PV, SP e a faixa de ±2%, mais a saída u embaixo. Faça também um gráfico com as três respostas sobrepostas.

5.  **Tabela comparativa**, com estas colunas: SP, tr, ts, Mp, ess, u em regime.

6.  **Comentários que o professor espera:**

    - por que o ess é quase zero em SP2 e cerca de 0,8 °C em SP1 e SP3 (fuzzy PD sem integral, centro da tabela = 50%);

    - por que o sinal do ess troca entre SP1 e SP3 (em SP1 o "centro" de 50% é mais potência que o necessário, e em SP3 é menos);

    - como a linha de Δe da tabela de regras segura o sobressinal (quadrantes 2 e 3);

    - o que mudaria para zerar o ess: uma terceira entrada com a integral do erro (fuzzy PID) ou saída incremental (Δu, como sugerido na aula 10);

    - comparação com a malha aberta (τ ≈ 9,5 s, ou seja, ts ≈ 38 s) e com o PID do NPJ1, se quiserem um extra.

7.  Se aparecer oscilação sustentada, não mexa na planta: suavize as regras (troque MA/MB vizinhos do centro por A/B) ou alargue o ZE do Δe. Foi isso que resolveu a oscilação na simulação deste guia.

## Prioridade 8 — Relatório técnico em PDF

O relatório precisa ter uma seção para cada etapa da Seção 4 do enunciado, na mesma ordem. Escreva cada seção logo que terminar a etapa correspondente; o enunciado avisa que deixar para o fim derruba a qualidade.

Ferramenta: Overleaf (LaTeX, modelo IEEE ou ABNT) ou Google Docs/Word exportado para PDF. Salve como `relatorio/relatorio.pdf` no GitHub.

| Seção do relatório                      | Item do enunciado | O que não pode faltar                                                        |
|-----------------------------------------|-------------------|------------------------------------------------------------------------------|
| Capa e resumo                           | —                 | título, integrantes, matrículas, disciplina C213, professor, data            |
| 1\. Escolha da aplicação                | 4.1               | processo, sensores, atuadores, por que é um problema de controle             |
| 2\. Estudo do sistema                   | 4.2               | tabela de variáveis e faixas, diagrama de blocos da malha                    |
| 3\. Set points                          | 4.3               | SP1, SP2 e SP3 justificados pela aplicação                                   |
| 4\. Projeto do controlador              | 4.4               | entradas e, Δe, saída u, convenção de sinal, universos calculados            |
| 5\. Fuzzificação                        | 4.5               | gráficos das 3 variáveis e tabela de parâmetros                              |
| 6\. Base de regras                      | 4.6               | matriz 5×5 e justificativa por quadrante                                     |
| 7\. Defuzzificação                      | 4.7               | min/max e fórmula do centroide, exemplo resolvido, teste dos 90,53%          |
| 8\. Modelagem e implementação da planta | 4.8 / 4.8.1       | equação, calibração de a e b com contas, arquitetura do código, tópicos MQTT |
| 9\. Dashboard                           | 4.9               | prints, fluxo do Node-RED, como trocar os SPs                                |
| 10\. Resultados e análise               | 4.10              | gráficos dos 3 SPs, tabela de métricas, discussão                            |
| 11\. Explicação da planta               | 4.11              | significado físico de cada termo, τ e ganho estático                         |
| 12\. Conclusão                          | —                 | o que funcionou, limitações (ess do PD), melhorias                           |
| Declaração de uso de IA                 | regra da seção 3  | quais ferramentas, em que partes, o que o grupo revisou                      |
| Referências e links                     | —                 | Dorf, Ogata, material da aula, GitHub, vídeo, Wokwi                          |

Cuidados que costumam custar ponto:

- Todas as figuras numeradas, com legenda e citadas no texto. Gráficos com eixos rotulados e unidades.

- Cada decisão com o porquê (o enunciado diz que isso importa mais do que "fazer funcionar").

- A declaração de IA é obrigatória. Se usarem este guia, o ChatGPT ou o Copilot, digam em quais partes, e garantam que os três sabem explicar tudo, porque "a IA que gerou" não é aceito.

- Código no relatório só em trechos curtos. O completo fica no GitHub, com o link no texto.

## Prioridade 9 — Vídeo e entrega

Grave um vídeo de no máximo 20 minutos, suba no YouTube como não listado e coloque o link em três lugares: no README, no relatório e na conversa que você vai abrir na aba Geral do Teams.

### 9.1 Roteiro sugerido (cerca de 18 min, os três falando)

| Tempo       | Quem         | Conteúdo                                                                            |
|-------------|--------------|-------------------------------------------------------------------------------------|
| 0:00–2:00   | Integrante 1 | aplicação, variáveis, diagrama de blocos, set points                                |
| 2:00–5:00   | Integrante 1 | modelo da planta, calibração de a e b, significado físico                           |
| 5:00–9:00   | Integrante 2 | pertinências, tabela de regras com justificativa, centroide com o exemplo resolvido |
| 9:00–11:00  | Integrante 2 | tour rápido pelo código: as funções de cada etapa e o MQTT                          |
| 11:00–15:00 | Integrante 3 | demonstração ao vivo: dashboard, troca SP1 → SP2 → SP3, perturbação                 |
| 15:00–18:00 | Integrante 3 | resultados: gráficos, tabela de métricas, conclusões                                |

### 9.2 Gravação e upload

1.  Grave a tela com OBS Studio ou pelo Teams (gravação de reunião), com o dashboard e o terminal visíveis. Na demo, acelere o tempo da simulação (ex.: `time.sleep(0.2)`) para caber.

2.  Faça um ensaio antes e cronometre. Passou de 20 min, corte: o limite está no enunciado.

3.  No YouTube Studio: Criar → Enviar vídeo → em Visibilidade escolha **Não listado** → Salvar. Copie o link.

4.  Abra o link numa janela anônima para garantir que abre sem login.

### 9.3 Entrega

1.  GitHub completo: código comentado, `flows.json`, arquivos do Wokwi (se houver), CSVs, `relatorio.pdf` e README com o link do vídeo.

2.  Entregue pelo Microsoft Teams (tarefa da disciplina) com o PDF do relatório, o link do GitHub e o link do vídeo, antes do prazo, porque atraso perde ponto por dia.

3.  Poste o link do vídeo na aba Geral, dentro da conversa que você vai criar, como você pediu. Sugestão de texto: "Trabalho Final C213 — Grupo X (nomes) — Controle fuzzy de \[aplicação\]. Vídeo: \[link\]. Repositório: \[link\]."

## Cronograma sugerido e checklist final

Com cerca de duas semanas, dá para fazer tudo com folga se a planta e o fuzzy ficarem prontos na primeira semana. Ajuste os dias à data real de entrega do Teams.

| Dias  | Entrega interna                                                                                  |
|-------|--------------------------------------------------------------------------------------------------|
| 1     | grupo, aplicação enviada ao professor, repositório criado                                        |
| 2–3   | tabela de variáveis, diagrama de blocos, SPs, planta calibrada e testada em malha aberta         |
| 4–6   | fuzzy em Python, teste dos 90,53% passando, gráficos de pertinência, malha fechada sem oscilação |
| 7–8   | MQTT funcionando e dashboard Node-RED trocando os 3 SPs                                          |
| 9–10  | ensaios nos 3 SPs e perturbação, métricas, gráficos (porte para ESP32/Wokwi, se for fazer)       |
| 11–12 | relatório revisado e exportado em PDF                                                            |
| 13    | vídeo gravado e enviado, links conferidos                                                        |
| 14    | entrega no Teams e link postado na aba Geral                                                     |

### Checklist antes de entregar

- Aplicação aprovada pelo professor

- Tabela de variáveis e faixas + diagrama de blocos

- Três set points definidos e justificados

- a e b calculados pelo setpoint médio, com a tabela de verificação

- Explicação física de cada termo da equação da planta

- Gráficos de pertinência de e, Δe e u

- Tabela de regras 5×5 justificada

- Centroide implementado sem skfuzzy e validado com o exemplo da aula 11

- Código dividido em leitura, fuzzificação, inferência, defuzzificação, atuação e publicação

- Saída saturada em 0–100%

- MQTT publicando telemetria e recebendo set point

- Dashboard: altera os 3 SPs e mostra PV, erro, saída e gráficos em tempo real

- Ensaios nos 3 SPs com tr, ts, Mp e ess calculados e comentados

- Relatório em PDF na ordem da Seção 4, com declaração de uso de IA

- Código comentado, `flows.json` e arquivos de simulação no GitHub

- Vídeo com até 20 min, não listado, abrindo em janela anônima

- Link do vídeo no README, no relatório e na conversa da aba Geral

- Entrega feita no Teams antes do prazo

- Os três integrantes conseguem explicar qualquer parte do projeto
