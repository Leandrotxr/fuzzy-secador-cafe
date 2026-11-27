# 10. Resultados e Análise (Seção 4.10)

> Resultados da simulação offline (`python simulacao.py` seguido de `python analise.py`). Quando os ensaios forem regravados pelo dashboard, rodar o `analise.py` de novo e atualizar a tabela.

**Protocolo:** planta em repouso (T = Tamb = 25 °C), degrau de SP em k = 0, 150 passos de Ts = 1 s, mesmas condições nos três SPs. Métricas da aula 05: y∞ = média dos últimos 10 % das amostras; tr de 10 a 90 % do degrau; ts = último instante fora de ±2 % de y∞; Mp normalizado pelo tamanho do degrau; ess = SP − y∞.

**Tabela 5 – Métricas nos três set points**

| SP | Valor | y∞ (°C) | tr (s) | ts (s) | Mp (%) | ess (°C) | u em regime (%) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SP1 | 35 °C | 35,82 | 7 | 8 | 0,0 | −0,82 | 36,1 |
| SP2 | 40 °C | 40,00 | 11 | 14 | 0,0 | 0,00 | 50,0 |
| SP3 | 45 °C | 44,18 | 16 | 22 | 0,0 | +0,82 | 63,9 |

Figuras: `figuras/resposta_sp1.png`, `resposta_sp2.png`, `resposta_sp3.png` (PV, SP, faixa de ±2 % e u) e `resposta_comparativa.png` (as três sobrepostas).

**Rejeição de perturbação:** com o sistema acomodado em SP2, a porta foi aberta em k = 30 (queda de 3 °C). O controlador elevou a potência e a temperatura voltou à faixa de ±2 % do SP em 3 s (`figuras/perturbacao.png`). Em malha aberta, a mesma queda levaria cerca de 4τ ≈ 38 s para se dissipar, e só porque a potência fixa já era a certa para aquele clima; se a perturbação fosse uma mudança de Tamb, a malha aberta nunca voltaria ao SP.

## Discussão

**Sem sobressinal.** Em nenhum dos três SPs a PV passou do set point. Isso vem dos quadrantes 2 e 3 da base de regras: quando a temperatura está abaixo do SP mas já subindo (Δe positivo), a saída cai de MA para A ou M antes de chegar ao SP.

**Erro em regime de 0,82 °C em SP1 e SP3, e zero em SP2.** O fuzzy PD não tem ação integral: com e = 0 e Δe = 0, ele sempre devolve o centroide do termo M, 50 %. A planta precisa de exatamente 50 % só em 40 °C (foi calibrada assim). Em SP1 ela precisa de 33 %, e o controlador só reduz a potência se houver um erro positivo sustentado, por isso a PV fica 0,82 °C acima do SP (u = 36 %). Em SP3 ela precisa de 67 %, e a PV fica 0,82 °C abaixo (u = 64 %). O sinal do erro troca entre SP1 e SP3 porque 50 % é potência demais para 35 °C e de menos para 45 °C. Isso é característica do controlador, não erro de projeto, e 0,82 °C está dentro da tolerância de ±1 °C do termo ZE.

**Tempo de acomodação cresce com o SP.** Os três ensaios começam em 25 °C, então SP3 tem um degrau de 20 °C contra 10 °C de SP1. Durante a subida, o erro fica saturado em MN e a potência fica entre 50 e 75 % (depois de um pico inicial de 91 %, Figura `resposta_comparativa.png`), então o degrau maior simplesmente leva mais tempo. Mesmo assim, todos acomodam em menos que os ≈ 38 s da malha aberta.

**Como zerar o erro em regime:** acrescentar uma terceira entrada com a integral do erro (fuzzy PI ou PID) ou trocar a saída absoluta por uma saída incremental (Δu), como sugerido na aula 10. As duas opções acumulam o erro ao longo do tempo e deslocam a potência de equilíbrio para o valor certo de cada SP.
