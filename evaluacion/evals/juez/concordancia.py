"""Calcula concordancia (acuerdo exacto, +-1 y kappa ponderada cuadrática de Cohen) del modelo juez (E7)."""
from __future__ import annotations

import json
import pathlib
from typing import Dict, List, Sequence, Tuple

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

DIR_JUEZ = pathlib.Path(__file__).resolve().parent
CALIF_PATH = DIR_JUEZ / "calificaciones.json"
OUT_PNG = DIR_JUEZ / "juez_concordancia.png"
OUT_JSON = DIR_JUEZ / "resumen_concordancia.json"


def kappa_ponderada_cuadratica(a: Sequence[int], b: Sequence[int], minimo: int = 1, maximo: int = 5) -> float:
    """Implementación exacta de la kappa ponderada cuadrática de Cohen (1968)."""
    n = len(a)
    k = maximo - minimo + 1
    O = [[0.0] * k for _ in range(k)]
    hist_a = [0.0] * k
    hist_b = [0.0] * k
    for x, y in zip(a, b):
        i, j = x - minimo, y - minimo
        O[i][j] += 1.0
        hist_a[i] += 1.0
        hist_b[j] += 1.0

    num = 0.0
    den = 0.0
    for i in range(k):
        for j in range(k):
            w = ((i - j) ** 2) / ((k - 1) ** 2)
            e_ij = (hist_a[i] * hist_b[j]) / n
            num += w * O[i][j]
            den += w * e_ij
    return 1.0 if den == 0 else round(1.0 - (num / den), 3)


def metricas_par(a: Sequence[int], b: Sequence[int]) -> Dict[str, float]:
    n = len(a)
    exacto = round(sum(1 for x, y in zip(a, b) if x == y) / n * 100, 1)
    mas_menos_1 = round(sum(1 for x, y in zip(a, b) if abs(x - y) <= 1) / n * 100, 1)
    kappa = kappa_ponderada_cuadratica(a, b)
    return {"exacto_pct": exacto, "mas_menos_1_pct": mas_menos_1, "kappa_ponderada": kappa}


def generar_grafico(casos: List[Dict[str, object]], pares: List[Tuple[str, Dict[str, float]]]) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12.6, 4.6), dpi=180)
    fig.patch.set_facecolor("white")

    # Panel 1: puntajes por caso (Paulo, Kevin, Juez v1, Juez v2)
    ids = [str(c["id"]) for c in casos]
    x = np.arange(len(ids))
    ax1 = axes[0]
    ax1.plot(x, [int(c["paulo"]) for c in casos], "o-", label="Humano 1 (Paulo)", color="#1d4ed8", linewidth=2)
    ax1.plot(x, [int(c["kevin"]) for c in casos], "s--", label="Humano 2 (Kevin)", color="#059669", linewidth=1.8)
    ax1.plot(x, [int(c["juez_v1"]) for c in casos], "^:", label="Juez v1 (sin regla factual)", color="#dc2626", linewidth=2, markersize=7)
    ax1.plot(x, [int(c["juez_v2"]) for c in casos], "D-", label="Juez v2 (recalibrado)", color="#7c3aed", linewidth=1.6, alpha=0.85)
    ax1.annotate("Desacuerdo v1-F6\n(alucinación fluida:\nJuez v1=4 vs Hum=1)", xy=(5, 4), xytext=(5.6, 2.2),
                 arrowprops={"arrowstyle": "->", "color": "#dc2626"}, fontsize=7.8, color="#991b1b", fontweight="bold")
    ax1.set_xticks(x)
    ax1.set_xticklabels(ids, rotation=45, ha="right", fontsize=8)
    ax1.set_ylim(0.5, 5.5)
    ax1.set_ylabel("Puntaje rúbrica (1–5)", fontsize=9.5)
    ax1.set_title("Calificaciones por Caso: Humanos vs. Modelo Juez", fontsize=10.5, fontweight="bold")
    ax1.grid(True, linestyle="--", alpha=0.35)
    ax1.legend(loc="lower right", fontsize=7.6)

    # Panel 2: Kappa ponderada por par comparado
    ax2 = axes[1]
    etiquetas = [p[0] for p in pares]
    kappas = [p[1]["kappa_ponderada"] for p in pares]
    colores = ["#16a34a", "#dc2626", "#dc2626", "#2563eb", "#2563eb"]
    bars = ax2.barh(etiquetas[::-1], kappas[::-1], color=colores[::-1], height=0.55)
    ax2.axvline(0.75, color="#0f172a", linestyle="--", linewidth=1.1, label="Meta calibración (κ >= 0.75)")
    ax2.set_xlim(0, 1.12)
    ax2.set_xlabel("Kappa ponderada de Cohen (κ)", fontsize=9.5)
    ax2.set_title("Calibración del Juez: Antes (v1) vs. Después (v2)", fontsize=10.5, fontweight="bold")
    ax2.grid(axis="x", linestyle="--", alpha=0.35)
    ax2.legend(loc="lower right", fontsize=8)
    for bar, k in zip(bars, kappas[::-1]):
        ax2.text(k + 0.02, bar.get_y() + bar.get_height() / 2, f"κ = {k:.2f}", va="center", fontsize=8.5, fontweight="bold")

    plt.tight_layout()
    plt.savefig(OUT_PNG, dpi=180, bbox_inches="tight")
    plt.close(fig)


def main() -> int:
    data = json.loads(CALIF_PATH.read_text(encoding="utf-8"))
    casos = data["casos"]
    paulo = [int(c["paulo"]) for c in casos]
    kevin = [int(c["kevin"]) for c in casos]
    j1 = [int(c["juez_v1"]) for c in casos]
    j2 = [int(c["juez_v2"]) for c in casos]

    pares = [
        ("paulo vs kevin (humanos)", metricas_par(paulo, kevin)),
        ("juez_v1 vs paulo", metricas_par(j1, paulo)),
        ("juez_v1 vs kevin", metricas_par(j1, kevin)),
        ("juez_v2 vs paulo", metricas_par(j2, paulo)),
        ("juez_v2 vs kevin", metricas_par(j2, kevin)),
    ]

    print(f"{'Par comparado':<28} {'Exacto':>8} {'±1':>8} {'Kappa ponderada':>16}")
    for nombre, m in pares:
        print(f"{nombre:<28} {m['exacto_pct']:>7.1f}% {m['mas_menos_1_pct']:>7.1f}% {m['kappa_ponderada']:>16.3f}")

    desacuerdos = [c["id"] for c in casos if abs(int(c["juez_v1"]) - int(c["paulo"])) >= 2]
    print(f"\nDesacuerdos graves en juez_v1 (|diff| >= 2): {', '.join(desacuerdos)}")
    generar_grafico(casos, pares)
    OUT_JSON.write_text(
        json.dumps({"pares": dict(pares), "desacuerdos_v1": desacuerdos}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Gráfico guardado en {OUT_PNG}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
