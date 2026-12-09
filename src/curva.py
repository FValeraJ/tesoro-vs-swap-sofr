"""Curva cero cupón del Tesoro de EE.UU. ajustada a todos los títulos del mercado.

Dos curvas, con usos distintos:

1. Svensson ajustada a precios (como la curva de la Reserva Federal de Gürkaynak, Sack y
   Wright, 2007, pero con letras incluidas). Suave, con todos los plazos, para análisis,
   escenarios y medir qué títulos están caros o baratos.
2. Bootstrap de la curva par publicada por el Tesoro. Reproduce exactamente los títulos
   de referencia; sirve para valorar.

Tasas cero en capitalización continua, plazos en años ACT/365.
"""
from __future__ import annotations

from datetime import date

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

from .titulos import Titulo, cupon_corrido, duracion_modificada, flujos, rendimiento

LIMITES_SVENSSON = ([-0.02, -0.20, -0.30, -0.30, 0.05, 2.0], [0.20, 0.20, 0.30, 0.30, 5.0, 30.0])


def svensson(t, b0, b1, b2, b3, tau1, tau2):
    t = np.maximum(np.asarray(t, dtype=float), 1e-6)
    x1, x2 = t / tau1, t / tau2
    f1 = (1 - np.exp(-x1)) / x1
    f2 = (1 - np.exp(-x2)) / x2
    return b0 + b1 * f1 + b2 * (f1 - np.exp(-x1)) + b3 * (f2 - np.exp(-x2))


def factor_descuento(t, parametros):
    t = np.asarray(t, dtype=float)
    return np.exp(-svensson(t, *parametros) * t)


def forward(t1, t2, parametros):
    """Tasa forward continua entre t1 y t2 años."""
    z1, z2 = svensson(t1, *parametros), svensson(t2, *parametros)
    return (z2 * t2 - z1 * t1) / (t2 - t1)


def a_semestral(tasa_continua):
    return 2 * (np.exp(np.asarray(tasa_continua) / 2) - 1)


def par(t, parametros):
    """Rendimiento par semestral para un bono a t años según la curva."""
    if t <= 0.5:
        return a_semestral(svensson(t, *parametros))

    def _par_exacto(n):  # n semestres completos, el caso que define la curva par
        df = factor_descuento(0.5 * np.arange(1, n + 1), parametros)
        return 2 * (1 - df[-1]) / df.sum()

    # Entre fechas de cupón se interpola: así no aparecen dientes por periodos incompletos.
    n = int(np.floor(t * 2 + 1e-9))
    peso = t * 2 - n
    if peso < 1e-9:
        return _par_exacto(n)
    return (1 - peso) * _par_exacto(n) + peso * _par_exacto(n + 1)


def preparar(titulos: list[Titulo], precios_limpios, fecha_valor: date) -> dict:
    """Precalcula flujos, precios sucios, rendimientos y escalas (no cambian en el ajuste)."""
    sucios = np.array([p + cupon_corrido(t, fecha_valor) for t, p in zip(titulos, precios_limpios)])
    rends = np.array([rendimiento(t, fecha_valor, p) for t, p in zip(titulos, precios_limpios)])
    durs = np.array([duracion_modificada(t, fecha_valor, y) for t, y in zip(titulos, rends)])
    tablas = [flujos(t, fecha_valor) for t in titulos]
    largos = np.array([len(t) for t, _ in tablas])
    return {"tablas": tablas, "sucios": sucios,
            "plazos_todos": np.concatenate([t for t, _ in tablas]),
            "montos_todos": np.concatenate([m for _, m in tablas]),
            "inicios": np.r_[0, np.cumsum(largos)[:-1]],
            "rendimientos": rends, "duraciones": durs, "escala": np.maximum(durs, 0.02) * sucios,
            "plazo": np.array([(t.vencimiento - fecha_valor).days / 365 for t in titulos])}


def precios_modelo(prep: dict, parametros) -> np.ndarray:
    vp = prep["montos_todos"] * factor_descuento(prep["plazos_todos"], parametros)
    return np.add.reduceat(vp, prep["inicios"])


def ajustar_svensson(prep: dict, robusto: bool = True, inicio=None) -> np.ndarray:
    """Minimiza errores de precio divididos entre duración × precio (≈ errores de rendimiento).

    Así un error de 1 pb pesa lo mismo en una letra a 3 meses que en un bono a 30 años.
    Con robusto=True, la pérdida soft-L1 (escala 5 pb) evita que un título con precio raro
    tuerza la curva.
    """
    def errores(p):
        return (precios_modelo(prep, p) - prep["sucios"]) / prep["escala"]

    corto = float(np.median(prep["rendimientos"][prep["plazo"] < 1])) if (prep["plazo"] < 1).any() else 0.03
    largo = float(np.median(prep["rendimientos"][prep["plazo"] > 10])) if (prep["plazo"] > 10).any() else 0.04
    inicios = [inicio] if inicio is not None else [
        [largo, corto - largo, 0.0, 0.0, t1, t2] for t1 in (0.5, 1.5, 3.0) for t2 in (6.0, 12.0)]
    mejor = None
    for x0 in inicios:
        r = least_squares(errores, x0, bounds=LIMITES_SVENSSON,
                          loss="soft_l1" if robusto else "linear", f_scale=0.0005)
        if mejor is None or r.cost < mejor.cost:
            mejor = r
    return mejor.x


def residuos_pb(titulos, precios_limpios, fecha_valor, parametros, prep=None, exacto=False) -> np.ndarray:
    """Rendimiento observado menos rendimiento según la curva (pb). Positivo = título barato.

    Por defecto usa la aproximación de primer orden (error de precio / (precio × duración)),
    que difiere del cálculo exacto en centésimas de pb para errores de pocos pb.
    """
    prep = prep or preparar(titulos, precios_limpios, fecha_valor)
    modelo = precios_modelo(prep, parametros)
    if not exacto:
        return (modelo - prep["sucios"]) / prep["escala"] * 1e4
    salida = []
    for t, sucio_modelo, y_obs in zip(titulos, modelo, prep["rendimientos"]):
        limpio_modelo = sucio_modelo - cupon_corrido(t, fecha_valor)
        salida.append((y_obs - rendimiento(t, fecha_valor, limpio_modelo)) * 1e4)
    return np.array(salida)


# --- Bootstrap de la curva par del Tesoro -------------------------------------------------

def bootstrap_par(plazos_par: dict[float, float]) -> pd.Series:
    """Tasas cero continuas en una grilla semestral a partir de rendimientos par (%).

    Hasta 1 año los rendimientos del Tesoro ya son de letras (sin cupón): se toman como
    tasas cero semestrales. Desde 1 año, cada bono par a n semestres se descuenta con los
    factores ya calculados y se despeja el último. Entre plazos publicados se interpola
    linealmente el rendimiento par.
    """
    xs = np.array(sorted(plazos_par))
    ys = np.array([plazos_par[x] for x in xs]) / 100
    grilla = np.arange(0.5, xs.max() + 1e-9, 0.5)
    par_grilla = np.interp(grilla, xs, ys)
    df = []
    for i, (t, c) in enumerate(zip(grilla, par_grilla)):
        if t <= 1.0:
            df.append((1 + c / 2) ** (-2 * t))
        else:
            cup = c / 2
            df.append((1 - cup * sum(df)) / (1 + cup))
    df = np.array(df)
    cortos = xs[xs < 0.5]
    serie = pd.Series(-np.log(df) / grilla, index=grilla)
    for t in cortos:
        y = plazos_par[t] / 100
        serie.loc[t] = 2 * np.log1p(y / 2)
    return serie.sort_index()


# --- Escenarios regulatorios de riesgo de tasa (IRRBB, Basilea) ----------------------------

# Tamaño de los choques para USD en pb: (paralelo, corto, largo).
# BCBS d368 (2016) y la recalibración BCBS d578 (julio 2024, vigente desde enero 2026).
CHOQUES_USD = {"basilea_2016": (200, 300, 150), "basilea_2024": (200, 300, 225)}


def choques_basilea(t, calibracion: str = "basilea_2024") -> pd.DataFrame:
    """Los seis escenarios estándar de Basilea para IRRBB, en puntos porcentuales por plazo."""
    paralelo, corto, largo = CHOQUES_USD[calibracion]
    t = np.asarray(t, dtype=float)
    d_corto = corto * np.exp(-t / 4) / 100
    d_largo = largo * (1 - np.exp(-t / 4)) / 100
    return pd.DataFrame({
        "paralelo_sube": np.full_like(t, paralelo / 100),
        "paralelo_baja": np.full_like(t, -paralelo / 100),
        "empinamiento": -0.65 * np.abs(d_corto) + 0.9 * np.abs(d_largo),
        "aplanamiento": 0.8 * np.abs(d_corto) - 0.6 * np.abs(d_largo),
        "corto_sube": d_corto,
        "corto_baja": -d_corto,
    }, index=t)
