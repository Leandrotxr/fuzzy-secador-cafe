# 4. Projeto do Controlador (Seção 4.4)

O controlador é um fuzzy PD do tipo Mamdani, com duas entradas e uma saída:

- **Erro:** e[k] = PV[k] − SP, em °C. Segue a convenção das aulas 10 e 11: erro negativo quer dizer que a temperatura está abaixo do set point e é preciso aquecer.
- **Variação do erro:** Δe[k] = e[k] − e[k−1], em °C por passo. Com SP constante, Δe = PV[k] − PV[k−1], então Δe negativo quer dizer que a temperatura está caindo.
- **Saída:** potência absoluta da resistência, u, de 0 a 100 %.

Os universos foram calculados a partir da planta. Para o erro, o pior caso é PVmín − SPmáx = 20 − 45 = −25 °C, e PVmáx − SPmín = 55 − 35 = 20 °C; o universo foi arredondado para ±25 °C, simétrico, como na aula 11. Para Δe, o máximo que a planta muda em um passo é b·100 = 3 °C, então o universo é ±3 °C/passo.

Quando o SP muda, o código recalcula e[k−1] com o SP novo. Sem isso, o primeiro Δe depois da troca seria igual ao degrau de SP (por exemplo, −5 °C), e o fuzzy reagiria a uma variação que a temperatura não teve.

# 5. Fuzzificação (Seção 4.5)

Cada variável tem 5 termos: muito negativo (MN), pouco negativo (PN), zero (ZE), pouco positivo (PP) e muito positivo (MP) nas entradas; muito baixa (MB), baixa (B), média (M), alta (A) e muito alta (MA) na saída. Os termos das pontas são trapézios abertos, para que valores no limite do universo tenham pertinência 1. Antes de fuzzificar, as entradas são limitadas ao universo.

Os termos centrais do erro são estreitos de propósito. Um universo de ±25 °C com termos distribuídos por igual deixaria o ZE com 10 °C de largura, e o controlador não distinguiria 38 °C de 40 °C. Por isso, fora de ±4 °C o erro já é MN ou MP, e o ZE vai só de −1 a +1 °C, que é a tolerância desejada.

**Tabela 2 – Parâmetros das funções de pertinência**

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

Figuras: `figuras/pertinencia_erro.png` (com detalhe em `pertinencia_erro_zoom.png`), `figuras/pertinencia_delta_erro.png` e `figuras/pertinencia_potencia.png`, geradas por `python/graficos_pertinencia.py`.

O script `fuzzy.py` verifica a cobertura: em qualquer ponto dos universos de e e Δe pelo menos um termo tem pertinência maior que zero, então sempre alguma regra dispara.

# 6. Base de Regras (Seção 4.6)

Linhas = Δe, colunas = erro.

**Tabela 3 – Base de regras (25 regras)**

| Δe \ erro | MN | PN | ZE | PP | MP |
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

# 7. Inferência e Defuzzificação (Seção 4.7)

O fuzzy foi escrito do zero, só com numpy (`python/fuzzy.py`), sem skfuzzy:

1. **Fuzzificação:** calcula μ dos 5 termos de e e dos 5 de Δe.
2. **Ativação (E lógico):** força de cada regra = min(μe, μΔe).
3. **Implicação (min):** a curva do termo de saída é cortada na altura da força.
4. **Agregação (max):** as 25 curvas cortadas são juntadas pelo máximo ponto a ponto.
5. **Centroide:** com u discretizado de 0 a 100 % em passos de 0,1 %,

   u* = Σ μ(u)·u / Σ μ(u)

   Se nenhuma regra disparar (área zero), a saída anterior é mantida.
6. **Saturação:** u* é limitado a 0–100 %.

**Exemplo resolvido** (saída de `python fuzzy.py`): secador em 39,4 °C com SP2 = 40 °C, subindo 0,2 °C/passo, ou seja, e = −0,6 °C e Δe = +0,2 °C/passo.

- μ(e): PN = 0,3; ZE = 0,4
- μ(Δe): ZE = 0,8; PP = 0,2

| Regra | Força = min | Saída |
| --- | --- | --- |
| SE e é PN E Δe é ZE | min(0,3; 0,8) = 0,3 | A |
| SE e é ZE E Δe é ZE | min(0,4; 0,8) = 0,4 | M |
| SE e é PN E Δe é PP | min(0,3; 0,2) = 0,2 | M |
| SE e é ZE E Δe é PP | min(0,4; 0,2) = 0,2 | M |

A curva agregada é M cortada em 0,4 junto com A cortada em 0,3. O centroide dá **u* = 58,62 %**: um pouco acima dos 50 % de equilíbrio, porque a temperatura ainda está abaixo do SP, mas sem exagero, porque ela já está subindo.

**Validação com o exemplo da aula 11** _(pendente)_: aplicar as funções de pertinência exatas do slide em SP = 20 °C, PV = 18,3 °C, PV anterior = 19,7 °C e conferir se o código dá 90,53 %. As funções `fuzzificar` e `inferir` aceitam termos e regras como parâmetro justamente para esse teste.
