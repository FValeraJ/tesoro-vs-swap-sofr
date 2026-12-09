"""Spread swap: tasa swap SOFR (Eris) menos rendimiento par del Tesoro (curva propia)."""
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
from src import estilo

estilo.aplicar()
SALIDA = Path("outputs")
w = pd.read_csv(SALIDA / "spread_swap_tesoro.csv", index_col=0, parse_dates=True)

fig, ax = plt.subplots(figsize=(9, 4.6))
for plazo, color in [("2", "#7fb7be"), ("10", "#1f4e79"), ("30", "#bc6c25")]:
    ax.plot(w.index, w[plazo], color=color, lw=1.8, label=f"{plazo} años")
    ax.annotate(f"{w[plazo].iloc[-1]:.0f} pb", (w.index[-1], w[plazo].iloc[-1]),
                xytext=(6, 0), textcoords="offset points", va="center", fontsize=9, color=color)
ax.axhline(0, color="#888", lw=0.8)
ax.set_ylabel("Swap SOFR − Tesoro (pb)")
ax.set_title("El bono del Tesoro rinde más que el swap del mismo plazo")
ax.legend(fontsize=9, loc="lower left")
ax.text(0.99, 0.03, "Debajo de cero: el bono del Tesoro rinde más que el swap del mismo plazo",
        transform=ax.transAxes, va="bottom", ha="right", fontsize=8.5, color="#555")
estilo.pie(fig, "Fuente: Eris Innovations (curva swap SOFR de cierre), TreasuryDirect FedInvest (curva del Tesoro propia). "
           "Swap convertido a base semestral. Cálculos propios.")
fig.savefig(SALIDA / "spread_swap_tesoro.png")
plt.close(fig)
