# 12. Conclusão

O controlador fuzzy PD manteve a temperatura do ar de secagem nos três set points sem sobressinal. Os tempos de acomodação foram de 10, 15 e 26 s, todos menores que os ≈ 38 s da planta em malha aberta. Na abertura da porta, a temperatura voltou ao SP em 7 s, contra 38 s em malha aberta, que é a principal vantagem da realimentação para o secador. O mesmo controlador foi implementado em Python, com MQTT e dashboard no Node-RED, e em C++ para o ESP32, e as duas versões dão os mesmos resultados.

A principal limitação é o erro em regime de 0,82 °C em SP1 e SP3. Ele vem de o fuzzy PD não ter ação integral: no centro da tabela de regras a saída é sempre 50 %, que só equilibra a planta em 40 °C. O erro fica dentro da tolerância de ±1 °C, mas aparece em qualquer SP longe do ponto de calibração. Outra limitação é que a planta é simulada, com parâmetros escolhidos pelo método do setpoint médio e não medidos em um secador real.

Como melhorias, o erro em regime pode ser zerado com um fuzzy PI ou PID (terceira entrada com a integral do erro) ou com saída incremental (Δu). Com um secador real, seria preciso medir a e b com ensaios de degrau, trocar o sensor simulado pelo DS18B20 e o LED pelo relé de estado sólido, e incluir a variação da temperatura externa nos testes.
