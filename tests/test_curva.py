from datetime import date

import numpy as np
import pytest

from src.curva import (ajustar_svensson, bootstrap_par, choques_basilea, factor_descuento, par,
                       preparar, residuos_pb, svensson)
from src.titulos import Titulo, cupon_corrido, flujos, precio_sucio, rendimiento

FV = date(2026, 11, 30)
VERDAD = [0.045, -0.01, -0.02, 0.015, 1.2, 9.0]


def _mercado():
    titulos = []
    for i, meses in enumerate([1, 2, 3, 4, 6, 9, 12]):
        titulos.append(Titulo(f"L{i}", "letra", 0.0, date(2026 + (11 + meses - 1) // 12, (11 + meses - 1) % 12 + 1, 28)))
    for i, (anios, cup) in enumerate([(2, 0.04), (3, 0.0375), (5, 0.04), (7, 0.0425), (10, 0.045),
                                      (15, 0.05), (20, 0.0475), (25, 0.045), (30, 0.0475)]):
        titulos.append(Titulo(f"N{i}", "nota" if anios <= 10 else "bono", cup, date(2026 + anios, 11, 15)))
    precios = []
    for t in titulos:
        plazos, montos = flujos(t, FV)
        precios.append(float(np.sum(montos * factor_descuento(plazos, VERDAD))) - cupon_corrido(t, FV))
    return titulos, precios


def test_rendimiento_y_precio_son_inversos():
    t = Titulo("X", "nota", 0.0425, date(2033, 8, 15))
    y = rendimiento(t, FV, 98.5)
    assert precio_sucio(t, FV, y) - cupon_corrido(t, FV) == pytest.approx(98.5, abs=1e-8)


def test_bono_a_la_par_rinde_su_cupon_en_fecha_de_pago():
    t = Titulo("P", "nota", 0.05, date(2031, 11, 15))
    assert rendimiento(t, date(2026, 11, 15), 100.0) == pytest.approx(0.05, abs=1e-10)


def test_ajuste_recupera_la_curva_verdadera():
    titulos, precios = _mercado()
    prep = preparar(titulos, precios, FV)
    p = ajustar_svensson(prep, robusto=False)
    plazos = np.array([0.25, 1, 2, 5, 10, 20, 30])
    assert np.max(np.abs(svensson(plazos, *p) - svensson(plazos, *VERDAD))) < 5e-5  # < 0.5 pb
    assert np.max(np.abs(residuos_pb(titulos, precios, FV, p, prep))) < 0.5


def test_ajuste_robusto_ignora_un_precio_errado():
    titulos, precios = _mercado()
    precios = list(precios)
    precios[11] -= 3.0  # un título 3 puntos por debajo de su valor
    p = ajustar_svensson(preparar(titulos, precios, FV), robusto=True)
    res = residuos_pb(titulos, precios, FV, p)
    assert abs(res[11]) > 30
    assert np.median(np.abs(np.delete(res, 11))) < 2


def test_bootstrap_curva_plana():
    z = bootstrap_par({0.5: 4.0, 1: 4.0, 2: 4.0, 5: 4.0, 10: 4.0})
    assert np.allclose(z.values, 2 * np.log(1.02), atol=1e-12)


def test_par_reproduce_la_curva_plana():
    p = [2 * np.log(1.02), 0, 0, 0, 1.0, 5.0]
    assert par(5, p) == pytest.approx(0.04, abs=1e-10)


def test_choques_basilea_usd():
    c = choques_basilea([0.0001, 30])
    assert c["paralelo_sube"].iloc[0] == pytest.approx(2.0)
    assert c["corto_sube"].iloc[0] == pytest.approx(3.0, abs=1e-3)
    assert c["corto_sube"].iloc[1] == pytest.approx(3.0 * np.exp(-7.5), abs=1e-6)
    assert c["empinamiento"].iloc[0] == pytest.approx(-0.65 * 3.0, abs=1e-3)
    assert c["empinamiento"].iloc[1] == pytest.approx(-0.65 * 3 * np.exp(-7.5) + 0.9 * 2.25 * (1 - np.exp(-7.5)), abs=1e-6)
