"""
fuzzy.py — Controlador fuzzy PD Mamdani escrito do zero (Seções 4.4 a 4.7).

O enunciado proíbe a biblioteca skfuzzy, então tudo aqui usa só numpy:

    entradas : erro  e  = PV - SP        (°C)        universo [-25, +25]
               Δe = e[k] - e[k-1]        (°C/passo)  universo [-3, +3]
    saída    : potência da resistência u (%)         universo [0, 100]

    5 termos por variável, 25 regras, E = min, implicação = min,
    agregação = max, defuzzificação = centroide.

Convenção de sinal (aulas 10 e 11): erro negativo = PV abaixo do SP = aquecer.
"""

import numpy as np

# ---------------------------------------------------------------------------
# Funções de pertinência básicas
# ---------------------------------------------------------------------------

def trimf(x, a, b, c):
    """Triângulo com pés em a e c e pico em b. Aceita escalar ou array."""
    x = np.asarray(x, dtype=float)
    subida = (x - a) / (b - a) if b != a else (x >= b).astype(float)
    descida = (c - x) / (c - b) if c != b else (x <= b).astype(float)
    return np.clip(np.minimum(subida, descida), 0.0, 1.0)


def trapmf(x, a, b, c, d):
    """Trapézio: sobe de a a b, vale 1 de b a c, desce de c a d.
    Se a == b (ou c == d) o lado é vertical: é assim que os termos das pontas
    (MN, MP, MB, MA) ficam 'abertos' e saturam no limite do universo."""
    x = np.asarray(x, dtype=float)
    subida = (x - a) / (b - a) if b != a else np.where(x >= a, 1.0, 0.0)
    descida = (d - x) / (d - c) if d != c else np.where(x <= d, 1.0, 0.0)
    return np.clip(np.minimum(np.minimum(subida, 1.0), descida), 0.0, 1.0)


def _mf(x, params):
    """Escolhe trimf (3 pontos) ou trapmf (4 pontos) pelo tamanho da lista."""
    return trimf(x, *params) if len(params) == 3 else trapmf(x, *params)


# ---------------------------------------------------------------------------
# Projeto: universos, termos e regras (tabela da Prioridade 4 do guia)
# ---------------------------------------------------------------------------
UNIVERSO_E = (-25.0, 25.0)
UNIVERSO_DE = (-3.0, 3.0)
UNIVERSO_U = (0.0, 100.0)

# Termos centrais estreitos de propósito: fora de ±4 °C o erro já satura em MN/MP.
TERMOS_E = {
    "MN": (-25, -25, -4, -2),
    "PN": (-4, -2, 0),
    "ZE": (-1, 0, 1),          # tolerância de ±1 °C
    "PP": (0, 2, 4),
    "MP": (2, 4, 25, 25),
}

TERMOS_DE = {
    "MN": (-3, -3, -2, -1),
    "PN": (-2, -1, 0),
    "ZE": (-1, 0, 1),          # ZE largo evita oscilação (achado na simulação)
    "PP": (0, 1, 2),
    "MP": (1, 2, 3, 3),
}

TERMOS_U = {
    "MB": (0, 0, 10, 25),
    "B": (10, 30, 50),
    "M": (30, 50, 70),
    "A": (50, 70, 90),
    "MA": (75, 90, 100, 100),
}

# Base de regras: REGRAS[termo_de][termo_e] = termo de saída.
# Linhas = Δe, colunas = erro. Lógica por quadrantes:
#   e<0, Δe<0 (abaixo e caindo)   -> MA   | e<0, Δe>0 (abaixo, subindo) -> A/M
#   e>0, Δe<0 (acima, caindo)     -> M/B  | e>0, Δe>0 (acima e subindo) -> MB
REGRAS = {
    #        erro:  MN    PN    ZE    PP    MP
    "MN": dict(MN="MA", PN="MA", ZE="A", PP="M", MP="M"),
    "PN": dict(MN="MA", PN="A", ZE="M", PP="M", MP="B"),
    "ZE": dict(MN="MA", PN="A", ZE="M", PP="B", MP="MB"),
    "PP": dict(MN="A", PN="M", ZE="M", PP="B", MP="MB"),
    "MP": dict(MN="M", PN="M", ZE="B", PP="MB", MP="MB"),
}

# Eixo discreto da saída para o centroide (passo 0,1 %)
EIXO_U = np.arange(UNIVERSO_U[0], UNIVERSO_U[1] + 0.05, 0.1)
# As curvas de saída não mudam: calcula uma vez só
_CURVAS_U = {nome: _mf(EIXO_U, p) for nome, p in TERMOS_U.items()}


# ---------------------------------------------------------------------------
# Etapas do controlador
# ---------------------------------------------------------------------------

def fuzzificar(e, de, termos_e=TERMOS_E, termos_de=TERMOS_DE,
               universo_e=UNIVERSO_E, universo_de=UNIVERSO_DE):
    """Devolve dois dicionários termo -> grau de pertinência μ.
    As entradas são limitadas ao universo antes, para que um erro de -30 °C
    seja tratado como 'muito negativo' em vez de cair fora de todos os termos."""
    e = float(np.clip(e, *universo_e))
    de = float(np.clip(de, *universo_de))
    mu_e = {t: float(_mf(e, p)) for t, p in termos_e.items()}
    mu_de = {t: float(_mf(de, p)) for t, p in termos_de.items()}
    return mu_e, mu_de


def inferir(mu_e, mu_de, regras=REGRAS, curvas_u=None):
    """Mamdani: força de cada regra = min(μe, μΔe) (E lógico);
    corta a curva de saída na altura da força (implicação min);
    junta tudo com max (agregação). Devolve (curva agregada, regras ativas)."""
    curvas_u = _CURVAS_U if curvas_u is None else curvas_u
    agregado = np.zeros_like(next(iter(curvas_u.values())))
    ativas = []
    for termo_de, linha in regras.items():
        for termo_e, termo_u in linha.items():
            forca = min(mu_e[termo_e], mu_de[termo_de])
            if forca > 0:
                ativas.append((termo_e, termo_de, termo_u, forca))
                agregado = np.maximum(agregado, np.minimum(forca, curvas_u[termo_u]))
    return agregado, ativas


def defuzzificar(agregado, eixo=EIXO_U, u_anterior=None):
    """Centroide: u* = Σ μ(u)·u / Σ μ(u).
    Se nenhuma regra disparou (área zero), mantém a saída anterior."""
    area = agregado.sum()
    if area == 0:
        return u_anterior if u_anterior is not None else 0.0
    return float((agregado * eixo).sum() / area)


def controlar(e, de, u_anterior=None, detalhar=False):
    """Junta as etapas e satura a saída em 0–100 % (Seção 7 do enunciado)."""
    mu_e, mu_de = fuzzificar(e, de)
    agregado, ativas = inferir(mu_e, mu_de)
    u = defuzzificar(agregado, u_anterior=u_anterior)
    u = min(max(u, UNIVERSO_U[0]), UNIVERSO_U[1])
    if detalhar:
        return u, {"mu_e": mu_e, "mu_de": mu_de, "ativas": ativas, "agregado": agregado}
    return u


def explicar(e, de):
    """Imprime o passo a passo de um cálculo (útil para o relatório e o vídeo)."""
    u, d = controlar(e, de, detalhar=True)
    print(f"Entrada: e = {e:+.2f} °C, Δe = {de:+.3f} °C/passo")
    print("  μ(e):  " + "  ".join(f"{t}={v:.3f}" for t, v in d["mu_e"].items() if v > 0))
    print("  μ(Δe): " + "  ".join(f"{t}={v:.3f}" for t, v in d["mu_de"].items() if v > 0))
    print("  Regras ativas (SE e E Δe ENTÃO u, força = min):")
    for te, tde, tu, f in d["ativas"]:
        print(f"    SE e é {te:<2} E Δe é {tde:<2} ENTÃO u é {tu:<2}  força = {f:.3f}")
    print(f"  Centroide: u* = {u:.2f} %")
    return u


def verificar_cobertura():
    """Confere que as 25 combinações têm regra e que não há 'buraco' nos universos."""
    assert all(len(l) == 5 for l in REGRAS.values()) and len(REGRAS) == 5
    for nome, termos, uni in (("e", TERMOS_E, UNIVERSO_E), ("Δe", TERMOS_DE, UNIVERSO_DE)):
        x = np.linspace(*uni, 2001)
        soma_max = np.max([_mf(x, p) for p in termos.values()], axis=0)
        assert soma_max.min() > 0, f"há valores de {nome} sem nenhum termo ativo"
    print("Cobertura OK: 25 regras e nenhum buraco nos universos de e e Δe.")


if __name__ == "__main__":
    verificar_cobertura()
    print()
    # Exemplo do próprio projeto: secador a 33 °C, subindo 0,5 °C/passo, SP2 = 40 °C
    explicar(e=33.0 - 40.0, de=0.5)
    print()
    explicar(e=-0.6, de=0.2)
