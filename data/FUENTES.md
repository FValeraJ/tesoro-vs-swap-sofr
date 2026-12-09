# Fuentes

| Archivo | Fuente | Detalle |
|---|---|---|
| `fedinvest_cierres_mes_2010_2026.csv` | TreasuryDirect, FedInvest *Historical Prices* | Precio de fin de día de todos los títulos negociables del Tesoro (letras, notas y bonos; sin TIPS ni notas flotantes), último día hábil de cada mes, enero 2010 a noviembre 2026 |
| `fed_gsw_cierres_mes.csv` | Reserva Federal, *Nominal Yield Curve* (Gürkaynak, Sack y Wright, feds200628.csv) | Tasas cero continuas (SVENY) a 1, 2, 3, 5, 7, 10, 20 y 30 años, último dato de cada mes |
| `tasas_tesoro_par.csv` | U.S. Treasury, *Daily Treasury Par Yield Curve Rates* | Rendimientos par diarios desde 2010 |

Los precios de FedInvest son valoraciones oficiales de fin de día, no operaciones cerradas. Las notas y bonos vienen en treintaidosavos (1/32 = 0.03125 por cada 100), lo que agrega ruido de hasta ~3 pb en los títulos de menos de un año.
