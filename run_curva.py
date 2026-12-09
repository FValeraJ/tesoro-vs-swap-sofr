"""Módulo 1 del banco ficticio: la curva de tasas del dólar.

Ajusta una curva Svensson a todos los títulos del Tesoro (letras, notas y bonos) de cada
cierre de mes desde 2010, la valida contra la curva par del Tesoro y la de la Reserva
Federal, y aplica los seis choques de Basilea a la curva más reciente.
"""
from datetime import date
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src import estilo
from src.curva import (ajustar_svensson, choques_basilea, par, preparar, residuos_pb, svensson)
from src.titulos import Titulo, rendimiento

SALIDA = Path("outputs")
SALIDA.mkdir(exist_ok=True)
FUENTE = ("Fuente: TreasuryDirect FedInvest (precios de fin de día de todos los títulos), "
          "U.S. Treasury (curva par), Reserva Federal (Gürkaynak, Sack y Wright). Cálculos propios.")
estilo.aplicar()
TIPOS = {"L": "letra", "N": "nota", "B": "bono"}
COLOR_TIPO = {"letra": "#7fb7be", "nota": "#1f4e79", "bono": "#bc6c25"}
PLAZOS_GSW = {"y1": 1, "y2": 2, "y3": 3, "y5": 5, "y7": 7, "y10": 10, "y20": 20, "y30": 30}


def cargar_precios(ruta="data/fedinvest_cierres_mes_2010_2026.csv"):
    p = pd.read_csv(ruta, dtype={"cusip": str})
    p["fecha"] = pd.to_datetime(p["fecha"]).dt.date
    p["vencimiento"] = pd.to_datetime(p["vencimiento"], format="%m/%d/%Y").dt.date
    p["tipo"] = p["tipo"].map(TIPOS)
    p["cupon"] = p["tasa"] / 100
    return p[p["fin_de_dia"] > 0]


def titulos_del_dia(df, fv):
    """Filtros al estilo Gürkaynak-Sack-Wright: fuera lo que vence en menos de 3 meses
    (precio dominado por liquidez de fin de vida) y las notas/bonos con menos de 1 año,
    cuyo último cupón los vuelve casi letras pero cotizan en 1/32 y meten ruido."""
    d = df[(df["fecha"] == fv)].copy()
    dias = np.array([(v - fv).days for v in d["vencimiento"]])
    d = d[(dias > 91) & ((d["tipo"] == "letra") | (dias > 365))]
    titulos = [Titulo(r.cusip, r.tipo, r.cupon, r.vencimiento) for r in d.itertuples()]
    return titulos, d["fin_de_dia"].tolist(), d


def main():
    precios = cargar_precios()
    gsw = pd.read_csv("data/fed_gsw_cierres_mes.csv", parse_dates=["fecha"])
    gsw["mes"] = gsw["fecha"].dt.to_period("M")
    fechas = sorted(precios["fecha"].unique())

    filas, residuos_todos, parametros = [], [], {}
    previo = None
    for fv in fechas:
        titulos, limpios, d = titulos_del_dia(precios, fv)
        prep = preparar(titulos, limpios, fv)
        p = ajustar_svensson(prep, robusto=True)
        if previo is not None:  # segundo arranque desde la curva del mes anterior
            p2 = ajustar_svensson(prep, robusto=True, inicio=previo)
            costo = lambda q: np.sum(np.abs(residuos_pb(titulos, limpios, fv, q, prep)))
            if costo(p2) < costo(p):
                p = p2
        previo = p
        parametros[fv] = p
        res = residuos_pb(titulos, limpios, fv, p, prep)
        d = d.assign(residuo_pb=res, rendimiento=prep["rendimientos"], plazo=prep["plazo"], fecha=fv)
        residuos_todos.append(d[["fecha", "cusip", "tipo", "cupon", "vencimiento", "plazo",
                                 "fin_de_dia", "rendimiento", "residuo_pb"]])
        fila = {"fecha": fv, "titulos": len(titulos), "letras": int((d["tipo"] == "letra").sum()),
                "error_mediano_pb": float(np.median(np.abs(res))),
                "error_p90_pb": float(np.percentile(np.abs(res), 90)),
                **{f"cero_{k}": float(svensson(k, *p) * 100) for k in (0.25, 1, 2, 5, 10, 30)}}
        g = gsw[gsw["mes"] == pd.Period(fv, "M")]
        if len(g):
            for col, t in PLAZOS_GSW.items():
                fila[f"dif_gsw_{t}a_pb"] = (svensson(t, *p) * 100 - float(g[col].iloc[0])) * 100
        filas.append(fila)

    resumen = pd.DataFrame(filas)
    resumen.round(4).to_csv(SALIDA / "curva_ajuste_por_mes.csv", index=False)
    pd.DataFrame({f: v for f, v in parametros.items()},
                 index=["beta0", "beta1", "beta2", "beta3", "tau1", "tau2"]).T.to_csv(SALIDA / "parametros_svensson.csv")
    residuos = pd.concat(residuos_todos, ignore_index=True)
    residuos.round(4).to_csv(SALIDA / "residuos_por_titulo.csv", index=False)

    ultima = fechas[-1]
    p = parametros[ultima]
    r_ult = residuos[residuos["fecha"] == ultima]
    t_grid = np.linspace(1 / 12, 30, 400)

    # 1. Todo el mercado en un día
    par_tesoro = pd.read_csv("data/tasas_tesoro_par.csv", parse_dates=["fecha"])
    fila_par = par_tesoro[par_tesoro["fecha"].dt.date == ultima].iloc[0]
    plazos_par = {0.0833: "1 Mo", 0.25: "3 Mo", 0.5: "6 Mo", 1: "1 Yr", 2: "2 Yr", 3: "3 Yr", 5: "5 Yr",
                  7: "7 Yr", 10: "10 Yr", 20: "20 Yr", 30: "30 Yr"}
    fig, ax = plt.subplots(figsize=(9, 4.8))
    for tipo, color in COLOR_TIPO.items():
        x = r_ult[r_ult["tipo"] == tipo]
        ax.scatter(x["plazo"], x["rendimiento"] * 100, s=12, color=color, alpha=0.8, label=f"{tipo.capitalize()}s ({len(x)})")
    ax.plot(t_grid, [par(t, p) * 100 for t in t_grid], color=estilo.TINTA, lw=2, label="Curva ajustada (rendimiento par)")
    ax.scatter(list(plazos_par), [fila_par[c] for c in plazos_par.values()], marker="D", s=30,
               facecolor="white", edgecolor=estilo.ACENTO, zorder=5, label="Curva par del Tesoro")
    ax.set_xlabel("Años al vencimiento")
    ax.set_ylabel("Rendimiento (%)")
    ax.set_title(f"Una curva para {len(r_ult)} títulos del Tesoro ({ultima:%d-%m-%Y})")
    ax.legend(fontsize=8.5, loc="lower right")
    estilo.pie(fig, FUENTE)
    fig.savefig(SALIDA / "curva_todo_el_mercado.png")
    plt.close(fig)

    # 2. Caros y baratos
    fig, ax = plt.subplots(figsize=(9, 4.2))
    for tipo, color in COLOR_TIPO.items():
        x = r_ult[r_ult["tipo"] == tipo]
        ax.scatter(x["plazo"], x["residuo_pb"], s=14, color=color, alpha=0.85, label=tipo.capitalize() + "s")
    ax.axhline(0, color=estilo.GRIS, lw=0.8)
    ax.set_ylim(-15, 15)
    ax.set_xlabel("Años al vencimiento")
    ax.set_ylabel("Rendimiento observado − curva (pb)")
    ax.set_title("Arriba de cero, el título rinde más que la curva: está barato")
    ax.legend(fontsize=8.5)
    estilo.pie(fig, FUENTE + " Eje recortado a ±15 pb.")
    fig.savefig(SALIDA / "caros_y_baratos.png")
    plt.close(fig)

    # 3. Validación contra la Fed en cada cierre de mes
    fechas_ts = pd.to_datetime(resumen["fecha"])
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for t, color in [(2, "#7fb7be"), (10, "#1f4e79"), (30, "#bc6c25")]:
        axes[0].plot(fechas_ts, resumen[f"dif_gsw_{t}a_pb"], color=color, lw=1.2, label=f"{t} años")
    axes[0].axhline(0, color=estilo.GRIS, lw=0.8)
    axes[0].set_ylabel("Nuestra curva − curva de la Fed (pb)")
    axes[0].set_title("Diferencia contra la Fed", fontsize=11)
    axes[0].legend(fontsize=8)
    axes[1].plot(fechas_ts, resumen["error_mediano_pb"], color=estilo.TINTA, lw=1.4, label="Mediana")
    axes[1].plot(fechas_ts, resumen["error_p90_pb"], color=estilo.GRIS, lw=1, label="Percentil 90")
    axes[1].set_ylabel("Error absoluto por título (pb)")
    axes[1].set_title("Qué tan bien ajusta cada mes", fontsize=11)
    axes[1].legend(fontsize=8)
    fig.suptitle("La curva coincide con la de la Reserva Federal en todos los cierres desde 2010",
                 x=0.01, y=1.04, ha="left", fontweight="bold", fontsize=13)
    estilo.pie(fig, FUENTE)
    fig.savefig(SALIDA / "validacion_vs_fed.png")
    plt.close(fig)

    # 4. Curvas en fechas clave
    claves = [date(2020, 3, 31), date(2021, 12, 31), date(2023, 10, 31), ultima]
    fig, ax = plt.subplots(figsize=(9, 4.4))
    for fv, color in zip(claves, ["#9fb7cc", "#7fb7be", estilo.ACENTO, estilo.TINTA]):
        fv = min(parametros, key=lambda x: abs((x - fv).days))
        ax.plot(t_grid, svensson(t_grid, *parametros[fv]) * 100, lw=2, color=color, label=f"{fv:%b %Y}")
    ax.set_xlabel("Años")
    ax.set_ylabel("Tasa cero (%)")
    ax.set_title("La curva del dólar en cuatro momentos")
    ax.legend(fontsize=8.5)
    estilo.pie(fig, FUENTE)
    fig.savefig(SALIDA / "curvas_fechas_clave.png")
    plt.close(fig)

    # 5. Escenarios de Basilea sobre la curva más reciente
    choques = choques_basilea(t_grid)
    base = svensson(t_grid, *p) * 100
    nombres = {"paralelo_sube": "Paralelo +200", "paralelo_baja": "Paralelo −200",
               "empinamiento": "Empinamiento", "aplanamiento": "Aplanamiento",
               "corto_sube": "Corto +300", "corto_baja": "Corto −300"}
    fig, ax = plt.subplots(figsize=(9, 4.6))
    ax.plot(t_grid, base, color=estilo.TINTA, lw=2.6, label="Curva actual")
    for (c, nombre), color in zip(nombres.items(), estilo.PALETA):
        ax.plot(t_grid, base + choques[c].values, lw=1.4, color=color, ls="--", label=nombre)
    ax.set_xlabel("Años")
    ax.set_ylabel("Tasa cero (%)")
    ax.set_title("Los seis escenarios de Basilea para el riesgo de tasa del balance")
    ax.legend(fontsize=8, ncol=2)
    estilo.pie(fig, FUENTE + "\nChoques USD de la recalibración BCBS d578 (2024): paralelo 200, corto 300, largo 225 pb.")
    fig.savefig(SALIDA / "escenarios_basilea.png")
    plt.close(fig)
    tabla_choques = choques_basilea([0.25, 1, 2, 5, 10, 20, 30]).round(3)
    tabla_choques.index.name = "plazo_anios"
    tabla_choques.to_csv(SALIDA / "escenarios_basilea_pp.csv")

    # Resumen en consola
    print(f"Cierres ajustados: {len(fechas)} ({fechas[0]} a {fechas[-1]})")
    print(f"Títulos por cierre: {resumen['titulos'].min()}–{resumen['titulos'].max()}")
    print("Error absoluto mediano por título (pb), promedio de los meses:", round(resumen["error_mediano_pb"].mean(), 2))
    print("Percentil 90 promedio (pb):", round(resumen["error_p90_pb"].mean(), 2))
    for t in PLAZOS_GSW.values():
        c = f"dif_gsw_{t}a_pb"
        print(f"Dif. vs Fed {t:>2}a: media {resumen[c].mean():6.2f} pb, abs. mediana {resumen[c].abs().median():5.2f} pb")
    print(f"\nÚltimo cierre {ultima}: {len(r_ult)} títulos; error mediano {np.median(np.abs(r_ult['residuo_pb'])):.2f} pb")
    print("Parámetros:", np.round(p, 4))
    print("Más baratos:\n", r_ult.nlargest(5, "residuo_pb")[["cusip", "tipo", "cupon", "vencimiento", "residuo_pb"]].round(2).to_string())
    print("Más caros:\n", r_ult.nsmallest(5, "residuo_pb")[["cusip", "tipo", "cupon", "vencimiento", "residuo_pb"]].round(2).to_string())
    for tipo in COLOR_TIPO:
        x = residuos[residuos["tipo"] == tipo]["residuo_pb"]
        print(f"Residuo mediano histórico {tipo}s: {x.median():.2f} pb")


if __name__ == "__main__":
    main()
