"""
graficos_pertinencia.py — Gera os 3 gráficos das funções de pertinência (Seção 4.5).

Saída: relatorio/figuras/pertinencia_erro.png, pertinencia_delta_erro.png,
       pertinencia_potencia.png e pertinencia_todas.png (as três juntas).
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from fuzzy import (TERMOS_E, TERMOS_DE, TERMOS_U,
                   UNIVERSO_E, UNIVERSO_DE, UNIVERSO_U, _mf)

FIGURAS = Path(__file__).resolve().parent.parent / "relatorio" / "figuras"

VARIAVEIS = [
    # (arquivo, termos, universo, rótulo do eixo x, título, zoom opcional)
    ("pertinencia_erro.png", TERMOS_E, UNIVERSO_E,
     "Erro e = PV − SP (°C)", "Entrada 1: erro", None),
    ("pertinencia_delta_erro.png", TERMOS_DE, UNIVERSO_DE,
     "Variação do erro Δe (°C/passo)", "Entrada 2: variação do erro", None),
    ("pertinencia_potencia.png", TERMOS_U, UNIVERSO_U,
     "Potência da resistência u (%)", "Saída: potência", None),
]

CORES = ["tab:blue", "tab:cyan", "tab:green", "tab:orange", "tab:red"]


def desenhar(ax, termos, universo, rotulo, titulo):
    x = np.linspace(*universo, 2001)
    for cor, (nome, p) in zip(CORES, termos.items()):
        ax.plot(x, _mf(x, p), color=cor, lw=2, label=nome)
    ax.set_xlim(*universo)
    ax.set_ylim(-0.02, 1.08)
    ax.set_xlabel(rotulo)
    ax.set_ylabel("Grau de pertinência μ")
    ax.set_title(titulo)
    ax.grid(alpha=0.3)
    ax.legend(loc="center right", fontsize=8)


def main():
    for arquivo, termos, universo, rotulo, titulo, _ in VARIAVEIS:
        fig, ax = plt.subplots(figsize=(7, 3.5))
        desenhar(ax, termos, universo, rotulo, titulo)
        fig.tight_layout()
        fig.savefig(FIGURAS / arquivo, dpi=150)
        plt.close(fig)
        print(f"salvo {arquivo}")

    # Erro com zoom em ±6 °C: no universo inteiro os termos centrais ficam espremidos
    fig, ax = plt.subplots(figsize=(7, 3.5))
    desenhar(ax, TERMOS_E, (-6, 6), "Erro e = PV − SP (°C)",
             "Entrada 1: erro (detalhe de −6 a +6 °C; MN/MP seguem até ±25)")
    fig.tight_layout()
    fig.savefig(FIGURAS / "pertinencia_erro_zoom.png", dpi=150)
    plt.close(fig)
    print("salvo pertinencia_erro_zoom.png")

    fig, axs = plt.subplots(3, 1, figsize=(7, 9))
    for ax, (_, termos, universo, rotulo, titulo, _) in zip(axs, VARIAVEIS):
        desenhar(ax, termos, universo, rotulo, titulo)
    fig.tight_layout()
    fig.savefig(FIGURAS / "pertinencia_todas.png", dpi=150)
    plt.close(fig)
    print("salvo pertinencia_todas.png")


if __name__ == "__main__":
    main()
