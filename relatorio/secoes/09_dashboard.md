# 9. Dashboard (Seção 4.9)

O dashboard foi feito no Node-RED com o **Dashboard 2.0** (`@flowfuse/node-red-dashboard`), sucessor do `node-red-dashboard` clássico, que foi descontinuado. O fluxo exportado está em `nodered/flows.json` e a página fica em `http://localhost:1880/dashboard/secador`. A Figura \ref{fig:dashboard} mostra a tela depois de um ensaio completo, e a Figura \ref{fig:fluxo}, o fluxo no editor.

\begin{figure}[H]
\centering
\includegraphics[width=0.92\textwidth]{figuras/dashboard_operacao.png}
\caption{Dashboard em operação: SP1, SP2 e SP3 aplicados em sequência, porta aberta em SP3 e, no fim, SP1 editado para 36,5 °C.}
\label{fig:dashboard}
\end{figure}

\begin{figure}[H]
\centering
\includegraphics[width=0.92\textwidth]{figuras/fluxo_nodered.png}
\caption{Fluxo no editor do Node-RED: entrada da telemetria (em cima) e envio dos set points e da perturbação (embaixo).}
\label{fig:fluxo}
\end{figure}

## Organização da tela

| Grupo | Widgets |
| --- | --- |
| Estado atual | medidores de temperatura (20–60 °C), erro (−10 a +10 °C) e potência (0–100 %); textos com o SP ativo, o Δe e o passo k |
| Set points e perturbação | três campos numéricos editáveis (SP1, SP2, SP3) com um botão "Aplicar" para cada um; botão "Abrir porta (−3 °C)"; botão "Limpar gráficos" |
| Temperatura (PV × SP) | gráfico de linha com as duas séries, eixo Y fixo de 20 a 60 °C e janela de 10 minutos |
| Erro | gráfico do erro e = PV − SP no tempo |
| Saída do controlador | gráfico da potência u no tempo, eixo de 0 a 100 % |

As cores dos medidores marcam as faixas de interesse. Na temperatura, verde vai de 33 a 47 °C, a faixa dos set points, e vermelho começa em 52 °C, perto do limite da planta. No erro, verde é a tolerância de ±1 °C do termo ZE.

## Fluxo

**Entrada (telemetria → tela):** o nó `mqtt in` assina `c213/secador-cafe/telemetria` e converte o JSON. Uma função "Separar campos" divide a mensagem em seis saídas (PV, SP, erro, Δe, u, k) e põe o nome da série em `msg.topic`. É assim que PV e SP aparecem como duas linhas no mesmo gráfico.

**Saída (tela → controlador):** os campos numéricos só guardam o valor no contexto do fluxo (`flow.set`). O set point é enviado quando o botão "Aplicar" correspondente é clicado. Assim, digitar um valor não muda o processo sem querer. A função "Guardar SP editado" só aceita valores entre 20 e 55 °C e devolve ao campo o valor que ficou valendo. Os campos aceitam de 0 a 100 de propósito: com a faixa 20–55 no próprio campo, um valor digitado errado (por exemplo "36,5" com vírgula, que vira 365) era cortado para 55 °C e enviado ao controlador. A função "Montar SP" busca o valor salvo, confere a faixa de novo e publica em `c213/secador-cafe/setpoint`. O botão "Abrir porta" publica `-3` em `c213/secador-cafe/perturbacao`.

Um nó `inject` carrega os valores padrão (35, 40 e 45 °C) nos campos quando o fluxo inicia.

## Como trocar os set points

1. Ajustar, se quiser, os valores nos campos SP1, SP2 e SP3, usando ponto como separador decimal (36.5).
2. Clicar em "Aplicar SP1", "Aplicar SP2" ou "Aplicar SP3".
3. O controlador recebe o valor, recalcula o erro e o novo SP aparece no texto "Set point ativo" e como degrau na linha SP do gráfico.

## Teste

O dashboard foi aberto no navegador com o controlador rodando (`python controlador_mqtt.py --ts 0.25`, ou seja, 4 passos da planta por segundo). Nesse teste o broker MQTT foi local, na porta 1883, com o mesmo fluxo; na apresentação o broker é o HiveMQ público, sem mudar mais nada. Os botões foram acionados nesta ordem (Figura \ref{fig:dashboard}):

- ao abrir, os campos mostravam 35, 40 e 45 °C e o SP ativo era 35 °C;
- "Aplicar SP2" e depois "Aplicar SP3": o controlador recebeu 40 e 45 °C, e a PV acomodou em 40,00 e 44,18 °C;
- "Abrir porta": a PV caiu 3 °C e voltou ao valor anterior;
- SP1 editado para 36,5 °C e aplicado: a PV acomodou em 37,14 °C, com 40,5 % de potência, que é o mesmo erro em regime discutido na Seção 10;
- valores fora da faixa (70 e 365) foram recusados, e o SP guardado não mudou.

Todos os widgets receberam a telemetria a cada passo.
