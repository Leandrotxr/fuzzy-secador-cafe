import sys

import numpy as np

import fuzzy

TERMOS_E = {
    "MN": (-30, -30, -2, -1),
    "PN": (-2, -1, 0),
    "ZE": (-1, 0, 1),
    "PP": (0, 1, 2),
    "MP": (1, 2, 30, 30),
}
TERMOS_DE = {
    "MN": (-2, -2, -0.2, -0.1),
    "PN": (-0.2, -0.1, 0),
    "ZE": (-0.1, 0, 0.1),
    "PP": (0, 0.1, 0.2),
    "MP": (0.1, 0.2, 2, 2),
}
TERMOS_U = {
    "MB": (0, 0, 25),
    "B": (0, 25, 50),
    "M": (25, 50, 75),
    "A": (50, 75, 100),
    "MA": (75, 100, 100),
}

UNIVERSO_E = (-30.0, 30.0)
UNIVERSO_DE = (-2.0, 2.0)
UNIVERSO_U = (0.0, 99.0)
PASSO_U = 0.01

REGRAS = {
    "MN": dict(MN="MA", PN="MA", ZE="A", PP="M", MP="M"),
    "PN": dict(MN="MA", PN="A", ZE="A", PP="B", MP="B"),
    "ZE": dict(MN="MA", PN="A", ZE="M", PP="B", MP="MB"),
    "PP": dict(MN="A", PN="A", ZE="M", PP="B", MP="MB"),
    "MP": dict(MN="M", PN="M", ZE="B", PP="MB", MP="MB"),
}

SP = 20.0
PV = 18.3
PV_ANTERIOR = 19.7
ESPERADO = 90.53
TOLERANCIA = 0.02


def calcular(verbose=True):
    e = PV - SP
    de = PV - PV_ANTERIOR
    if verbose:
        print(f"Entrada: SP = {SP} °C, PV = {PV} °C, PV anterior = {PV_ANTERIOR} °C")
        print(f"  e = PV - SP = {e:+.2f} °C     Δe = PV - PV_anterior = {de:+.2f} °C")

    mu_e, mu_de = fuzzy.fuzzificar(e, de, termos_e=TERMOS_E, termos_de=TERMOS_DE,
                                   universo_e=UNIVERSO_E, universo_de=UNIVERSO_DE)

    eixo = np.arange(UNIVERSO_U[0], UNIVERSO_U[1] + PASSO_U / 2, PASSO_U)
    curvas_u = {nome: fuzzy._mf(eixo, p) for nome, p in TERMOS_U.items()}
    agregado, ativas = fuzzy.inferir(mu_e, mu_de, regras=REGRAS, curvas_u=curvas_u)

    u = fuzzy.defuzzificar(agregado, eixo=eixo)
    u = min(max(u, UNIVERSO_U[0]), UNIVERSO_U[1])

    if verbose:
        print("  μ(e):  " + "  ".join(f"{t}={v:.3f}" for t, v in mu_e.items() if v > 0))
        print("  μ(Δe): " + "  ".join(f"{t}={v:.3f}" for t, v in mu_de.items() if v > 0))
        print("  Regras ativas (SE e E Δe ENTÃO u, força = min):")
        for te, tde, tu, f in ativas:
            print(f"    SE e é {te:<2} E Δe é {tde:<2} ENTÃO u é {tu:<2}  força = {f:.3f}")
        print(f"  Centroide: u* = {u:.2f} %")
    return u


def main():
    u = calcular()
    print(f"\nEsperado (slide): {ESPERADO:.2f} %    Obtido: {u:.2f} %")
    if abs(u - ESPERADO) <= TOLERANCIA + 1e-9:
        print("TESTE OK: o fuzzy sem skfuzzy reproduz o exemplo da aula 11.")
    else:
        print("TESTE FALHOU: confira os dados copiados do slide.")
        sys.exit(1)


if __name__ == "__main__":
    main()