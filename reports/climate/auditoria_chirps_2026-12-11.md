# Auditoría de CHIRPS provincial heredado

## Dictamen

**No versionar ni usar como lluvia canónica todavía.** Se conserva sin cambios `data/raw/chirps/chirps_provincial_semanal_2020_2026.csv`, pero no debe alimentar Spark, el modelo ni el dashboard hasta reextraerlo con cartografía INEC y semanas epidemiológicas.

## Fuente identificada

- Colección declarada: `UCSB-CHG/CHIRPS/DAILY` en Google Earth Engine.
- Producto: CHIRPS v2 diario, precipitación de 0,05° agregada espacialmente como media de píxeles dentro del polígono provincial y luego acumulada en siete días.
- Escala declarada en script y CSV: 5.566 m.
- Página oficial: <https://www.chc.ucsb.edu/data/chirps>.
- Cobertura del producto v2 según la fuente: 1981 a casi presente; CHIRPS v3 está disponible y la producción de v2 termina después de diciembre de 2026. No se cambia a v3 en esta fase porque el enunciado y la exportación existente se basan en v2; requerirá decisión explícita posterior.
- Uso/licencia comunicado por CHC: datos en dominio público en la medida permitida por ley.

## Perfil del CSV heredado

| Control | Resultado |
| --- | --- |
| Filas | 8.424 |
| Provincias DPA | 24, códigos `01`–`24` |
| Rango de intervalos | 2020-01-06 a 2026-09-28, intervalos de 7 días |
| Lluvia mínima y máxima | 0,0 a 441,082 mm semanales |
| Nulos | 0 en columnas publicadas |
| Estadístico espacial declarado | media de píxeles CHIRPS en polígono provincial |
| Inicio de ventanas | 8.424 lunes; 0 domingos |

## Hallazgos que bloquean la publicación canónica

1. **Calendario incorrecto.** Todas las ventanas comienzan lunes y el script local usa semanas ISO. El proyecto requiere semanas epidemiológicas ecuatorianas domingo–sábado.
2. **Claves duplicadas.** Hay 24 duplicados en `provincia × anio × semana`: para cada provincia, `2024-SE01` representa tanto 2024-01-01 a 2024-01-08 como 2024-12-30 a 2025-01-06. El último intervalo cruza de año y su etiqueta es errónea.
3. **Etiquetas inconsistentes con la fecha.** Hay 48 filas cuya clave `anio`/`semana` no coincide con la semana ISO derivada de `fecha_inicio`; afectan los dos intervalos que comienzan 2024-12-30 y 2025-12-29.
4. **Cartografía no aprobada.** El script Earth Engine apunta al asset remoto `projects/calcium-aria-419017/assets/provincias_earth_engine`, creado desde el flujo anterior de geoBoundaries. No se ha modificado ni se ha verificado contra las geometrías INEC DPA_2020.
5. **Nombres no normalizados.** El CSV contiene `Manabi` y `Sucumbios`, mientras la dimensión INEC publica `Manabí` y `Sucumbíos`. El DPA permite el mapeo, pero la discrepancia debe eliminarse en la nueva exportación.
6. **Procedencia incompleta.** No hay manifiesto con hash del asset/cartografía, fecha de exportación de Earth Engine, tarea de exportación ni consulta de disponibilidad de CHIRPS.

## Reextracción propuesta

1. Generar un archivo de carga Earth Engine desde el GeoJSON INEC validado, sin modificar el asset remoto existente.
2. Cuando haya una cuenta Earth Engine autorizada, subirlo como asset nuevo y registrar su identificador, fecha, hash y 24 DPA.
3. Usar el calendario epidemiológico como lista de `fecha_inicio` domingo y `fecha_fin_exclusiva` domingo siguiente. Cada reducción debe incluir exactamente esos siete días.
4. Conservar una exportación sin geometría por provincia × semana epidemiológica, más cobertura y manifiesto.
5. Validar 24 provincias, unicidad DPA × año epidemiológico × semana, lluvia no negativa y ausencia de semanas incompletas. Los faltantes se reportan, nunca se convierten en cero.
6. Calcular rezagos 1–4 solo después de aprobar la nueva tabla; el desplazamiento no puede cruzar provincias ni saltar huecos de cobertura.

## Limitaciones que se conservarán

- CHIRPS es una estimación de lluvia en rejilla, no un pluviómetro provincial.
- La media espacial depende de límites provinciales y escala de reducción.
- La fuente advierte que sus estimaciones satelitales pueden subestimar precipitación extrema en terreno complejo.
- La exportación y la evidencia de Earth Engine requerirán una cuenta académica y una acción manual de Tasks; esta auditoría no modifica activos remotos.
