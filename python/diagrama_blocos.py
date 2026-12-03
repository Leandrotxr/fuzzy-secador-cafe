"""
diagrama_blocos.py — Diagrama de blocos da malha fechada (Seção 4.2).

Desenha, em preto e branco, a malha do secador:

    SP -> somador -> controlador fuzzy PD -> atuador -> processo -> PV
    PV -> sensor DS18B20 -> somador (realimentação)
    perturbações -> processo

Convenção do projeto: e = PV − SP, então no somador o SP entra com "−" e a
realimentação com "+".

Saída: relatorio/figuras/diagrama_blocos.png
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle

DESTINO = Path(__file__).resolve().parent.parent / "relatorio" / "figuras" / "diagrama_blocos.png"
FONTE = 15
SETA = dict(arrowstyle="-|>", color="black", lw=1.2, shrinkA=0, shrinkB=0,
            mutation_scale=14)


def bloco(ax, x0, x1, yc, altura, texto):
    """Retângulo de x0 a x1, centrado em yc, com o texto no meio."""
    ax.add_patch(Rectangle((x0, yc - altura / 2), x1 - x0, altura,
                           fill=False, edgecolor="black", lw=1.3))
    ax.text((x0 + x1) / 2, yc, texto, ha="center", va="center", fontsize=FONTE)


def seta(ax, origem, destino):
    ax.annotate("", xy=destino, xytext=origem, arrowprops=SETA)


def linha(ax, xs, ys):
    ax.plot(xs, ys, color="black", lw=1.2)


def desenhar():
    fig, ax = plt.subplots(figsize=(12, 4.6))

    # --- caminho direto (y = 0) ---------------------------------------------
    xc, r = 1.5, 0.28                                 # somador
    ax.add_patch(Circle((xc, 0), r, fill=False, edgecolor="black", lw=1.3))
    ax.text(xc, 0, "Σ", ha="center", va="center", fontsize=FONTE + 1)

    ax.text(0.0, 0, "SP", ha="right", va="center", fontsize=FONTE + 1)
    seta(ax, (0.1, 0), (xc - r, 0))
    ax.text(xc - r - 0.12, 0.12, "−", ha="right", va="bottom", fontsize=FONTE + 4)

    bloco(ax, 2.6, 4.7, 0, 1.2, "Controlador\nfuzzy PD")
    seta(ax, (xc + r, 0), (2.6, 0))

    bloco(ax, 5.7, 8.2, 0, 1.2, "Atuador:\nrelé SSR (PWM)\n+ resistência")
    seta(ax, (4.7, 0), (5.7, 0))
    ax.text(5.2, 0.1, "u (%)", ha="center", va="bottom", fontsize=FONTE)

    bloco(ax, 9.0, 11.3, 0, 1.2, "Processo:\nsecador de café")
    seta(ax, (8.2, 0), (9.0, 0))

    x_ramo = 11.8                                     # ponto de ramificação da PV
    seta(ax, (11.3, 0), (12.7, 0))
    ax.text(12.8, 0, "PV", ha="left", va="center", fontsize=FONTE + 1)
    ax.plot(x_ramo, 0, "ko", ms=4)

    # --- realimentação (y = -2) ----------------------------------------------
    y_r = -2.0
    bloco(ax, 5.7, 8.7, y_r, 0.8, "Sensor DS18B20")
    linha(ax, [x_ramo, x_ramo], [0, y_r])
    seta(ax, (x_ramo, y_r), (8.7, y_r))
    linha(ax, [5.7, xc], [y_r, y_r])
    seta(ax, (xc, y_r), (xc, -r))
    ax.text(xc + 0.15, -r - 0.12, "+", ha="left", va="top", fontsize=FONTE + 3)

    # sinais do erro, perto do somador (abaixo do caminho direto)
    ax.text(xc + 0.35, -1.2, "e = PV − SP\nΔe = e[k] − e[k−1]",
            ha="left", va="center", fontsize=FONTE)

    # --- perturbações entrando no processo -----------------------------------
    xp = 10.15
    ax.text(xp, 1.75, "perturbações:\nar externo, porta aberta, café úmido",
            ha="center", va="bottom", fontsize=FONTE)
    seta(ax, (xp, 1.65), (xp, 0.6))

    ax.set_xlim(-0.6, 13.5)
    ax.set_ylim(-2.7, 2.8)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(DESTINO, dpi=200, facecolor="white")
    plt.close(fig)
    print(f"Figura salva em {DESTINO}")


if __name__ == "__main__":
    desenhar()
