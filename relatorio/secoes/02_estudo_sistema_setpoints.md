# 2. Estudo do Sistema (Seção 4.2)

A Tabela \ref{tab:variaveis} resume as variáveis do secador e suas faixas.

Table: Variáveis do sistema \label{tab:variaveis}

| Variável | Papel | Faixa | Unidade |
| --- | --- | --- | --- |
| Temperatura do ar de secagem | Controlada (PV) | 20 a 55 | °C |
| Potência da resistência | Manipulada (u) | 0 a 100 | % |
| Temperatura externa (Tamb) | Perturbação | 15 a 30 (nominal 25) | °C |
| Abertura da porta / carga de café úmido | Perturbação | queda de 3 a 5 | °C |
| Erro e = PV − SP | Entrada do fuzzy | −25 a +25 | °C |
| Variação do erro Δe | Entrada do fuzzy | −3 a +3 | °C/passo |

A faixa da PV vai de 20 °C (madrugada fria com a resistência desligada) a 55 °C, que é a temperatura máxima que a resistência consegue sustentar com potência total (ver Seção 8). A faixa de Δe foi tirada da própria planta: em um passo, a resistência a 100 % aquece no máximo b·100 = 3 °C.

A Figura \ref{fig:blocos} mostra a malha fechada. O somador compara a temperatura medida com o set point e calcula o erro e = PV − SP. Por isso, no somador, o SP entra com sinal "−" e a realimentação com "+". O controlador fuzzy PD recebe o erro e a variação do erro, Δe = e[k] − e[k−1], e calcula a potência u, de 0 a 100 %. O atuador é um relé de estado sólido acionado por PWM, que liga a resistência pela fração u de cada período e aquece o ar do secador. O sensor DS18B20 mede a temperatura do ar e fecha a realimentação. As perturbações (ar externo, porta aberta e café úmido) entram direto no processo: o controlador não as mede, só percebe o efeito delas na temperatura e corrige a potência.

\begin{figure}[H]
\centering
\includegraphics[width=\textwidth]{figuras/diagrama_blocos.png}
\caption{Diagrama de blocos da malha fechada do secador (gerado por \texttt{python/diagrama\_blocos.py}).}
\label{fig:blocos}
\end{figure}

# 3. Set Points (Seção 4.3)

A Tabela \ref{tab:setpoints} mostra os três set points escolhidos.

Table: Set points e justificativa \label{tab:setpoints}

| Set point | Valor | Justificativa |
| ---------- | -------- | ------------------------------------------------------------ |
| SP1 | 35 °C | recomendado para cafés naturais especiais (BORÉM et al., 2018); secagem lenta |
| SP2 | 40 °C | ponto intermediário e setpoint médio usado na calibração da planta |
| SP3 | 45 °C | limite superior; acima dele predominam danos térmicos ao grão |

Os três valores ficam dentro da faixa de 25 a 55 °C que a planta alcança, com folga nos dois sentidos: o controlador consegue tanto aquecer quanto deixar esfriar em todos eles (Seção 8).
