# Registro do uso de IA

O enunciado permite o uso de IA desde que declarado no relatório. Este arquivo registra as conversas com o **Claude (Anthropic)** usadas no trabalho, com o pedido feito e o que a IA fez em cada uma.

## Conversa de 27/11/2026

### 1. Pedido: guia do trabalho

**Pedido do aluno (resumo):** a partir do enunciado (`TRABALHO2C213.pdf`), do material `calibracao_planta.pdf` e das aulas da pasta do Drive *Inatel > 8º período > C13 – Sistemas Embarcados*, montar um guia detalhado, em ordem de prioridade, do que fazer no trabalho.

**O que a IA fez:**

- Leu o enunciado, o material de calibração e as aulas 01 a 12 (as aulas 08 e 12 são quase só imagens e não puderam ser lidas em detalhe).
- Organizou o trabalho em 9 prioridades, seguindo a Seção 4 do enunciado e a tabela de pontos: aplicação, repositório, planta, projeto fuzzy, implementação com MQTT, dashboard, análise, relatório e vídeo/entrega.
- Propôs o secador de café como exemplo, evitando as aplicações usadas pelo professor em aula (sala, solo, irrigação, persianas, reservatório).
- Calculou a calibração da planta pelo método do setpoint médio do material do professor.
- Rodou uma simulação em Python da malha fechada para testar o projeto fuzzy. A primeira tabela de regras oscilava em torno do set point; com uma tabela mais suave e um ZE de Δe mais largo, a resposta ficou estável.

**Resultado:** documento [`guia_do_trabalho.md`](guia_do_trabalho.md) (e PDF), com a versão editável em https://claude.ai/artifact/5QfbsbjrtechFaT2afMk2C

### 2. Pedido: estrutura do repositório e texto da Prioridade 1

**Pedido do aluno (resumo):** criar a estrutura de pastas no repositório clonado, colocar a conversa nele e escrever o parágrafo da Prioridade 1 (descrição da aplicação).

**O que a IA fez:**

- Pesquisou a temperatura de secagem de café e encontrou que 35 °C é recomendado para cafés naturais especiais e que a 45 °C predominam danos térmicos (Borém et al., 2018, *Coffee Science*). Por isso trocou os set points do exemplo de 40/50/60 °C para **35/40/45 °C**.
- Recalculou a planta: setpoint médio 40 °C, a = 0,90, **b = (1 − 0,90)·(40 − 25)/50 = 0,03**. Atuador em regime: 33%, 50% e 67%; com 100%, a planta chega a 55 °C.
- Ajustou as funções de pertinência (erro de −25 a +25 °C, Δe de −3 a +3 °C/passo) e simulou de novo: sem sobressinal, acomodação de 9 a 25 passos e erro em regime de até 0,8 °C em SP1 e SP3 (≈ 0 em SP2), coerente com um fuzzy PD sem ação integral.
- Escreveu o texto da seção 4.1 em [`../relatorio/secoes/01_aplicacao.md`](../relatorio/secoes/01_aplicacao.md).
- Criou este repositório: README, `.gitignore`, pastas `docs/`, `relatorio/`, `python/`, `esp32/`, `nodered/` e `dados/`.

### 3. Pedido: seguir com o restante a partir da Prioridade 2

**Pedido do aluno (resumo):** com a estrutura pronta, seguir com as próximas etapas do guia.

**O que a IA fez:**

- Fez o commit inicial do repositório (fechando a Prioridade 2).
- Prioridade 3: escreveu `python/planta.py` (classe `Planta`, tabela de verificação da calibração, τ ≈ 9,5 s, K = 0,3 °C/%) e gerou o gráfico da planta em malha aberta.
- Prioridade 4: escreveu `python/fuzzy.py` só com numpy (trimf, trapmf, fuzzificação, 25 regras min/max, centroide, saturação), com verificação de cobertura e um exemplo passo a passo; e `python/graficos_pertinencia.py` para as figuras.
- Prioridade 5: escreveu `python/controlador_mqtt.py` (laço com período fixo, lock entre a thread MQTT e o laço, recálculo de e[k−1] na troca de SP, validação do SP recebido, gravação em CSV) e testou no broker HiveMQ: troca de SP e perturbação chegaram e a telemetria foi recebida.
- Prioridade 7: escreveu `python/simulacao.py` (ensaios offline nos 3 SPs e perturbação, em `dados/`) e `python/analise.py` (tr, ts, Mp, ess e gráficos). Resultado: sem sobressinal, ts de 8 a 22 s, ess de ±0,82 °C em SP1/SP3 e 0 em SP2.
- Escreveu os rascunhos das seções 2–8, 10 e 11 do relatório em `relatorio/secoes/`.

### 4. Pedido: dashboard no Node-RED

**Pedido do aluno (resumo):** seguir para a Prioridade 6, o dashboard.

**O que a IA fez:**

- Escolheu o Dashboard 2.0 (`@flowfuse/node-red-dashboard`), porque o `node-red-dashboard` clássico foi descontinuado.
- Gerou `nodered/flows.json` com:
  - medidores de PV, erro e potência;
  - textos de SP ativo, Δe e passo;
  - gráficos de PV × SP, erro e potência;
  - três campos de SP editáveis com botões "Aplicar";
  - botões "Abrir porta" e "Limpar gráficos".
- Testou o fluxo no Node-RED 5 com o controlador rodando, simulando um navegador conectado ao dashboard. A telemetria chegou aos widgets, e a troca de SP e a perturbação chegaram ao controlador.
- Escreveu a seção 9 do relatório em `relatorio/secoes/09_dashboard.md`.

## Conversa de 02 e 03/12/2026 (Claude Code)

**Pedido do aluno (resumo):** fechar a parte que faltava do trabalho, sem mexer na parte do dashboard (seção 9, prints e lógica do fluxo), nos integrantes do README e no teste do ESP32 no Wokwi. O aluno passou os critérios das métricas, os números esperados, os argumentos de cada regra e o conteúdo de cada seção nova do relatório. Essas instruções foram escritas numa conversa com o Claude no claude.ai (seção abaixo).

**O que a IA fez:**

- `analise.py`: trocou o critério do ts para 2 % do tamanho do degrau (ts = 10, 15 e 26 s), acrescentou a coluna "pico − SP" e simulou a malha aberta com a mesma perturbação (recuperação em 7 s na malha fechada contra 38 s na aberta).
- `controlador_mqtt.py`: separou as etapas em `ler_sensor`, `controlar`, `atuar` e `publicar` e trocou o prefixo dos tópicos para `c213/secador-cafe` (também no `flows.json`, no `iniciar.sh` e no README).
- Escreveu `diagrama_blocos.py`, que gera o diagrama de blocos da malha.
- Montou a tabela de justificativa das 25 regras, conferindo cada saída com a tabela do `fuzzy.py`.
- Escreveu o sketch do ESP32 (`esp32/secador_fuzzy/`) e um teste que compila o sketch no PC com bibliotecas falsas e compara com o Python: diferença máxima de 0,00045 % na grade (e, Δe) e de 0,005 °C de PV nos ensaios.
- Reescreveu as seções 2, 4, 8 e 10 do relatório, escreveu a capa e as seções 11 a 14, e o script `relatorio/gerar_pdf.sh`.
- Com autorização do aluno, instalou paho-mqtt, Pandoc e MiKTeX. Validou o `controlador_mqtt.py` ligado ao broker (diferença máxima de PV de 0,005 °C em relação aos ensaios offline), gerou o `relatorio.pdf` e corrigiu o leiaute (largura de colunas, tabelas que pulavam de página, fonte do diagrama).
- Escreveu, a pedido do aluno, o texto da responsabilidade dele na tabela de integrantes do README.

## Conversa de 02 e 03/12/2026 (Claude no claude.ai, Luiz)

**Pedido do aluno (resumo):** levantar o que o trabalho final exige e o que faltava, dividir as tarefas e preparar as instruções para o Claude Code; depois, revisar o resultado antes do commit.

**O que a IA fez:**

- Comparou o enunciado com o que já estava pronto no repositório e listou o que faltava.
- Escreveu as instruções usadas pelo Claude Code: critérios das métricas, números esperados, argumentos das 25 regras (a troca da regra 18 por B foi testada em simulação e fez a temperatura oscilar em SP3) e especificação do sketch do ESP32.
- Na revisão, rodou de novo `simulacao.py`, `analise.py`, o `Controlador` do `controlador_mqtt.py` e o teste do ESP32, conferiu a tabela de regras com o `fuzzy.py` e corrigiu o texto de ajuda do `flows.json` e esta declaração.

## Conversa de 03/12/2026 (Claude no claude.ai, Luiz)

**Pedido do aluno (resumo):** antes da gravação do vídeo, testar o ESP32 no Wokwi, corrigir o campo de set point do dashboard e completar a seção 9 do relatório.

**O que a IA fez:**

- Rodou o `secador_fuzzy.ino` no Wokwi com o `diagram.json` e a PubSubClient: compilou, conectou no Wi-Fi e no HiveMQ, e a telemetria dos primeiros passos bateu com o Python.
- Corrigiu o campo de set point do `flows.json`: com a faixa 20–55 no próprio campo, um valor digitado errado ("36,5" vira 365) era cortado para 55 °C e enviado ao controlador. Os campos passaram a aceitar 0–100, e a função "Guardar SP editado" recusa o que estiver fora de 20–55 °C e devolve ao campo o valor que vale.
- Testou o dashboard num navegador com o controlador e um broker local, tirou os prints da tela e do fluxo e reescreveu a seção 9 (prints no lugar dos marcadores e prefixo `c213/secador-cafe`).

## Pontos que o grupo ainda precisa verificar

- Linhas da tabela de regras da aula 11 (o texto extraído do PDF veio embaralhado; só a linha ZE é certamente igual).
- Teste de validação do fuzzy com o exemplo da aula 11 (SP = 20 °C, PV = 18,3 °C, PV anterior = 19,7 °C → 90,53%).
- Data de entrega no Teams.
- Aprovação da aplicação pelo professor.
