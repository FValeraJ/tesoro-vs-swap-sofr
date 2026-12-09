"""Gráfico: los bonos viejos de 30 años contra las notas que vencen en las mismas fechas."""
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from src import estilo

estilo.aplicar()
SALIDA = Path("outputs")
FUENTE = "Fuente: TreasuryDirect FedInvest, cierre del 30-11-2026. Cálculos propios."

r = pd.read_csv(SALIDA / "residuos_por_titulo.csv", parse_dates=["fecha", "vencimiento"])
primera_vez = r.groupby("cusip")["fecha"].min()
u = r[r["fecha"] == r["fecha"].max()].copy()

# Año de emisión: la primera vez que el título aparece en los datos (si ya existía en 2010,
# se asume emitido a 30 años). Con eso se separan los bonos emitidos a 20 y a 30 años.
u["emision"] = [p.year if p > pd.Timestamp("2010-03-01") else v.year - 30
                for p, v in zip(u["cusip"].map(primera_vez), u["vencimiento"])]
u["plazo_original"] = u["vencimiento"].dt.year - u["emision"]
u["rend_pct"] = u["rendimiento"] * 100

ventana = u[(u["plazo"] >= 5) & (u["plazo"] <= 20)]
notas = ventana[ventana["tipo"] == "nota"]
bonos = ventana[ventana["tipo"] == "bono"]
viejos = bonos[(bonos["plazo_original"] == 30) & (bonos["emision"].between(2006, 2010))]
veinte = bonos[bonos["plazo_original"] == 20]

fig, ax = plt.subplots(figsize=(9, 4.8))
ax.scatter(notas["plazo"], notas["rend_pct"], s=18, color="#1f4e79",
           label="Notas (emitidas a 10 años o menos)")
ax.scatter(viejos["plazo"], viejos["rend_pct"], s=34, color="#c0392b", zorder=3,
           label="Bonos viejos: emitidos a 30 años en 2006–2010")
ax.scatter(veinte["plazo"], veinte["rend_pct"], s=18, color="#bc6c25", alpha=0.8,
           label="Bonos emitidos a 20 años desde 2020")

# El par que lo explica todo: mismo vencimiento, distinto rendimiento.
nota = u[(u["cusip"] == "91282CPZ8")].iloc[0]
bono = u[(u["cusip"] == "912810FT0")].iloc[0]
ax.annotate("", xy=(bono["plazo"], bono["rend_pct"]), xytext=(nota["plazo"], nota["rend_pct"]),
            arrowprops=dict(arrowstyle="<->", color="#222", lw=1.2))
ax.text(5.2, 5.05,
        "Ambos vencen el 15-feb-2036\n"
        f"Nota: {nota['rend_pct']:.2f}%   Bono de 2006: {bono['rend_pct']:.2f}%\n"
        f"Diferencia: {(nota['rendimiento'] - bono['rendimiento']) * 1e4:.0f} pb (la flecha)",
        ha="left", va="center", fontsize=8.5,
        bbox=dict(boxstyle="round,pad=0.4", fc="white", ec="#ccc"))

ax.set_xlabel("Años al vencimiento")
ax.set_ylabel("Rendimiento (%)")
ax.set_title("Mismo emisor, misma fecha de vencimiento, distinto rendimiento")
ax.legend(fontsize=8.5, loc="lower right")
estilo.pie(fig, FUENTE)
fig.savefig(SALIDA / "bonos_viejos.png")
plt.close(fig)
