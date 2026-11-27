"""
analise.py — Métricas e gráficos dos ensaios (Seção 4.10).

Lê dados/sp1.csv, sp2.csv, sp3.csv (e perturbacao.csv, se existir) — gerados
pelo simulacao.py ou gravados pelo controlador_mqtt.py — e calcula, com as
definições da aula 05:

    y∞  = média dos últimos 10 % das amostras
    tr  = tempo de subida de 10 % a 90 % do degrau (y0 -> y∞)
    ts  = último instante fora da faixa de ±2 % em torno de y∞
    Mp  = (pico - y∞) / (y∞ - y0) · 100   (normalizado pelo degrau)
    ess = SP - y∞

Uso: python analise.py [pasta_dos_csv]
"""

import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

RAIZ = Path(__file__).resolve().parent.parent
FIGURAS = RAIZ / "relatorio" / "figuras"
TS = 1.0   # período de amostragem (s)


def ler_csv(caminho):
    with open(caminho) as f:
        linhas = list(csv.DictReader(f))
    return {c: np.array([float(l[c]) for l in linhas]) for c in linhas[0]}


def metricas(pv, sp, u, faixa=0.02):
    """Calcula as métricas de resposta ao degrau a partir da série de PV."""
    n = len(pv)
    y0 = pv[0]
    y_inf = pv[-max(1, n // 10):].mean()
    degrau = y_inf - y0
    t = np.arange(n) * TS

    # Tempo de subida 10 % -> 90 % (primeiro cruzamento de cada nível)
    def primeiro(nivel):
        idx = np.where((pv - y0) / degrau >= nivel)[0]
        return t[idx[0]] if len(idx) else np.nan
    tr = primeiro(0.9) - primeiro(0.1)

    # Tempo de acomodação: último instante com |PV - y∞| > 2 % de y∞
    fora = np.where(np.abs(pv - y_inf) > faixa * abs(y_inf))[0]
    ts = t[fora[-1] + 1] if len(fora) and fora[-1] + 1 < n else (0.0 if not len(fora) else np.nan)

    pico = pv.max() if degrau > 0 else pv.min()
    mp = max(0.0, (pico - y_inf) / degrau * 100)

    return {"SP": sp, "y0": y0, "y_inf": y_inf, "tr": tr, "ts": ts, "Mp": mp,
            "ess": sp - y_inf, "u_regime": u[-max(1, n // 10):].mean()}


def grafico_individual(nome, d, m):
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharex=True,
                                   gridspec_kw={"height_ratios": [2, 1]})
    t = d["k"] * TS
    ax1.plot(t, d["pv"], lw=2, label="PV (temperatura)")
    ax1.plot(t, d["sp"], "k--", lw=1, label="SP")
    ax1.fill_between(t, m["y_inf"] * 0.98, m["y_inf"] * 1.02, color="gray",
                     alpha=0.2, label="faixa ±2 % de y∞")
    if not np.isnan(m["ts"]):
        ax1.axvline(m["ts"], color="tab:red", ls=":", lw=1)
        ax1.text(m["ts"] + 1, d["pv"].min() + 1, f"ts = {m['ts']:.0f} s", color="tab:red")
    ax1.set_ylabel("Temperatura (°C)")
    ax1.set_title(f"{nome}: resposta ao degrau (SP = {m['SP']:.0f} °C, "
                  f"ess = {m['ess']:+.2f} °C, Mp = {m['Mp']:.1f} %)")
    ax1.grid(alpha=0.3)
    ax1.legend(loc="lower right", fontsize=8)

    ax2.plot(t, d["u"], color="tab:orange", lw=2)
    ax2.set_ylabel("Potência u (%)")
    ax2.set_xlabel("Tempo (s)")
    ax2.set_ylim(-5, 105)
    ax2.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIGURAS / f"resposta_{nome.lower()}.png", dpi=150)
    plt.close(fig)


def grafico_comparativo(ensaios):
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharex=True,
                                   gridspec_kw={"height_ratios": [2, 1]})
    for (nome, d, _), cor in zip(ensaios, ["tab:blue", "tab:green", "tab:red"]):
        t = d["k"] * TS
        ax1.plot(t, d["pv"], color=cor, lw=2, label=f"{nome} (SP = {d['sp'][0]:.0f} °C)")
        ax1.plot(t, d["sp"], color=cor, ls="--", lw=0.8)
        ax2.plot(t, d["u"], color=cor, lw=1.5)
    ax1.set_ylabel("Temperatura (°C)")
    ax1.set_title("Respostas nos três set points (partindo de 25 °C)")
    ax1.grid(alpha=0.3)
    ax1.legend(loc="lower right")
    ax2.set_ylabel("Potência u (%)")
    ax2.set_xlabel("Tempo (s)")
    ax2.set_ylim(-5, 105)
    ax2.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIGURAS / "resposta_comparativa.png", dpi=150)
    plt.close(fig)


def analisar_perturbacao(d):
    """Ensaio de rejeição: tempo para voltar a ±2 % do SP após a queda."""
    k_pert = int(np.argmax(np.diff(d["pv"]) < -1.0)) + 1   # passo em que a PV despencou
    sp = d["sp"][0]
    pv = d["pv"][k_pert:]
    queda = sp - pv.min()
    dentro = np.abs(pv - sp) <= 0.02 * sp
    # primeiro instante a partir do qual a PV fica dentro da faixa até o fim
    fora = np.where(~dentro)[0]
    t_rec = (fora[-1] + 1) * TS if len(fora) else 0.0

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 5.5), sharex=True,
                                   gridspec_kw={"height_ratios": [2, 1]})
    t = d["k"] * TS
    ax1.plot(t, d["pv"], lw=2, label="PV")
    ax1.plot(t, d["sp"], "k--", lw=1, label="SP")
    ax1.fill_between(t, sp * 0.98, sp * 1.02, color="gray", alpha=0.2, label="±2 % do SP")
    ax1.annotate("porta aberta (−3 °C)", xy=(k_pert * TS, d["pv"][k_pert]),
                 xytext=(k_pert * TS + 15, d["pv"][k_pert] - 0.5),
                 arrowprops=dict(arrowstyle="->"))
    ax1.set_ylabel("Temperatura (°C)")
    ax1.set_title(f"Rejeição de perturbação em SP = {sp:.0f} °C "
                  f"(recupera em {t_rec:.0f} s)")
    ax1.grid(alpha=0.3)
    ax1.legend(loc="lower right", fontsize=8)
    ax2.plot(t, d["u"], color="tab:orange", lw=2)
    ax2.set_ylabel("Potência u (%)")
    ax2.set_xlabel("Tempo (s)")
    ax2.set_ylim(-5, 105)
    ax2.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIGURAS / "perturbacao.png", dpi=150)
    plt.close(fig)
    return queda, t_rec, k_pert


def main():
    pasta = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "dados"
    ensaios = []
    for i in (1, 2, 3):
        caminho = pasta / f"sp{i}.csv"
        if not caminho.exists():
            print(f"(faltando {caminho.name}, pulando)")
            continue
        d = ler_csv(caminho)
        m = metricas(d["pv"], d["sp"][0], d["u"])
        ensaios.append((f"SP{i}", d, m))
        grafico_individual(f"SP{i}", d, m)

    print("| SP | SP (°C) | y∞ (°C) | tr (s) | ts (s) | Mp (%) | ess (°C) | u regime (%) |")
    print("|----|---------|---------|--------|--------|--------|----------|--------------|")
    for nome, _, m in ensaios:
        print(f"| {nome} | {m['SP']:.0f} | {m['y_inf']:.2f} | {m['tr']:.0f} | "
              f"{m['ts']:.0f} | {m['Mp']:.1f} | {m['ess']:+.2f} | {m['u_regime']:.1f} |")

    if len(ensaios) == 3:
        grafico_comparativo(ensaios)

    caminho_p = pasta / "perturbacao.csv"
    if caminho_p.exists():
        queda, t_rec, k_pert = analisar_perturbacao(ler_csv(caminho_p))
        print(f"\nPerturbação em k = {k_pert}: queda máxima de {queda:.2f} °C, "
              f"volta à faixa de ±2 % em {t_rec:.0f} s.")
    print(f"\nFiguras em {FIGURAS}")


if __name__ == "__main__":
    main()
