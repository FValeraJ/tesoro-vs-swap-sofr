# ¿Qué tan bien se puede armar la curva del Tesoro con todo el mercado?

[![pruebas](https://github.com/FValeraJ/tesoro-vs-swap-sofr/actions/workflows/pruebas.yml/badge.svg)](https://github.com/FValeraJ/tesoro-vs-swap-sofr/actions/workflows/pruebas.yml)

**La curva del dólar título por título, 2010–2026, validada contra la de la Reserva Federal y comparada con la curva swap SOFR.**

La curva par oficial del Tesoro usa solo los títulos recién emitidos. Quise ver qué pasa si
se usan los ~300 títulos que se negocian, y si el resultado se parece a lo que publica la Fed.

## Qué hace

1. **Toma todo el mercado.** Usa los precios de fin de día de TreasuryDirect FedInvest:
   letras, notas y bonos del Tesoro, unos 300–400 títulos por fecha, desde 2010.
   La curva par oficial del Tesoro solo mira los títulos recién emitidos; esta mira todos.
2. **Ajusta una curva Svensson** a los precios sucios de cada cierre de mes (203 cierres).
   - Los errores se miden en rendimiento: error de precio ÷ (duración × precio).
   - Pérdida robusta (soft L1) para que un título raro no tuerza la curva.
   - Filtros al estilo Gürkaynak-Sack-Wright: fuera lo que vence en menos de 3 meses
     y las notas/bonos con menos de 1 año.
3. **Valida contra la Fed.** Compara con la curva GSW que publica la Reserva Federal.
4. **Genera los seis choques de Basilea (IRRBB)** con los tamaños USD de la
   recalibración BCBS d578 (2024): paralelo 200, corto 300, largo 225 pb.

## Resultados

| Medida | Valor |
|---|---|
| Error mediano por título (promedio de los meses) | 1.7 pb |
| Percentil 90 del error | 4.8 pb |
| Diferencia absoluta mediana vs Fed a 2, 5 y 10 años | 0.6, 0.5 y 1.3 pb |
| Diferencia absoluta mediana vs Fed a 30 años | 5.0 pb |

Lo que la curva no explica también dice algo:

- **Bonos viejos a 10–13 años**, emitidos a 30 años, rinden ~20 pb menos que la curva.
  Svensson no puede seguir ese hueco entre notas y bonos.
- **La punta de 30 años** difiere más de la Fed. La Fed excluye los bonos a 20 años y
  los recién emitidos; aquí entran todos, así que el tramo largo pesa distinto.

## Tesoro contra swap SOFR

Con la curva del Tesoro armada, la comparé con la curva swap SOFR de cierre que publica
Eris Innovations (bolsa regulada por la CFTC; sus futuros de swaps cotizan en CME).

- **Validación de la curva swap:** contra Chatham Financial en tres fechas y ocho plazos,
  la diferencia va de 0 a 2.3 pb.
- **Ajuste de convención:** el swap paga anual con base Actual/360 y el Tesoro es semestral
  con base Actual/Actual. Primero llevé la tasa swap a base anual de 365 días
  (× 365/360) y después a capitalización semestral. A estas tasas, el conteo de días
  solo mueve el número unos 6 pb; los resultados ya lo incluyen.
- **Resultado al 30-11-2026:** el Tesoro rinde más que el swap a todos los plazos:
  +14 pb a 2 años, +40 pb a 10 y +63 pb a 30.

![Tesoro vs swap hoy](outputs/tesoro_vs_swap_hoy.png)
![Tesoro vs swap en el tiempo](outputs/tesoro_vs_swap_historia.png)

### Por qué pasa

La explicación que más se repite es el costo de balance: desde la crisis de 2008, cargar
un bono del Tesoro le cuesta capital a un banco y un swap casi no, así que el bono tiene
que pagar más (Jermann, 2020; Du, Hébert y Li, 2023).

En el tramo largo hay un factor más. Los fondos de pensiones y las aseguradoras necesitan
cubrir pasivos de muy larga duración y lo hacen recibiendo tasa fija en swaps. Esa demanda,
junto con el mismo costo de balance de los bancos, empuja hacia abajo la tasa swap a
30 años (Klingler y Sundaresan, 2019). Ayuda a entender por qué la brecha es mayor a
30 años que a 10. Este punto me lo hizo notar un comentario al post.

### Una aclaración sobre el precio de un préstamo

En el post y en el carrusel dije que poner precio a un préstamo partiendo del Tesoro en vez
del swap le carga 40 pb de más. Lo simplifiqué de más. Un banco no se fondea a la tasa del
Tesoro, y el spread de crédito se ajusta a la curva de referencia que se use. Lo que sí
sería un error es comparar un "Tesoro + X" con un "swap + Y" sin ajustar la diferencia
entre las dos curvas: ahí es donde estos 40 pb pesan.

Referencias: Jermann (2020), *Negative Swap Spreads and Limited Arbitrage*, Review of
Financial Studies; Du, Hébert y Li (2023), *Intermediary Balance Sheets and the Treasury
Yield Curve*, Journal of Financial Economics; Klingler y Sundaresan (2019), *An Explanation
of Negative Swap Spreads: Demand for Duration from Underfunded Pension Plans*, Journal of
Finance 74(2).

Los datos de Eris no se incluyen en el repositorio; `src/bajar_eris.py` los descarga.

## Gráficos

- `outputs/curva_todo_el_mercado.png`: todos los títulos y la curva ajustada.
- `outputs/caros_y_baratos.png`: qué título rinde más o menos que la curva.
- `outputs/validacion_vs_fed.png`: diferencia contra la Fed y calidad del ajuste en el tiempo.
- `outputs/curvas_fechas_clave.png`: la curva en 2020, 2021, 2023 y 2026.
- `outputs/escenarios_basilea.png`: los seis escenarios de choque.

## Cómo correrlo

```bash
pip install -r requirements.txt
python run_curva.py      # ~1 minuto
pytest                   # 7 pruebas
```

## Lo que sigue

Esta curva es la base para otras preguntas que me interesan: cuánto cambia el margen de un
banco cuando se mueven las tasas, cómo se le pone precio de fondeo a cada producto y cuánto
riesgo de mercado acumula un balance.

## Referencias

- Svensson (1994), *Estimating and Interpreting Forward Interest Rates*.
- Gürkaynak, Sack y Wright (2007), *The U.S. Treasury Yield Curve: 1961 to the Present*.
- BCBS (2016), *Interest rate risk in the banking book*; BCBS d578 (2024), recalibración de choques.

Fuentes de datos en `data/FUENTES.md`. Solo datos públicos.

---

© 2026 Freddy A. Valera Jiménez. Todos los derechos reservados. Puedes leer y citar este trabajo con atribución; para copiarlo o reutilizarlo, ver [LICENSE](LICENSE).
