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

fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.6), gridspec_kw={"width_ratios": [1, 1.3]})
a1.plot(t, tesoro, color="#1f4e79", lw=2.2, label="Bono del Tesoro")
a1.plot(t, swap, color="#bc6c25", lw=2.2, label="Swap SOFR")
a1.fill_between(t, swap, tesoro, color="#1f4e79", alpha=0.08)
for x in (10, 30):
    i = np.argmin(abs(t - x))
    a1.annotate(f"+{(tesoro[i] - swap[i]) * 100:.0f} pb", (x, (tesoro[i] + swap[i]) / 2),
                ha="center", va="center", fontsize=9, fontweight="bold", color="#1f4e79")
a1.set_xlabel("Años")
a1.set_ylabel("Tasa (%)")
a1.set_title(f"Las dos curvas al {ult['fecha'].iloc[0]:%d-%m-%Y}", fontsize=10)
a1.legend(fontsize=9, loc="lower right")

for plazo, color in [("2", "#7fb7be"), ("10", "#1f4e79"), ("30", "#bc6c25")]:
    a2.plot(w.index, w[plazo], color=color, lw=1.8, label=f"{plazo} años")
    a2.annotate(f"+{w[plazo].iloc[-1]:.0f} pb", (w.index[-1], w[plazo].iloc[-1]), xytext=(6, 0),
                textcoords="offset points", va="center", fontsize=9, color=color)
a2.axhline(0, color="#888", lw=0.8)
a2.set_ylabel("Tesoro − swap (pb)")
a2.set_title("Cuánto paga de más el Tesoro, por plazo", fontsize=10)
a2.legend(fontsize=9, loc="upper left")

fig.suptitle("El gobierno de EE. UU. paga más que un swap al mismo plazo",
             x=0.02, y=1.03, ha="left", fontweight="bold")
estilo.pie(fig, "Fuente: Eris Innovations (curva swap SOFR de cierre), TreasuryDirect FedInvest (curva del Tesoro propia). "
           "Swap convertido a base semestral. Cálculos propios.")
fig.savefig(SALIDA / "spread_swap_tesoro.png")
plt.close(fig)
