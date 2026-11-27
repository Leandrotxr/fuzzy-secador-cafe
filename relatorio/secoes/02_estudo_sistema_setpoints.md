# 2. Estudo do Sistema (Seção 4.2)

A Tabela 1 resume as variáveis do secador e suas faixas.

**Tabela 1 – Variáveis do sistema**

| Variável | Papel | Faixa | Unidade |
| --- | --- | --- | --- |
| Temperatura do ar de secagem | Controlada (PV) | 20 a 55 | °C |
| Potência da resistência | Manipulada (u) | 0 a 100 | % |
| Temperatura externa (Tamb) | Perturbação | 15 a 30 (nominal 25) | °C |
| Abertura da porta / carga de café úmido | Perturbação | queda de 3 a 5 | °C |
| Erro e = PV − SP | Entrada do fuzzy | −25 a +25 | °C |
| Variação do erro Δe | Entrada do fuzzy | −3 a +3 | °C/passo |

A faixa da PV vai de 20 °C (madrugada fria com a resistência desligada) a 55 °C, que é a temperatura máxima que a resistência consegue sustentar com potência total (ver Seção 8). A faixa de Δe foi tirada da própria planta: em um passo, a resistência a 100 % aquece no máximo b·100 = 3 °C.

A Figura 1 mostra a malha fechada. O set point entra no somador, que calcula o erro e = PV − SP. O controlador fuzzy recebe o erro e sua variação e calcula a potência u. O relé de estado sólido aplica essa potência na resistência, que aquece o ar do secador. O sensor DS18B20 mede a temperatura e fecha a realimentação. As perturbações (ar externo, porta, café úmido) entram direto no processo.

**Figura 1 – Diagrama de blocos da malha** _(desenhar no draw.io: SP → Σ → Fuzzy PD → Relé/Resistência → Secador → PV, com Sensor na realimentação e Perturbação entrando no Secador)_

# 3. Set Points (Seção 4.3)

| Set point | Valor | Justificativa |
| --- | --- | --- |
| SP1 | 35 °C | recomendado para cafés naturais especiais (BORÉM et al., 2018); secagem lenta |
| SP2 | 40 °C | ponto intermediário e setpoint médio usado na calibração da planta |
| SP3 | 45 °C | limite superior; acima dele predominam danos térmicos ao grão |

Os três valores ficam dentro da faixa de 25 a 55 °C que a planta alcança, com folga nos dois sentidos: o controlador consegue tanto aquecer quanto deixar esfriar em todos eles (Seção 8).
