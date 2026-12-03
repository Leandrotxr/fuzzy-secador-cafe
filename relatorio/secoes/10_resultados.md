# 10. Resultados e Análise (Seção 4.10)

Os ensaios foram feitos com a simulação offline (`python simulacao.py`) e analisados com `python analise.py`, que calcula as métricas e gera os gráficos.

**Protocolo:** planta em repouso (T = Tamb = 25 °C), degrau de SP em k = 0 e 150 passos de Ts = 1 s, nas mesmas condições para os três SPs.

**Métricas** (definições da aula 05):

- y∞ = média dos últimos 10 % das amostras;
- tr = tempo de subida, de 10 % a 90 % do degrau;
- ts = tempo de acomodação: instante a partir do qual a PV fica dentro de y∞ ± 2 % do tamanho do degrau |y∞ − y0| até o fim do ensaio. Foi usado 2 % do degrau, e não 2 % de y∞ em °C, porque é o mesmo critério do 4τ ≈ 38 s da malha aberta (Seção 11). Com 2 % de y∞, a faixa teria ±0,7 a ±0,9 °C, quase do tamanho do erro em regime, e o ts ficaria otimista;
- Mp = sobressinal em relação ao valor final:

$$M_p = \frac{\text{pico} - y_\infty}{y_\infty - y_0} \cdot 100\ \%$$

- ess = SP − y∞.

Table: Métricas nos três set points \label{tab:metricas}

| SP | Valor | y∞ (°C) | tr (s) | ts (s) | Mp (%) | pico − SP (°C) | ess (°C) | u em regime (%) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SP1 | 35 °C | 35,82 | 7 | 10 | 0 | +0,82 | −0,82 | 36,1 |
| SP2 | 40 °C | 40,00 | 11 | 15 | 0 | 0,00 | 0,00 | 50,0 |
| SP3 | 45 °C | 44,18 | 16 | 26 | 0 | −0,82 | +0,82 | 63,9 |

As Figuras \ref{fig:sp1} a \ref{fig:sp3} mostram cada ensaio, com a PV, o SP, a faixa de acomodação e a potência u embaixo. A Figura \ref{fig:comparativa} mostra as três respostas juntas.

\begin{figure}[H]
\centering
\begin{minipage}[t]{0.49\textwidth}
\centering
\includegraphics[width=\linewidth]{figuras/resposta_sp1.png}
\caption{Resposta em SP1 = 35 °C.}
\label{fig:sp1}
\end{minipage}\hfill
\begin{minipage}[t]{0.49\textwidth}
\centering
\includegraphics[width=\linewidth]{figuras/resposta_sp2.png}
\caption{Resposta em SP2 = 40 °C.}
\label{fig:sp2}
\end{minipage}
\end{figure}

\begin{figure}[H]
\centering
\begin{minipage}[t]{0.49\textwidth}
\centering
\includegraphics[width=\linewidth]{figuras/resposta_sp3.png}
\caption{Resposta em SP3 = 45 °C.}
\label{fig:sp3}
\end{minipage}\hfill
\begin{minipage}[t]{0.49\textwidth}
\centering
\includegraphics[width=\linewidth]{figuras/resposta_comparativa.png}
\caption{As três respostas sobrepostas.}
\label{fig:comparativa}
\end{minipage}
\end{figure}

## Rejeição de perturbação

Com o sistema acomodado em SP2 = 40 °C, a porta foi aberta em k = 30, o que derruba a temperatura em 3 °C. O tempo de recuperação foi medido como o último instante, depois da queda, em que |PV − SP| passa de 2 % da queda (0,06 °C). Para comparar, a mesma queda foi aplicada na planta em malha aberta, com u fixo no valor de equilíbrio:

$$u = \frac{(SP - T_{amb})\,(1-a)}{b} = 50\ \%$$

A Figura \ref{fig:perturbacao} mostra as duas curvas. Em malha fechada, o controlador sobe a potência para 89 % logo depois da queda, e a temperatura volta à faixa em **7 s**. Em malha aberta, a temperatura volta sozinha, só pela dinâmica da planta, e leva **38 s** (≈ 4τ). E isso só acontece porque a potência fixa já era a certa para aquele clima. Se a perturbação fosse uma mudança de Tamb, a malha aberta nunca voltaria ao SP.

\begin{figure}[H]
\centering
\includegraphics[width=0.8\textwidth]{figuras/perturbacao.png}
\caption{Queda de 3 °C em SP2: malha fechada (fuzzy) contra malha aberta com u fixo em 50 \%.}
\label{fig:perturbacao}
\end{figure}

## Discussão

**Sem sobressinal, mas com erro em regime.** O Mp foi zero nos três SPs: a PV nunca passou do valor final y∞. Em SP1, porém, a PV termina 0,82 °C **acima** do SP. Isso não é sobressinal, é erro em regime. O Mp é medido em relação a y∞, e a PV sobe até 35,82 °C e fica lá, sem passar desse valor. A coluna "pico − SP" da Tabela \ref{tab:metricas} mostra essa diferença.

**Por que sobra erro em regime em SP1 e SP3.** O fuzzy PD não tem ação integral. Com e = 0 e Δe = 0, só a regra 13 dispara, e a saída é o centroide do termo M, 50 %. Essa potência só equilibra a planta em 40 °C, que foi o ponto de calibração (Seção 8). SP1 precisa de 33 % e SP3 de 67 %. Para a saída sair de 50 %, o erro precisa ficar diferente de zero: em SP1 a PV para 0,82 °C acima do SP, onde o termo PP puxa u para 36 %, e em SP3 para 0,82 °C abaixo, com u = 64 %. O sinal do erro troca entre SP1 e SP3 porque 50 % é potência demais para 35 °C e de menos para 45 °C. Os 0,82 °C ficam dentro da tolerância de ±1 °C do termo ZE.

**O ts cresce com o SP porque o degrau é maior.** Os três ensaios começam em 25 °C, então os degraus são de 10, 15 e 20 °C. Durante a subida, o erro fica saturado em MN e a temperatura sobe cerca de 1 °C por passo, porque nessa velocidade as regras 16 (MN, PP -> A) e 21 (MN, MP -> M) seguram a potência entre 50 e 70 %. Com a mesma velocidade, um degrau maior leva mais tempo: ts = 10, 15 e 26 s. Mesmo assim, todos acomodam antes dos ≈ 38 s da malha aberta.

**A ondulação de u nos primeiros passos é a ação derivativa.** No passo 0, a temperatura está parada e muito abaixo do SP, e a regra 11 dá 91 %. No passo seguinte, a temperatura sobe 2,7 °C de uma vez (Δe é MP), e a regra 21 (MN, MP -> M) derruba a saída para 50 %. Depois, u alterna entre a regra 16 (A) e a 21 (M) conforme Δe fica acima ou abaixo de 1,5 °C/passo. É essa ação derivativa que freia a subida antes do SP e evita o sobressinal (Figuras \ref{fig:sp1} a \ref{fig:sp3}).

**Como zerar o erro em regime.** Há duas opções: acrescentar uma terceira entrada com a integral do erro (fuzzy PI ou PID) ou trocar a saída absoluta por uma saída incremental (Δu), como sugerido na aula 10. Nos dois casos o erro é acumulado ao longo do tempo, e a potência de equilíbrio se desloca para o valor certo de cada SP.

**Controlador com MQTT.** O `controlador_mqtt.py` foi rodado nos três SPs ligado ao broker (`--ts 0.02 --passos 150`), gravando os ensaios em CSV. A diferença máxima de PV em relação à simulação offline foi de 0,005 °C, que é só o arredondamento da telemetria. Ou seja, o controlador com MQTT reproduz os resultados offline. Em outro teste, um cliente MQTT fez o papel do dashboard: recebeu as 200 telemetrias, o SP 45 enviado pelo broker foi aceito, os valores "abc" e "70" foram ignorados, e a perturbação de −3 °C chegou ao controlador.

**Versão embarcada.** O sketch do ESP32 reproduz esses mesmos ensaios com diferença máxima de 0,005 °C na PV (Seção 8.5).
