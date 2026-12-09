"""Títulos del Tesoro de EE.UU.: flujos, cupón corrido y rendimiento.

Convenciones del mercado de Treasuries:
- Letras (bills): un solo pago de 100 al vencimiento, sin cupón.
- Notas y bonos: cupón fijo semestral, pagado en el día del vencimiento cada 6 meses.
- Cupón corrido con base ACT/ACT (días reales del período).
- Precios por cada 100 de nominal, limpios (sin cupón corrido).
- Rendimiento con capitalización semestral (bond-equivalent yield).
"""
from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date
from functools import lru_cache

import numpy as np
import pandas as pd
from scipy.optimize import brentq


@dataclass(frozen=True)
class Titulo:
    cusip: str
    tipo: str            # "letra", "nota" o "bono"
    cupon: float         # tasa anual en decimal (0 para letras)
    vencimiento: date

    @property
    def es_letra(self) -> bool:
        return self.tipo == "letra" or self.cupon == 0


def _restar_meses(d: date, meses: int) -> date:
    """Resta meses ajustando al último día del mes si hace falta (como DateOffset)."""
    total = d.year * 12 + (d.month - 1) - meses
    y, m = divmod(total, 12)
    m += 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


@lru_cache(maxsize=200_000)
def fechas_cupon(t: Titulo, fecha_valor: date) -> list[date]:
    """Fechas de pago desde el vencimiento hacia atrás, cada 6 meses, hasta pasar fecha_valor."""
    fechas, k = [], 0
    while True:
        f = _restar_meses(t.vencimiento, 6 * k)
        fechas.append(f)
        if f <= fecha_valor:
            break
        k += 1
    return sorted(fechas)


def flujos(t: Titulo, fecha_valor: date) -> tuple[np.ndarray, np.ndarray]:
    """(plazos en años ACT/365, montos por 100) de los pagos posteriores a fecha_valor."""
    if t.es_letra:
        return (np.array([(t.vencimiento - fecha_valor).days / 365.0]), np.array([100.0]))
    fechas = [f for f in fechas_cupon(t, fecha_valor) if f > fecha_valor]
    montos = np.full(len(fechas), 100 * t.cupon / 2)
    montos[-1] += 100
    plazos = np.array([(f - fecha_valor).days / 365.0 for f in fechas])
    return plazos, montos


def cupon_corrido(t: Titulo, fecha_valor: date) -> float:
    if t.es_letra:
        return 0.0
    fechas = fechas_cupon(t, fecha_valor)
    anterior = fechas[0]
    proximo = fechas[1]
    return 100 * t.cupon / 2 * (fecha_valor - anterior).days / (proximo - anterior).days


def _periodos(t: Titulo, fecha_valor: date) -> tuple[np.ndarray, np.ndarray]:
    """Períodos semestrales fraccionarios hasta cada pago (convención de calle)."""
    if t.es_letra:
        return np.array([(t.vencimiento - fecha_valor).days / 365.0 * 2]), np.array([100.0])
    fechas = fechas_cupon(t, fecha_valor)
    anterior, proximo = fechas[0], fechas[1]
    fraccion = (proximo - fecha_valor).days / (proximo - anterior).days
    _, montos = flujos(t, fecha_valor)
    return fraccion + np.arange(len(montos)), montos


def precio_sucio(t: Titulo, fecha_valor: date, rendimiento: float) -> float:
    n, montos = _periodos(t, fecha_valor)
    return float(np.sum(montos / (1 + rendimiento / 2) ** n))


def rendimiento(t: Titulo, fecha_valor: date, precio_limpio: float) -> float:
    """Rendimiento al vencimiento (semestral) que reproduce el precio limpio."""
    objetivo = precio_limpio + cupon_corrido(t, fecha_valor)
    return brentq(lambda y: precio_sucio(t, fecha_valor, y) - objetivo, -0.2, 1.0, xtol=1e-12)


def duracion_modificada(t: Titulo, fecha_valor: date, rend: float) -> float:
    n, montos = _periodos(t, fecha_valor)
    vp = montos / (1 + rend / 2) ** n
    macaulay = np.sum(vp * n / 2) / np.sum(vp)
    return float(macaulay / (1 + rend / 2))


def leer_fedinvest(ruta: str, fecha_valor: date) -> pd.DataFrame:
    """Lee un archivo diario de precios de FedInvest (TreasuryDirect).

    Columnas del archivo (sin encabezado): CUSIP, tipo, tasa, vencimiento, fecha de call,
    precio de compra, precio de venta, precio de fin de día. Se usan solo letras, notas y
    bonos con cupón fijo (se excluyen TIPS y notas flotantes) y el precio de fin de día.
    """
    crudo = pd.read_csv(ruta, header=None, dtype=str)
    crudo = crudo.iloc[:, :8]
    crudo.columns = ["cusip", "tipo", "tasa", "vencimiento", "call", "compra", "venta", "fin_de_dia"]
    mapa = {"MARKET BASED BILL": "letra", "MARKET BASED NOTE": "nota", "MARKET BASED BOND": "bono"}
    crudo["tipo"] = crudo["tipo"].str.strip().map(mapa)
    crudo = crudo.dropna(subset=["tipo"]).copy()
    crudo["cupon"] = pd.to_numeric(crudo["tasa"].str.rstrip("%"), errors="coerce").fillna(0) / 100
    crudo["vencimiento"] = pd.to_datetime(crudo["vencimiento"], format="%m/%d/%Y").dt.date
    for c in ["compra", "venta", "fin_de_dia"]:
        crudo[c] = pd.to_numeric(crudo[c], errors="coerce")
    crudo = crudo[(crudo["fin_de_dia"] > 0) & (crudo["vencimiento"] > fecha_valor)]
    return crudo[["cusip", "tipo", "cupon", "vencimiento", "compra", "venta", "fin_de_dia"]].reset_index(drop=True)
