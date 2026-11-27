# Registro do uso de IA

O enunciado permite o uso de IA desde que declarado no relatório. Este arquivo registra a conversa com o **Claude (Anthropic)** usada no planejamento do trabalho. Todo o conteúdo foi revisado pelo grupo, e os três integrantes devem saber explicar cada decisão.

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

## Pontos que o grupo ainda precisa verificar

- Linhas da tabela de regras da aula 11 (o texto extraído do PDF veio embaralhado; só a linha ZE é certamente igual).
- Teste de validação do fuzzy com o exemplo da aula 11 (SP = 20 °C, PV = 18,3 °C, PV anterior = 19,7 °C → 90,53%).
- Data de entrega no Teams.
- Aprovação da aplicação pelo professor.
