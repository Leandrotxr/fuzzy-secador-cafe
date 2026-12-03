"""
controlador_mqtt.py — Laço de controle em tempo real com MQTT (Seções 4.8 e 4.8.1).

A malha fecha inteira aqui dentro (planta simulada + fuzzy). O dashboard só
recebe a telemetria e publica set point e perturbação pelo broker, então o
controle continua funcionando mesmo se o Node-RED cair.

Tópicos (prefixo configurável, padrão c213/secador-cafe):
    <prefixo>/telemetria   publica  JSON {k, pv, sp, e, de, u} a cada passo
    <prefixo>/setpoint     assina   número do SP ativo (ex.: 45)
    <prefixo>/perturbacao  assina   degrau de temperatura (ex.: -3 = porta aberta)

Exemplos:
    python controlador_mqtt.py                         # Ts = 1 s, SP1, broker HiveMQ
    python controlador_mqtt.py --ts 0.2 --sp 40        # acelerado para a demo
    python controlador_mqtt.py --gravar ../dados/ensaio.csv --passos 150
"""

import argparse
import csv
import json
import threading
import time

import paho.mqtt.client as mqtt

from planta import Planta
from fuzzy import fuzzificar, inferir, defuzzificar, UNIVERSO_U


class Controlador:
    """Guarda o estado da malha. O callback MQTT roda em outra thread, por isso
    as mudanças de SP/perturbação passam por um lock."""

    def __init__(self, sp_inicial):
        self.planta = Planta()            # parte de Tamb = 25 °C
        self.sp = sp_inicial
        self.e_anterior = self.planta.t - self.sp
        self.u = 0.0
        self.k = 0
        self.lock = threading.Lock()

    # --- chamados pelo callback MQTT ------------------------------------
    def novo_setpoint(self, sp):
        with self.lock:
            self.sp = sp
            # Recalcula e_anterior com o SP novo: senão Δe = ΔSP num só passo
            # e o fuzzy veria uma "variação" que a temperatura não teve.
            self.e_anterior = self.planta.t - self.sp

    def perturbar(self, delta):
        with self.lock:
            self.planta.perturbar(delta)

    # --- etapas do laço (uma função por etapa, como no ESP32) -----------
    def ler_sensor(self):
        """Leitura: na simulação o 'sensor' é o próprio estado da planta."""
        return self.planta.t

    def controlar(self, e, de):
        """Fuzzificação -> inferência -> defuzzificação (centroide).
        Se nenhuma regra disparar, o centroide mantém a saída anterior.
        A saída é saturada em 0–100 %."""
        mu_e, mu_de = fuzzificar(e, de)
        agregado, _ = inferir(mu_e, mu_de)
        u = defuzzificar(agregado, u_anterior=self.u)
        return min(max(u, UNIVERSO_U[0]), UNIVERSO_U[1])

    def atuar(self, u):
        """Atuação: um passo da planta. Na planta real seria o PWM no relé SSR."""
        self.planta.passo(u)

    @staticmethod
    def publicar(cliente, topico, amostra):
        """Publicação da telemetria em JSON {k, pv, sp, e, de, u}."""
        cliente.publish(topico, json.dumps(amostra))

    def passo(self):
        """Um período de amostragem: lê, controla e atua. Devolve a amostra,
        que o laço principal publica com publicar() fora do lock."""
        with self.lock:
            pv = self.ler_sensor()
            e = pv - self.sp                  # erro
            de = e - self.e_anterior          # variação do erro
            u = self.controlar(e, de)
            self.atuar(u)
            amostra = {"k": self.k, "pv": round(pv, 2), "sp": self.sp,
                       "e": round(e, 2), "de": round(de, 3), "u": round(u, 2)}
            self.e_anterior, self.u, self.k = e, u, self.k + 1
        return amostra


def main():
    p = argparse.ArgumentParser(description="Controlador fuzzy do secador de café via MQTT")
    p.add_argument("--broker", default="broker.hivemq.com")
    p.add_argument("--porta", type=int, default=1883)
    p.add_argument("--prefixo", default="c213/secador-cafe",
                   help="prefixo dos tópicos MQTT (o mesmo do flows.json)")
    p.add_argument("--sp", type=float, default=35.0, help="set point inicial (°C)")
    p.add_argument("--ts", type=float, default=1.0,
                   help="período real entre passos em segundos (a planta sempre usa Ts = 1 s)")
    p.add_argument("--passos", type=int, default=0, help="0 = roda até Ctrl+C")
    p.add_argument("--gravar", help="caminho de um CSV para gravar o ensaio")
    args = p.parse_args()

    ctrl = Controlador(args.sp)
    topico_tel = f"{args.prefixo}/telemetria"
    topico_sp = f"{args.prefixo}/setpoint"
    topico_pert = f"{args.prefixo}/perturbacao"

    def ao_conectar(cliente, userdata, flags, reason_code, properties):
        print(f"Conectado a {args.broker} ({reason_code}). Assinando {topico_sp} e {topico_pert}")
        # Assina aqui (e não só uma vez) para reassinar após uma reconexão
        cliente.subscribe([(topico_sp, 0), (topico_pert, 0)])

    def ao_receber(cliente, userdata, msg):
        try:
            valor = float(msg.payload.decode().strip())
        except ValueError:
            print(f"Ignorado payload inválido em {msg.topic}: {msg.payload!r}")
            return
        if msg.topic == topico_sp:
            if not 20.0 <= valor <= 55.0:     # fora da faixa física da planta
                print(f"SP {valor} fora da faixa 20–55 °C, ignorado")
                return
            ctrl.novo_setpoint(valor)
            print(f"-> novo set point: {valor:.1f} °C")
        elif msg.topic == topico_pert:
            ctrl.perturbar(valor)
            print(f"-> perturbação: {valor:+.1f} °C")

    cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    cliente.on_connect = ao_conectar
    cliente.on_message = ao_receber
    cliente.connect(args.broker, args.porta, keepalive=30)
    cliente.loop_start()                      # rede em thread separada

    arquivo = open(args.gravar, "w", newline="") if args.gravar else None
    escritor = None
    if arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=["k", "pv", "sp", "e", "de", "u"])
        escritor.writeheader()

    try:
        proximo = time.monotonic()
        while args.passos == 0 or ctrl.k < args.passos:
            amostra = ctrl.passo()
            ctrl.publicar(cliente, topico_tel, amostra)         # publicação
            if escritor:
                escritor.writerow(amostra)
            print(f"k={amostra['k']:4d}  PV={amostra['pv']:6.2f} °C  SP={amostra['sp']:5.1f}  "
                  f"e={amostra['e']:+6.2f}  Δe={amostra['de']:+6.3f}  u={amostra['u']:6.2f} %")
            # Período fixo sem acumular atraso (equivalente ao millis() do ESP32)
            proximo += args.ts
            time.sleep(max(0.0, proximo - time.monotonic()))
    except KeyboardInterrupt:
        print("\nEncerrado pelo usuário.")
    finally:
        if arquivo:
            arquivo.close()
            print(f"Ensaio gravado em {args.gravar}")
        cliente.loop_stop()
        cliente.disconnect()


if __name__ == "__main__":
    main()
