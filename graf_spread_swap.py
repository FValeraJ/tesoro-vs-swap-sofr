"""Tesoro vs swap SOFR: las dos curvas hoy y cuánto rinde de más el Tesoro en el tiempo."""
import sys
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from src import estilo
from src.curva import par

estilo.aplicar()
SALIDA = Path("outputs")

# Curvas del último cierre
p = pd.read_csv(SALIDA / "parametros_svensson.csv", index_col=0, parse_dates=True)
e = pd.read_csv("data/eris_sofr_par_cierres_mes.csv", parse_dates=["fecha"])
ult = e[e["fecha"] == e["fecha"].max()].copy()
ult["plazo"] = (pd.to_datetime(ult["vencimiento"]) - ult["fecha"]).dt.days / 365.25
ult = ult[(ult["plazo"] >= 1) & (ult["plazo"] <= 30.5)].sort_values("plazo")
s = ult["par_pct"] / 100
ult["swap_sa"] = 2 * ((1 + s * 365 / 360) ** 0.5 - 1) * 100  # misma base semestral que el Tesoro
params = p.iloc[p.index.get_indexer([ult["fecha"].iloc[0]], method="nearest")[0]].values.astype(float)
t = np.linspace(1, 30, 120)
tesoro = np.array([par(x, params) * 100 for x in t])
swap = np.interp(t, ult["plazo"], ult["swap_sa"])

# Historia: Tesoro − swap (positivo = el Tesoro paga más)
w = -pd.read_csv(SALIDA / "spread_swap_tesoro.csv", index_col=0, parse_dates=True)

FUENTE = ("Fuente: Eris Innovations (curva swap SOFR de cierre), TreasuryDirect FedInvest (curva del Tesoro propia). "
          "Swap convertido a base semestral. Cálculos propios.")

# 1. Las dos curvas hoy
fig, a1 = plt.subplots(figsize=(9, 4.8))
a1.plot(t, tesoro, color="#1f4e79", lw=2.4, label="Bono del Tesoro")
a1.plot(t, swap, color="#bc6c25", lw=2.4, label="Swap SOFR")
a1.fill_between(t, swap, tesoro, color="#1f4e79", alpha=0.08)
for x in (2, 10, 30):
    i = np.argmin(abs(t - x))
    a1.annotate(f"+{(tesoro[i] - swap[i]) * 100:.0f} pb", (t[i], (tesoro[i] + swap[i]) / 2),
                xytext=(14, 0) if x == 2 else (0, 0), textcoords="offset points",
                ha="right" if x == 30 else ("left" if x == 2 else "center"), va="center", fontsize=10,
                fontweight="bold", color="#1f4e79")
a1.set_xlabel("Años")
a1.set_ylabel("Tasa (%)")
a1.set_title(f"El gobierno de EE. UU. paga más que un swap al mismo plazo ({ult['fecha'].iloc[0]:%d-%m-%Y})")
a1.legend(fontsize=9.5, loc="lower right")
estilo.pie(fig, FUENTE)
fig.savefig(SALIDA / "tesoro_vs_swap_hoy.png")
plt.close(fig)

# 2. La diferencia en el tiempo
fig, a2 = plt.subplots(figsize=(9, 4.8))
for plazo, color in [("30", "#bc6c25"), ("10", "#1f4e79"), ("2", "#7fb7be")]:
    a2.plot(w.index, w[plazo], color=color, lw=2, label=f"{plazo} años")
    a2.annotate(f"+{w[plazo].iloc[-1]:.0f} pb", (w.index[-1], w[plazo].iloc[-1]), xytext=(6, 0),
                textcoords="offset points", va="center", fontsize=9.5, color=color)
a2.axhline(0, color="#888", lw=0.8)
a2.set_ylabel("Tesoro − swap (pb)")
a2.set_title("Cuánto paga de más el Tesoro frente al swap, desde 2020")
a2.legend(fontsize=9.5, loc="upper left")
estilo.pie(fig, FUENTE)
fig.savefig(SALIDA / "tesoro_vs_swap_historia.png")
plt.close(fig)
