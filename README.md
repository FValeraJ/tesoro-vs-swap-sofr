# Banco de tesorería — Módulo 1: la curva del dólar

Un banco ficticio en dólares, construido módulo por módulo con datos públicos.
Este primer módulo arma la curva de tasas que usan todos los demás (NII/EVE, FTP, VaR).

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

## Referencias

- Svensson (1994), *Estimating and Interpreting Forward Interest Rates*.
- Gürkaynak, Sack y Wright (2007), *The U.S. Treasury Yield Curve: 1961 to the Present*.
- BCBS (2016), *Interest rate risk in the banking book*; BCBS d578 (2024), recalibración de choques.

Fuentes de datos en `data/FUENTES.md`. Solo datos públicos.
