# 9. Dashboard (Seção 4.9)

O dashboard foi feito no Node-RED com o **Dashboard 2.0** (`@flowfuse/node-red-dashboard`), sucessor do `node-red-dashboard` clássico, que foi descontinuado. O fluxo exportado está em `nodered/flows.json` e a página fica em `http://localhost:1880/dashboard/secador`.

**Figura X – Dashboard em operação** _(print do dashboard rodando, com os três SPs aplicados em sequência)_

**Figura Y – Fluxo no editor do Node-RED** _(print da aba "Secador de Café – Fuzzy PD")_

## Organização da tela

| Grupo | Widgets |
| --- | --- |
| Estado atual | medidores de temperatura (20–60 °C), erro (−10 a +10 °C) e potência (0–100 %); textos com o SP ativo, o Δe e o passo k |
| Set points e perturbação | três campos numéricos editáveis (SP1, SP2, SP3, de 20 a 55 °C) com um botão "Aplicar" para cada um; botão "Abrir porta (−3 °C)"; botão "Limpar gráficos" |
| Temperatura (PV × SP) | gráfico de linha com as duas séries, eixo Y fixo de 20 a 60 °C e janela de 10 minutos |
| Erro | gráfico do erro e = PV − SP no tempo |
| Saída do controlador | gráfico da potência u no tempo, eixo de 0 a 100 % |

As cores dos medidores marcam as faixas de interesse. Na temperatura, verde vai de 33 a 47 °C, a faixa dos set points, e vermelho começa em 52 °C, perto do limite da planta. No erro, verde é a tolerância de ±1 °C do termo ZE.

## Fluxo

**Entrada (telemetria → tela):** o nó `mqtt in` assina `c213/grupoX/telemetria` e converte o JSON. Uma função "Separar campos" divide a mensagem em seis saídas (PV, SP, erro, Δe, u, k) e põe o nome da série em `msg.topic`. É assim que PV e SP aparecem como duas linhas no mesmo gráfico.

**Saída (tela → controlador):** os campos numéricos só guardam o valor no contexto do fluxo (`flow.set`). O set point é enviado quando o botão "Aplicar" correspondente é clicado. Assim, digitar um valor não muda o processo sem querer. A função "Montar SP" busca o valor salvo, confere a faixa de 20 a 55 °C e publica em `c213/grupoX/setpoint`. O botão "Abrir porta" publica `-3` em `c213/grupoX/perturbacao`.

Um nó `inject` carrega os valores padrão (35, 40 e 45 °C) nos campos quando o fluxo inicia.

## Como trocar os set points

1. Ajustar, se quiser, os valores nos campos SP1, SP2 e SP3.
2. Clicar em "Aplicar SP1", "Aplicar SP2" ou "Aplicar SP3".
3. O controlador recebe o valor, recalcula o erro e o novo SP aparece no texto "Set point ativo" e como degrau na linha SP do gráfico.

## Teste

Com o controlador rodando (`python controlador_mqtt.py --ts 0.5`), o dashboard foi testado clicando nos botões:

- "Aplicar SP3" levou o SP para 45 °C, e a PV acomodou em 44,18 °C.
- Editar o SP1 para 36,5 °C e aplicar levou o SP para 36,5 °C.
- "Abrir porta" derrubou a PV, que voltou à faixa em poucos segundos.

Todos os widgets receberam a telemetria a cada passo.
