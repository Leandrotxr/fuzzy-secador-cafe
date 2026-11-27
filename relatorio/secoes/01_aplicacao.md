# 1. Escolha da Aplicação (Seção 4.1)

**Controle fuzzy da temperatura do ar de secagem em um secador mecânico de café.**

No Sul de Minas, região do Inatel, a secagem é uma das etapas pós-colheita que mais pesam na qualidade da bebida. No secador, um ventilador força ar aquecido por uma resistência elétrica através da massa de grãos. A variável controlada é a temperatura do ar na entrada da câmara (faixa de 20 a 55 °C), medida por um sensor DS18B20. A variável manipulada é a potência da resistência (0 a 100%), acionada por um relé de estado sólido com PWM. As perturbações são a temperatura do ar externo (15 a 30 °C ao longo do dia), a abertura da porta para revolver ou carregar os grãos e a entrada de café úmido, que absorve calor.

A temperatura precisa ficar num valor definido. Um estudo da UFLA recomenda 35 °C para cafés naturais especiais e mostra que a 45 °C predominam danos térmicos (BORÉM et al., 2018). Temperaturas mais altas secam mais rápido, por isso o produtor escolhe o ponto pelo tipo de café. Os set points são SP1 = 35 °C (café especial, secagem lenta), SP2 = 40 °C (intermediário) e SP3 = 45 °C (limite superior, secagem mais rápida de café comum).

É um problema de controle porque a mesma potência fixa leva a temperaturas diferentes quando o clima muda ou a porta é aberta. Em malha aberta, ninguém percebe o desvio. Com realimentação, o sensor mede a temperatura, o controlador compara com o set point e corrige a potência, mantendo o ar na faixa que preserva a qualidade do café. O controlador será fuzzy PD, com o erro e a variação do erro como entradas, e a planta será simulada por um modelo térmico de primeira ordem.

## Referência

BORÉM, F. M.; ISQUIERDO, E. P.; ALVES, G. E.; RIBEIRO, D. E.; SIQUEIRA, V. C.; TAVEIRA, J. H. S. Quality of natural coffee dried under different temperatures and drying rates. *Coffee Science*, 2018. Disponível em: https://educapes.capes.gov.br/handle/capes/1138524
