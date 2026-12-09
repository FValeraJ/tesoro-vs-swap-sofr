"""Estilo común de los gráficos de la serie."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

TINTA = "#1f2a36"
GRIS = "#8a94a0"
ACENTO = "#c0392b"
PALETA = ["#1f4e79", "#2e86ab", "#7fb7be", "#d4a373", "#bc6c25", "#6a4c93"]


def aplicar():
    plt.rcParams.update({
        "figure.dpi": 150,
        "savefig.dpi": 200,
        "savefig.bbox": "tight",
        "font.size": 10,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.labelcolor": TINTA,
        "axes.edgecolor": GRIS,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": "#e3e7eb",
        "grid.linewidth": 0.7,
        "xtick.color": TINTA,
        "ytick.color": TINTA,
        "legend.frameon": False,
        "text.color": TINTA,
    })


def pie(fig, texto: str):
    fig.text(0.01, -0.02, texto, fontsize=7.5, color=GRIS, ha="left", va="top")
