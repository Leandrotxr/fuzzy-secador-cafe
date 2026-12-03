"""
comparar_com_python.py — confere o ESP32 (rodado no PC pelo teste_sketch) contra o Python.

1. Grade (e, Δe): u do sketch x fuzzy.controlar(e, de, u_anterior=0).
2. Ensaios dos 3 SPs e da perturbação: PV publicado pelo sketch x dados/*.csv.

Uso (na pasta esp32/teste, depois de rodar o teste_sketch):
    python comparar_com_python.py [pasta_saida]
"""

import csv
import json
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent.parent
sys.path.insert(0, str(RAIZ / "python"))

from fuzzy import controlar  # noqa: E402

LIMITE_GRADE = 0.001   # % (float no ESP32 x double no Python)
LIMITE_PV = 0.005      # °C (a telemetria vai com 2 casas decimais)


def comparar_grade(pasta):
    with open(pasta / "grade.csv") as f:
        linhas = list(csv.DictReader(f))
    pior = (0.0, None)
    for l in linhas:
        e, de, u_esp = float(l["e"]), float(l["de"]), float(l["u"])
        dif = abs(u_esp - controlar(e, de, u_anterior=0.0))
        if dif > pior[0]:
            pior = (dif, (e, de))
    print(f"Grade: {len(linhas)} pares, diferença máxima de u = {pior[0]:.6f} % "
          f"(em e = {pior[1][0]:+.1f}, Δe = {pior[1][1]:+.1f})")
    return pior[0] <= LIMITE_GRADE


def comparar_ensaio(pasta, nome):
    with open(pasta / f"{nome}.jsonl") as f:
        esp = [json.loads(l) for l in f if l.strip()]
    with open(RAIZ / "dados" / f"{nome}.csv") as f:
        py = list(csv.DictReader(f))
    if len(esp) != len(py):
        print(f"{nome}: número de amostras diferente ({len(esp)} x {len(py)})")
        return False
    dif_pv = max(abs(a["pv"] - float(b["pv"])) for a, b in zip(esp, py))
    dif_u = max(abs(a["u"] - float(b["u"])) for a, b in zip(esp, py))
    print(f"{nome}: {len(esp)} passos, diferença máxima de PV = {dif_pv:.4f} °C, "
          f"de u = {dif_u:.4f} %")
    return dif_pv <= LIMITE_PV


def main():
    pasta = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI / "saida"
    ok = comparar_grade(pasta)
    for nome in ("sp1", "sp2", "sp3", "perturbacao"):
        ok = comparar_ensaio(pasta, nome) and ok
    print("\nESP32 e Python batem." if ok else "\nDIFERENÇA ACIMA DO LIMITE.")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
