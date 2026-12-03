# 11. Explicação da Planta (Seção 4.11)

A planta simulada é

$$T[k] = a\,T[k-1] + b\,u[k] + (1-a)\,T_{amb}$$

com a = 0,90, b = 0,03, Tamb = 25 °C e Ts = 1 s. Cada termo tem um significado físico:

- **a·T[k−1] (a = 0,90): inércia térmica.** O ar, as chapas do secador e a massa de grãos guardam calor, então a temperatura não muda de uma vez. A cada passo, a câmara mantém 90 % do estado anterior. Comparando com a resposta de primeira ordem amostrada, $a = e^{-\frac{T_s}{\tau}}$, a constante de tempo é

  $$\tau = -\frac{T_s}{\ln a} = -\frac{1}{\ln 0{,}90} \approx 9{,}5\ \text{s}$$

  e a acomodação em malha aberta fica em torno de 4τ ≈ 38 s (Figura \ref{fig:malha-aberta}). Quanto mais perto de 1 for o a, mais lento é o secador.

- **b·u[k] (b = 0,03): calor da resistência.** É a energia que a resistência injeta no ar a cada passo: 0,03 °C por passo para cada 1 % de potência. Com 100 %, a resistência aquece no máximo 3 °C em um passo, e foi daí que saiu o universo de ±3 °C/passo de Δe.

- **(1 − a)·Tamb: perda para o ar externo.** Juntando esse termo com o primeiro, a equação fica

  $$T[k] - T[k-1] = -(1-a)\,\big(T[k-1] - T_{amb}\big) + b\,u[k]$$

  O primeiro termo da direita é a lei de resfriamento de Newton: o secador perde calor para fora proporcionalmente à diferença entre a temperatura dele e a do ar externo. Sem aquecimento (u = 0), a temperatura cai exponencialmente até Tamb.

- **Ganho estático K.** Em regime, T[k] = T[k−1] = T∞, e

  $$K = \frac{b}{1-a} = \frac{0{,}03}{0{,}10} = 0{,}3\ \text{°C/\%}$$

  Cada 10 % de potência a mais sobe a temperatura de regime em 3 °C. É o K da função de transferência $\frac{K}{\tau s + 1}$ da aula 04.

- **Perturbação.** A abertura da porta é simulada somando −3 °C direto à temperatura da planta (`Planta.perturbar` no Python e o callback do tópico `perturbacao` no ESP32). Ela entra no estado, e não na potência, como na Figura \ref{fig:blocos}: o controlador não vê a porta, só a queda de temperatura. Uma mudança no clima pode ser simulada alterando Tamb, o que muda a temperatura de regime para a mesma potência.
