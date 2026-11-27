"""
simulacao.py — Malha fechada offline (sem MQTT), rápida e reproduzível.

Usa exatamente a mesma planta e o mesmo fuzzy do controlador MQTT, mas roda
sem esperar o tempo real. Serve para:
  * ajustar o projeto fuzzy antes de ligar o dashboard;
  * gerar os ensaios dos 3 set points em dados/ (sp1.csv, sp2.csv, sp3.csv)
    e o ensaio de perturbação (perturbacao.csv), usados pelo analise.py.

Protocolo (Prioridade 7): planta em repouso (T = Tamb = 25 °C), degrau de SP
em k = 0, 150 passos (~4x o tempo de acomodação da malha aberta).
"""

import csv
from pathlib import Path

from planta import Planta, SETPOINTS
from fuzzy import controlar

DADOS = Path(__file__).resolve().parent.parent / "dados"
CAMPOS = ["k", "pv", "sp", "e", "de", "u"]


def simular(sp, n_passos=150, t_inicial=None, perturbacoes=None, sp_inicial=None):
    """Roda a malha fechada e devolve uma lista de dicionários (uma linha por passo).

    perturbacoes: dict {k: delta_T}, aplicado na planta no início do passo k.
    sp_inicial: se dado, o laço começa acomodado nesse SP antes do degrau (não usado
                nos ensaios padrão, mas útil para testar trocas de SP).
    """
    perturbacoes = perturbacoes or {}
    planta = Planta() if t_inicial is None else Planta(t_inicial=t_inicial)
    e_anterior = planta.t - sp      # Δe = 0 no primeiro passo (sem pico falso)
    u = 0.0
    linhas = []
    for k in range(n_passos):
        if k in perturbacoes:
            planta.perturbar(perturbacoes[k])
        pv = planta.t                         # 1. leitura
        e = pv - sp                           #    erro
        de = e - e_anterior                   #    variação do erro
        u = controlar(e, de, u_anterior=u)    # 2-4. fuzzificação, inferência, centroide
        planta.passo(u)                       # 5. atuação
        linhas.append({"k": k, "pv": round(pv, 4), "sp": sp, "e": round(e, 4),
                       "de": round(de, 4), "u": round(u, 4)})
        e_anterior = e
    return linhas


def salvar_csv(linhas, caminho):
    with open(caminho, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        w.writerows(linhas)


def main():
    for i, (nome, sp) in enumerate(SETPOINTS.items(), start=1):
        linhas = simular(sp)
        salvar_csv(linhas, DADOS / f"sp{i}.csv")
        print(f"{nome} = {sp:.0f} °C -> dados/sp{i}.csv  "
              f"(PV final = {linhas[-1]['pv']:.2f} °C, u final = {linhas[-1]['u']:.1f} %)")

    # Rejeição de perturbação: parte acomodado em SP2 e "abre a porta" (-3 °C) em k = 30
    sp2 = SETPOINTS["SP2"]
    pert = simular(sp2, n_passos=120, t_inicial=sp2, perturbacoes={30: -3.0})
    salvar_csv(pert, DADOS / "perturbacao.csv")
    print("Perturbação de -3 °C em SP2 -> dados/perturbacao.csv")


if __name__ == "__main__":
    main()
