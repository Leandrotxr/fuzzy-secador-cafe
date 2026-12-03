# 4. Projeto do Controlador (Seção 4.4)

O controlador é um fuzzy PD do tipo Mamdani, com duas entradas e uma saída:

- **Erro:** $e[k] = PV[k] - SP$, em °C. Segue a convenção das aulas 10 e 11: erro negativo quer dizer que a temperatura está abaixo do set point e é preciso aquecer.
- **Variação do erro:** $\Delta e[k] = e[k] - e[k-1]$, em °C por passo. Com SP constante, $\Delta e = PV[k] - PV[k-1]$, então Δe negativo quer dizer que a temperatura está caindo.
- **Saída:** potência absoluta da resistência, u, de 0 a 100 %.

Os universos foram calculados a partir da planta. Para o erro, o pior caso é PVmín − SPmáx = 20 − 45 = −25 °C, e PVmáx − SPmín = 55 − 35 = 20 °C; o universo foi arredondado para ±25 °C, simétrico, como na aula 11. Para Δe, o máximo que a planta muda em um passo é b·100 = 3 °C, então o universo é ±3 °C/passo.

Quando o SP muda, o código recalcula e[k−1] com o SP novo. Sem isso, o primeiro Δe depois da troca seria igual ao degrau de SP (por exemplo, −5 °C), e o fuzzy reagiria a uma variação que a temperatura não teve.

# 5. Fuzzificação (Seção 4.5)

Cada variável tem 5 termos: muito negativo (MN), pouco negativo (PN), zero (ZE), pouco positivo (PP) e muito positivo (MP) nas entradas; muito baixa (MB), baixa (B), média (M), alta (A) e muito alta (MA) na saída. Os termos das pontas são trapézios abertos, para que valores no limite do universo tenham pertinência 1. Antes de fuzzificar, as entradas são limitadas ao universo.

Os termos centrais do erro são estreitos de propósito. Um universo de ±25 °C com termos distribuídos por igual deixaria o ZE com 10 °C de largura, e o controlador não distinguiria 38 °C de 40 °C. Por isso, fora de ±4 °C o erro já é MN ou MP, e o ZE vai só de −1 a +1 °C, que é a tolerância desejada.

Table: Parâmetros das funções de pertinência \label{tab:parametros}

| Variável | Termo | Tipo | Pontos |
| --- | --- | --- | --- |
| Erro (°C) | MN | trapézio | −25, −25, −4, −2 |
| Erro (°C) | PN | triângulo | −4, −2, 0 |
| Erro (°C) | ZE | triângulo | −1, 0, 1 |
| Erro (°C) | PP | triângulo | 0, 2, 4 |
| Erro (°C) | MP | trapézio | 2, 4, 25, 25 |
| Δe (°C/passo) | MN | trapézio | −3, −3, −2, −1 |
| Δe (°C/passo) | PN | triângulo | −2, −1, 0 |
| Δe (°C/passo) | ZE | triângulo | −1, 0, 1 |
| Δe (°C/passo) | PP | triângulo | 0, 1, 2 |
| Δe (°C/passo) | MP | trapézio | 1, 2, 3, 3 |
| Potência (%) | MB | trapézio | 0, 0, 10, 25 |
| Potência (%) | B | triângulo | 10, 30, 50 |
| Potência (%) | M | triângulo | 30, 50, 70 |
| Potência (%) | A | triângulo | 50, 70, 90 |
| Potência (%) | MA | trapézio | 75, 90, 100, 100 |

As Figuras \ref{fig:pert-erro} a \ref{fig:pert-u} mostram as funções da Tabela \ref{tab:parametros}, geradas por `python/graficos_pertinencia.py`. A Figura \ref{fig:pert-erro-zoom} amplia a região de −6 a +6 °C, onde ficam os termos centrais do erro.

\begin{figure}[H]
\centering
\begin{minipage}[t]{0.49\textwidth}
\centering
\includegraphics[width=\linewidth]{figuras/pertinencia_erro.png}
\caption{Funções de pertinência do erro.}
\label{fig:pert-erro}
\end{minipage}\hfill
\begin{minipage}[t]{0.49\textwidth}
\centering
\includegraphics[width=\linewidth]{figuras/pertinencia_erro_zoom.png}
\caption{Detalhe dos termos centrais do erro.}
\label{fig:pert-erro-zoom}
\end{minipage}
\end{figure}

\begin{figure}[H]
\centering
\begin{minipage}[t]{0.49\textwidth}
\centering
\includegraphics[width=\linewidth]{figuras/pertinencia_delta_erro.png}
\caption{Funções de pertinência da variação do erro.}
\label{fig:pert-de}
\end{minipage}\hfill
\begin{minipage}[t]{0.49\textwidth}
\centering
\includegraphics[width=\linewidth]{figuras/pertinencia_potencia.png}
\caption{Funções de pertinência da potência.}
\label{fig:pert-u}
\end{minipage}
\end{figure}

O script `fuzzy.py` verifica a cobertura: em qualquer ponto dos universos de e e Δe pelo menos um termo tem pertinência maior que zero, então sempre alguma regra dispara.

# 6. Base de Regras (Seção 4.6)

A Tabela \ref{tab:regras} mostra a base de regras. As linhas são os termos de Δe e as colunas, os termos do erro.

Table: Base de regras (25 regras) \label{tab:regras}

| Δe \\ erro | MN | PN | ZE | PP | MP |
| --- | --- | --- | --- | --- | --- |
| MN (caindo rápido) | MA | MA | A | M | M |
| PN (caindo devagar) | MA | A | M | M | B |
| ZE (estável) | MA | A | M | B | MB |
| PP (subindo devagar) | A | M | M | B | MB |
| MP (subindo rápido) | M | M | B | MB | MB |

A tabela segue os quatro quadrantes da aula 11:

1. **Erro negativo e Δe negativo** (abaixo do SP e esfriando): é o pior caso, então a potência é MA.
2. **Erro negativo e Δe positivo** (abaixo do SP, mas já esquentando): o sistema já está se corrigindo, então a potência cai para A ou M. É este quadrante que evita o sobressinal.
3. **Erro positivo e Δe negativo** (acima do SP, mas já esfriando): M ou B, deixa esfriar sem cortar o aquecimento de uma vez.
4. **Erro positivo e Δe positivo** (acima do SP e esquentando): MB, corta o aquecimento.

O centro da tabela (e = ZE, Δe = ZE) dá M, cujo centroide é 50 %. Esse é o motivo de a planta ter sido calibrada para precisar de 50 % no setpoint médio (Seção 8).

A primeira versão da tabela, com MA e MB vizinhos do centro, fazia a temperatura oscilar em torno do SP. Trocar esses termos por A e B e alargar o ZE de Δe para ±1 °C/passo deixou a resposta estável.

Muitas regras saem em M porque, no equilíbrio, os três SPs pedem de 33 a 67 % de potência, que é a região do termo M. Já |Δe| só passa de 2 °C/passo em situações extremas: o máximo que a planta muda em um passo é 3 °C/passo, e uma queda brusca da temperatura só acontece com a porta aberta. Por isso as linhas MN e MP de Δe tratam casos raros, em que a temperatura já está mudando rápido sozinha. A Tabela \ref{tab:justificativa} explica cada regra.

Table: Justificativa de cada regra \label{tab:justificativa}

| Nº | Erro | Δe | Saída | Justificativa |
| ---- | ----- | ----- | ------ | ------------------------------------------------------------- |
| 1 | MN | MN | MA | Muito abaixo e caindo rápido: é o pior caso. |
| 2 | PN | MN | MA | Abaixo e caindo rápido; no próximo passo o erro será grande. |
| 3 | ZE | MN | A | No SP, mas caindo rápido (porta aberta); sobe a potência antes de o erro aparecer. |
| 4 | PP | MN | M | Acima, mas caindo rápido; a queda já corrige, e M segura para a temperatura não passar para baixo do SP. |
| 5 | MP | MN | M | Muito acima e caindo mais de 2 °C/passo; chega ao SP em poucos passos, e M freia a queda (ação derivativa). |
| 6 | MN | PN | MA | Muito abaixo e caindo. |
| 7 | PN | PN | A | Pouco abaixo e caindo devagar; ação forte, mas sem MA porque o erro é pequeno. |
| 8 | ZE | PN | M | No SP com queda lenta; mantém o equilíbrio, e se a queda continuar o erro vira PN e a regra 7 assume. |
| 9 | PP | PN | M | Pouco acima e já descendo; deixa descer sem cortar o aquecimento. |
| 10 | MP | PN | B | Muito acima e descendo devagar; reduz para acelerar a descida, sem MB porque já desce. |
| 11 | MN | ZE | MA | Muito abaixo e parado. |
| 12 | PN | ZE | A | Pouco abaixo e parado. |
| 13 | ZE | ZE | M | No SP e estável; M (centroide de 50 %) é a potência de equilíbrio, por isso a planta foi calibrada para 50 % em 40 °C. |
| 14 | PP | ZE | B | Pouco acima e parado. |
| 15 | MP | ZE | MB | Muito acima e parado; corta o aquecimento. |
| 16 | MN | PP | A | Muito abaixo, mas já subindo; A em vez de MA porque a subida já acontece. |
| 17 | PN | PP | M | Pouco abaixo e subindo; mais potência faria a temperatura passar do SP. |
| 18 | ZE | PP | M | No SP com subida lenta; testada com B, a temperatura ficou oscilando cerca de 0,2 °C em SP3. |
| 19 | PP | PP | B | Pouco acima e subindo. |
| 20 | MP | PP | MB | Muito acima e subindo; corta o aquecimento. |
| 21 | MN | MP | M | Muito abaixo, mas subindo mais de 2 °C/passo; freia antes do SP. É a regra que mais segura o sobressinal. |
| 22 | PN | MP | M | Pouco abaixo e subindo rápido; chega ao SP no próximo passo. |
| 23 | ZE | MP | B | No SP e subindo rápido; passaria do SP. |
| 24 | PP | MP | MB | Acima e subindo rápido. |
| 25 | MP | MP | MB | Muito acima e subindo rápido. |

# 7. Inferência e Defuzzificação (Seção 4.7)

O fuzzy foi escrito do zero, só com numpy (`python/fuzzy.py`), sem skfuzzy:

1. **Fuzzificação:** calcula μ dos 5 termos de e e dos 5 de Δe.
2. **Ativação (E lógico):** força de cada regra = min(μe, μΔe).
3. **Implicação (min):** a curva do termo de saída é cortada na altura da força.
4. **Agregação (max):** as 25 curvas cortadas são juntadas pelo máximo ponto a ponto.
5. **Centroide:** com u discretizado de 0 a 100 % em passos de 0,1 % (1001 pontos),

   $$u^* = \frac{\sum_i \mu(u_i)\, u_i}{\sum_i \mu(u_i)}$$

   Se nenhuma regra disparar (área zero), a saída anterior é mantida.
6. **Saturação:** u* é limitado a 0–100 %.

**Exemplo resolvido** (saída de `python fuzzy.py`): secador em 39,4 °C com SP2 = 40 °C, subindo 0,2 °C/passo, ou seja, e = −0,6 °C e Δe = +0,2 °C/passo.

- μ(e): PN = 0,3; ZE = 0,4
- μ(Δe): ZE = 0,8; PP = 0,2

A Tabela \ref{tab:exemplo} mostra as regras que disparam nesse ponto.

Table: Regras ativas no exemplo resolvido \label{tab:exemplo}

| Regra | Força = min | Saída |
| --- | --- | --- |
| SE e é PN E Δe é ZE | min(0,3; 0,8) = 0,3 | A |
| SE e é ZE E Δe é ZE | min(0,4; 0,8) = 0,4 | M |
| SE e é PN E Δe é PP | min(0,3; 0,2) = 0,2 | M |
| SE e é ZE E Δe é PP | min(0,4; 0,2) = 0,2 | M |

A curva agregada é M cortada em 0,4 junto com A cortada em 0,3. O centroide dá **u* = 58,62 %**: um pouco acima dos 50 % de equilíbrio, porque a temperatura ainda está abaixo do SP, mas sem exagero, porque ela já está subindo.
