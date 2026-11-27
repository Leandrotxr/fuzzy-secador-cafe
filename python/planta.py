"""
planta.py — Modelo térmico discreto do secador de café (Seções 4.8 e 4.11).

Equação (modelo de 1ª ordem do material de calibração do professor):

    T[k] = a·T[k-1] + b·u[k] + (1 - a)·Tamb

    a·T[k-1]      -> inércia térmica: o secador "guarda" 90% do estado a cada passo
    b·u[k]        -> calor injetado pela resistência (u em %, 0 a 100)
    (1-a)·Tamb    -> troca de calor com o ar externo (resfriamento de Newton)

Calibração pelo setpoint médio (SPméd = 40 °C, uméd = 50 %, a = 0,90):

    b = (1 - a)·(SPméd - Tamb) / uméd = 0,10 · 15 / 50 = 0,03

Executar este arquivo diretamente roda o ensaio em malha aberta que prova a
calibração (u fixo em 33 %, 50 % e 67 % -> 35, 40 e 45 °C) e salva a figura
em relatorio/figuras/planta_malha_aberta.png.
"""

import math
from pathlib import Path

# ---------------------------------------------------------------------------
# Parâmetros nominais (um único lugar para mudar tudo)
# ---------------------------------------------------------------------------
A = 0.90          # inércia térmica (adimensional, 0 < a < 1)
T_AMB = 25.0      # temperatura do ar externo nominal (°C)
SP_MEDIO = 40.0   # setpoint médio usado na calibração (°C)
U_MEDIO = 50.0    # potência desejada no setpoint médio (%)
TS = 1.0          # período de amostragem (s)

# b calculado (não digitado) para que a conta da calibração fique explícita
B = (1 - A) * (SP_MEDIO - T_AMB) / U_MEDIO    # = 0,03 °C por passo por %

SETPOINTS = {"SP1": 35.0, "SP2": 40.0, "SP3": 45.0}


class Planta:
    """Secador de café simulado. Guarda o estado (temperatura) entre passos."""

    def __init__(self, a=A, b=B, t_amb=T_AMB, t_inicial=T_AMB):
        self.a = a
        self.b = b
        self.t_amb = t_amb
        self.t = t_inicial          # temperatura atual do ar de secagem (°C)

    def passo(self, u):
        """Avança um período de amostragem com potência u (%) e devolve T[k]."""
        u = min(max(u, 0.0), 100.0)  # o atuador físico não passa de 0–100 %
        self.t = self.a * self.t + self.b * u + (1 - self.a) * self.t_amb
        return self.t

    def perturbar(self, delta_t):
        """Perturbação instantânea, ex.: abrir a porta = -3 °C no ar da câmara."""
        self.t += delta_t

    # --- grandezas derivadas, usadas no relatório (Seção 4.11) -------------
    def regime(self, u):
        """Temperatura de regime com u fixo: T∞ = Tamb + b·u/(1-a)."""
        return self.t_amb + self.b * u / (1 - self.a)

    def u_para(self, sp):
        """Potência que mantém a planta em sp: u = (sp - Tamb)·(1-a)/b."""
        return (sp - self.t_amb) * (1 - self.a) / self.b

    def ganho_estatico(self):
        """K = b/(1-a), em °C por % (equivale ao K de K/(τs+1))."""
        return self.b / (1 - self.a)

    def constante_tempo(self, ts=TS):
        """τ = -Ts/ln(a), em segundos."""
        return -ts / math.log(self.a)


def tabela_verificacao(planta):
    """Imprime a tabela de verificação da calibração (como na pág. 5 do material)."""
    print(f"a = {planta.a:.2f}   b = {planta.b:.3f}   Tamb = {planta.t_amb:.1f} °C")
    print(f"Ganho estático K = b/(1-a) = {planta.ganho_estatico():.2f} °C/%")
    tau = planta.constante_tempo()
    print(f"Constante de tempo τ = -Ts/ln(a) = {tau:.2f} s  (ts≈4τ = {4*tau:.1f} s)")
    print()
    print(f"{'SP':>4} | {'valor (°C)':>10} | {'u em regime (%)':>15} | satura?")
    for nome, sp in SETPOINTS.items():
        u = planta.u_para(sp)
        print(f"{nome:>4} | {sp:10.1f} | {u:15.1f} | {'sim' if not 0 <= u <= 100 else 'não'}")
    print(f"u = 100 % -> T∞ = {planta.regime(100):.1f} °C (acima de SP3)")
    print(f"u =   0 % -> T∞ = {planta.regime(0):.1f} °C (abaixo de SP1)")


def ensaio_malha_aberta(n_passos=80):
    """Aplica u fixo a partir de Tamb e plota a resposta para cada SP."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 4.5))
    cores = {"SP1": "tab:blue", "SP2": "tab:green", "SP3": "tab:red"}
    for nome, sp in SETPOINTS.items():
        planta = Planta()
        u = planta.u_para(sp)
        temps = [planta.t] + [planta.passo(u) for _ in range(n_passos)]
        ax.plot(range(n_passos + 1), temps, color=cores[nome],
                label=f"u = {u:.0f} % (alvo {nome} = {sp:.0f} °C)")
        ax.axhline(sp, color=cores[nome], ls="--", lw=0.8)

    tau = Planta().constante_tempo()
    ax.axvline(4 * tau, color="gray", ls=":", lw=1)
    ax.text(4 * tau + 1, 26, f"4τ ≈ {4*tau:.0f} s", color="gray")
    ax.set_xlabel("Tempo (s)  [Ts = 1 s]")
    ax.set_ylabel("Temperatura do ar de secagem (°C)")
    ax.set_title("Planta em malha aberta: calibração pelo setpoint médio")
    ax.set_ylim(20, 50)
    ax.grid(alpha=0.3)
    ax.legend(loc="lower right")
    fig.tight_layout()

    destino = Path(__file__).resolve().parent.parent / "relatorio" / "figuras" / "planta_malha_aberta.png"
    fig.savefig(destino, dpi=150)
    print(f"\nFigura salva em {destino}")


if __name__ == "__main__":
    tabela_verificacao(Planta())
    ensaio_malha_aberta()
