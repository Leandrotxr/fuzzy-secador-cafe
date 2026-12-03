\begin{titlepage}
\centering
{\large Instituto Nacional de Telecomunicações -- Inatel\par}
\vspace{0.5cm}
{\large C213 -- Sistemas Embarcados\par}
\vspace{5cm}
{\LARGE\bfseries Controle Fuzzy da Temperatura de um Secador de Café\par}
\vspace{1.5cm}
{\large Trabalho Final\par}
\vspace{4cm}
{\large Leandro Teixeira Ambrósio\par}
\vspace{0.2cm}
{\large Luiz Augusto Moreira Barbosa\par}
\vspace{0.2cm}
{\large Pedro Paulo de Paiva Junqueira\par}
\vspace{2cm}
{\large Prof. Samuel Baraldi Mafra\par}
\vfill
{\large Santa Rita do Sapucaí\par}
{\large dezembro de 2026\par}
\end{titlepage}

Repositório: <https://github.com/Leandrotxr/fuzzy-secador-cafe>

Vídeo da apresentação: LINK_DO_VIDEO

# Resumo

Este trabalho controla a temperatura do ar de secagem de um secador mecânico de café com um controlador fuzzy PD do tipo Mamdani, escrito do zero, sem a biblioteca skfuzzy. As entradas são o erro e a variação do erro, e a saída é a potência da resistência, de 0 a 100 %. A planta é um modelo térmico de primeira ordem calibrado pelo método do setpoint médio (a = 0,90 e b = 0,03, com τ ≈ 9,5 s). O controlador roda em Python, com a planta simulada, comunicação MQTT e dashboard no Node-RED, e também em C++ para o ESP32 no simulador Wokwi. Nos set points de 35, 40 e 45 °C, a temperatura acomodou em 10, 15 e 26 s, sem sobressinal. Sobra um erro em regime de 0,82 °C em 35 e 45 °C, porque o fuzzy PD não tem ação integral. Depois de uma queda de 3 °C (porta aberta), a temperatura voltou ao set point em 7 s, contra 38 s em malha aberta. A versão do ESP32, testada no PC, reproduz os ensaios do Python com diferença máxima de 0,005 °C.

\newpage
