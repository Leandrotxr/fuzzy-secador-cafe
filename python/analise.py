"""
analise.py — Métricas e gráficos dos ensaios (Seção 4.10).

Lê dados/sp1.csv, sp2.csv, sp3.csv (e perturbacao.csv, se existir) — gerados
pelo simulacao.py ou gravados pelo controlador_mqtt.py — e calcula, com as
definições da aula 05:

    y∞  = média dos últimos 10 % das amostras
    tr  = tempo de subida de 10 % a 90 % do degrau (y0 -> y∞)
    ts  = instante em que a PV entra de vez na faixa y∞ ± 2 % do tamanho do
          degrau |y∞ - y0| (mesmo critério do 4τ ≈ 38 s da malha aberta)
    Mp  = (pico - y∞) / (y∞ - y0) · 100   (normalizado pelo degrau)
    ess = SP - y∞

Mp é medido em relação ao valor final y∞, não ao SP. Em SP1 a PV termina
0,82 °C acima do SP por causa do erro em regime (o fuzzy PD não tem ação
integral), e não por sobressinal: por isso a tabela também mostra "pico − SP".

Uso: python analise.py [pasta_dos_csv]
"""

import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from planta import Planta

RAIZ = Path(__file__).resolve().parent.parent
FIGURAS = RAIZ / "relatorio" / "figuras"
TS = 1.0      # período de amostragem (s)
FAIXA = 0.02  # faixa de acomodação: 2 % do tamanho do degrau


def ultimo_fora(desvio, limite):
    """Instante (s) em que |desvio| passa a ficar <= limite até o fim da série.
    É o instante seguinte à última amostra fora da faixa (0 se nunca saiu)."""
    fora = np.where(np.abs(desvio) > limite)[0]
    if not len(fora):
        return 0.0
    return (fora[-1] + 1) * TS if fora[-1] + 1 < len(desvio) else np.nan


def ler_csv(caminho):
    with open(caminho) as f:
        linhas = list(csv.DictReader(f))
    return {c: np.array([float(l[c]) for l in linhas]) for c in linhas[0]}


def metricas(pv, sp, u, faixa=FAIXA):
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

    # Tempo de acomodação: faixa de ±2 % do tamanho do degrau em torno de y∞
    # (2 % de y∞ em °C daria uma faixa bem mais larga e um ts otimista)
    meia_faixa = faixa * abs(degrau)
    ts = ultimo_fora(pv - y_inf, meia_faixa)

    pico = pv.max() if degrau > 0 else pv.min()
    mp = max(0.0, (pico - y_inf) / degrau * 100)

    return {"SP": sp, "y0": y0, "y_inf": y_inf, "tr": tr, "ts": ts, "Mp": mp,
            "pico_sp": pico - sp, "meia_faixa": meia_faixa,
            "ess": sp - y_inf, "u_regime": u[-max(1, n // 10):].mean()}


def grafico_individual(nome, d, m):
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 6), sharex=True,
                                   gridspec_kw={"height_ratios": [2, 1]})
    t = d["k"] * TS
    ax1.plot(t, d["pv"], lw=2, label="PV (temperatura)")
    ax1.plot(t, d["sp"], "k--", lw=1, label="SP")
    ax1.fill_between(t, m["y_inf"] - m["meia_faixa"], m["y_inf"] + m["meia_faixa"],
                     color="gray", alpha=0.2,
                     label=f"y∞ ± 2 % do degrau (±{m['meia_faixa']:.2f} °C)")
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


def malha_aberta_com_queda(sp, n, k_pert, queda):
    """Mesma queda aplicada na planta em malha aberta, com u fixo no valor de
    equilíbrio u = (SP - Tamb)(1 - a)/b (50 % em SP2). Devolve (pv, u)."""
    planta = Planta(t_inicial=sp)
    u_eq = planta.u_para(sp)
    pv = []
    for k in range(n):
        if k == k_pert:
            planta.perturbar(-queda)
        pv.append(planta.t)       # mesma ordem do simulacao.py: lê, depois atua
        planta.passo(u_eq)
    return np.array(pv), np.full(n, u_eq)


def analisar_perturbacao(d):
    """Ensaio de rejeição: tempo para voltar a SP ± 2 % da queda, comparando a
    malha fechada (CSV) com a malha aberta simulada aqui com a mesma queda."""
    k_pert = int(np.argmax(np.diff(d["pv"]) < -1.0)) + 1   # passo em que a PV despencou
    sp = d["sp"][0]
    queda = round(d["pv"][k_pert - 1] - d["pv"][k_pert], 6)   # 3 °C
    meia_faixa = FAIXA * queda                                 # 0,06 °C
    t_rec = ultimo_fora(d["pv"][k_pert:] - sp, meia_faixa)

    pv_ma, u_ma = malha_aberta_com_queda(sp, len(d["pv"]), k_pert, queda)
    t_rec_ma = ultimo_fora(pv_ma[k_pert:] - sp, meia_faixa)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8, 5.5), sharex=True,
                                   gridspec_kw={"height_ratios": [2, 1]})
    t = d["k"] * TS
    ax1.plot(t, d["pv"], lw=2, label=f"malha fechada (fuzzy): {t_rec:.0f} s")
    ax1.plot(t, pv_ma, lw=1.5, ls="-.", color="tab:gray",
             label=f"malha aberta (u fixo = {u_ma[0]:.0f} %): {t_rec_ma:.0f} s")
    ax1.plot(t, d["sp"], "k--", lw=1, label="SP")
    ax1.fill_between(t, sp - meia_faixa, sp + meia_faixa, color="gray", alpha=0.2,
                     label=f"SP ± 2 % da queda (±{meia_faixa:.2f} °C)")
    ax1.annotate(f"porta aberta (−{queda:.0f} °C)", xy=(k_pert * TS, d["pv"][k_pert]),
                 xytext=(k_pert * TS + 18, sp - 0.85 * queda),
                 arrowprops=dict(arrowstyle="->"))
    ax1.set_ylabel("Temperatura (°C)")
    ax1.set_title(f"Rejeição de perturbação em SP = {sp:.0f} °C")
    ax1.grid(alpha=0.3)
    ax1.legend(loc="lower right", fontsize=8)
    ax2.plot(t, d["u"], color="tab:orange", lw=2, label="malha fechada")
    ax2.plot(t, u_ma, color="tab:gray", lw=1.5, ls="-.", label="malha aberta")
    ax2.set_ylabel("Potência u (%)")
    ax2.set_xlabel("Tempo (s)")
    ax2.set_ylim(-5, 105)
    ax2.grid(alpha=0.3)
    ax2.legend(loc="upper right", fontsize=8)
    fig.tight_layout()
    fig.savefig(FIGURAS / "perturbacao.png", dpi=150)
    plt.close(fig)
    return queda, meia_faixa, t_rec, t_rec_ma, k_pert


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

    print("| SP | SP (°C) | y∞ (°C) | tr (s) | ts (s) | Mp (%) | pico − SP (°C) "
          "| ess (°C) | u regime (%) |")
    print("|----|---------|---------|--------|--------|--------|----------------"
          "|----------|--------------|")
    for nome, _, m in ensaios:
        print(f"| {nome} | {m['SP']:.0f} | {m['y_inf']:.2f} | {m['tr']:.0f} | "
              f"{m['ts']:.0f} | {m['Mp']:.1f} | {m['pico_sp']:+.2f} | "
              f"{m['ess']:+.2f} | {m['u_regime']:.1f} |")
    print("ts: PV dentro de y∞ ± 2 % do degrau |y∞ − y0| até o fim do ensaio.")
    print("Mp é medido em relação a y∞. Em SP1 o pico fica acima do SP por erro "
          "em regime (PD sem integral), não por sobressinal.")

    if len(ensaios) == 3:
        grafico_comparativo(ensaios)

    caminho_p = pasta / "perturbacao.csv"
    if caminho_p.exists():
        queda, meia_faixa, t_rec, t_rec_ma, k_pert = analisar_perturbacao(ler_csv(caminho_p))
        print(f"\nPerturbação em k = {k_pert}: queda de {queda:.2f} °C. Volta a "
              f"SP ± {meia_faixa:.2f} °C (2 % da queda) em {t_rec:.0f} s na malha "
              f"fechada e em {t_rec_ma:.0f} s na malha aberta.")
    print(f"\nFiguras em {FIGURAS}")


if __name__ == "__main__":
    main()
