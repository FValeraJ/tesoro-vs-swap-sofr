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


# --- Formato Musto, Nini y Schwarz (2018): pares nota/bono con el mismo vencimiento ---
n = r[r["tipo"] == "nota"][["fecha", "vencimiento", "rendimiento"]]
b = r[r["tipo"] == "bono"][["fecha", "vencimiento", "rendimiento"]]
pares = n.merge(b, on=["fecha", "vencimiento"], suffixes=("_nota", "_bono"))
pares["dif_pb"] = (pares["rendimiento_nota"] - pares["rendimiento_bono"]) * 1e4
pares.to_csv(SALIDA / "pares_nota_bono.csv", index=False)
promedio = pares.groupby("fecha")["dif_pb"].mean()
par_2036 = pares[pares["vencimiento"] == "2036-02-15"].set_index("fecha")["dif_pb"]
par_2036.index = par_2036.index.to_period("M").to_timestamp()  # cada cierre se dibuja en su mes

fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.2), gridspec_kw={"width_ratios": [2.2, 1]})
a1.plot(promedio.index, promedio.values, color="#1f4e79", lw=1.6)
a1.axhline(0, color="#888", lw=0.8)
a1.set_title("Promedio de todos los pares con el mismo vencimiento", fontsize=10)
a1.set_ylabel("Rendimiento nota − rendimiento bono (pb)")
a1.text(0.01, 0.97, "Arriba de cero: el bono rinde menos (está más caro)",
        transform=a1.transAxes, va="top", fontsize=8.5, color="#555")
a2.plot(par_2036.index, par_2036.values, color="#c0392b", lw=1.8, marker="o", ms=3)
a2.axhline(0, color="#888", lw=0.8)
a2.set_title("El par que vence el 15-feb-2036", fontsize=10)
import matplotlib.dates as mdates
a2.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[2, 5, 8, 11]))
a2.xaxis.set_major_formatter(mdates.DateFormatter("%b-%y"))
a2.tick_params(axis="x", rotation=0, labelsize=8)
fig.suptitle("Nota y bono del Tesoro con el mismo vencimiento: cuánto rinde de más la nota",
             x=0.02, y=1.03, ha="left", fontweight="bold")
estilo.pie(fig, "Fuente: TreasuryDirect FedInvest, cierres de mes. Formato de Musto, Nini y Schwarz (2018). "
           "Cálculos propios.")
fig.savefig(SALIDA / "pares_nota_bono.png")
plt.close(fig)
