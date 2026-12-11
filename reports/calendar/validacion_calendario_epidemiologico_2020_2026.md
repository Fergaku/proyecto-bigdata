# Validación del calendario epidemiológico ecuatoriano

## Regla aplicada

El MSP define una semana epidemiológica de **domingo a sábado**. Para numerarla se usa el año y número ISO del lunes equivalente; esta es una transformación de etiqueta, no una equivalencia de intervalos ISO lunes-domingo.

## Resultado

- Período: 2020–2026.
- Filas: 366.
- Validación: **APROBADA**.
- Ancla verificada: SE 10 de 2013 = 2013-03-03 a 2013-03-09, como publica el boletín de dengue MSP.

| Año epidemiológico | Semanas |
| --- | ---: |
| 2020 | 53 |
| 2021 | 52 |
| 2022 | 52 |
| 2023 | 52 |
| 2024 | 52 |
| 2025 | 52 |
| 2026 | 53 |

## Alcance

Este calendario es la dimensión temporal canónica para nuevas extracciones. No corrige ni reagrupa los CSV existentes: CHIRPS y Open-Meteo actuales permanecen en semanas ISO hasta una actividad posterior, que deberá recalcularlos desde observaciones diarias.

## Fuente

- Definición MSP: https://www.salud.gob.ec/wp-content/uploads/2021/06/INFOGRAFIA-NACIONALCOVID19-COE-NACIONAL-08h00-15062021.pdf
- Ancla dengue MSP: https://www.salud.gob.ec/boletin-epidemiologico-no-10-de-la-situacion-de-dengue-en-el-ecuador-2013/

## Errores

- Ninguno.
