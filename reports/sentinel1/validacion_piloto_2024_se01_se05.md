# Validación del piloto Sentinel-1 (2024 SE01-SE05, umbral VH -17 dB)

Archivos: `data/raw/sentinel1/sentinel1_inec_epi_piloto_2024_se01..05.csv` (exportados desde GEE el 11-dic-2026).

## Estructura: correcta
- 120 filas = 24 provincias x 5 semanas, sin duplicados.
- Semanas domingo-sábado alineadas con el calendario corregido (2023-12-31 = 2024 SE01).
- Semanas con estado `sin_pixeles_validos`: SE01 19 provincias (solo 7 escenas), SE03 5, SE04 1, SE05 5.

## Resultado: el indicador NO es utilizable tal como está
1. **Montañas como "agua"**: Chimborazo 47-69 %, Cotopaxi 37-79 %, Bolívar 21-87 % (sombra/realce radar en pendientes; el umbral fijo no lo distingue).
2. **Porcentajes sobre áreas mínimas**: El Oro 11 % con 23.460 píxeles y 99-100 % con 42-45 píxeles; Esmeraldas 1 % frente a 57-60 % con ~120 píxeles (borde de franja orbital).
3. **Huecos alternos en la costa**: Guayas, Los Ríos, Manabí, Santa Elena y Santo Domingo solo tienen dato una semana de cada dos (revisita ~12 días con solo Sentinel-1A en órbita descendente).
4. Galápagos ~24 % constante: probablemente borde costero/oleaje; no relevante para el estudio.

## Ajustes necesarios antes de escalar a 2020-2026
- Cobertura mínima: anular la provincia-semana si los píxeles válidos < 50 % de los habituales.
- Máscara de terreno (pendiente SRTM < 5° o HAND) para excluir sombra radar andina.
- Detección de cambio respecto de una referencia seca (anomalía VH) en lugar de umbral fijo (método UN-SPIDER).
- Ventana de 12 días o última observación disponible, marcada, para cubrir la revisita.

## Método de detección de cambio v1 (UN-SPIDER adaptado), mismo periodo
Archivos: `data/raw/sentinel1/sentinel1_cambio_inec_2024_se01..05.csv`.
- Estructura: 120 filas, sin duplicados; 17-22 escenas por ventana de 12 días.
- Andes corregidos: Chimborazo 0,2-1,0 %, Cotopaxi 0,1-0,9 %, Bolívar 0,3-0,5 % (antes 37-87 %).
- Costa con dato todas las semanas desde SE02: Guayas 1,6-2,3 % y Los Ríos 1,2-1,5 %, los más altos de la costa, coherente con el inicio de lluvias.
- Pendiente: El Oro sin cobertura (11 píxeles; su órbita no tenía referencia en jul-oct 2019); Santa Elena 49,9 % de cobertura (justo bajo el umbral de 50 %); Loja 21 % y Cañar 40 % (cobertura parcial de órbitas).
- Con ventana de 12 días, semanas consecutivas pueden repetir la misma escena (valores iguales en pares): el indicador tiene resolución efectiva ~12 días.
- Ajuste v2: referencia jun-nov 2018 y 2019 por órbita y ambas pasadas (ascendente + descendente).

## Método v2 (referencia jun-nov 2018-2019, pasadas ascendente + descendente)
Archivos: `data/raw/sentinel1/sentinel1_cambio_v2_inec_2024_se01..05.csv`.
- 120 filas, sin duplicados; 33-38 escenas por ventana; 24/24 provincias observadas en las 5 semanas (cobertura válida = 100 %).
- El Oro ahora 1,0-1,6 %; Guayas 1,5-2,2 % y Los Ríos 1,2-1,4 % siguen siendo los más altos de la costa.
- Andes en 0,1-1,3 %; Galápagos ~0,1 %; rango total 0,07-2,23 %.
- Valores bajos y estables: en 5 semanas de enero no hay un evento de inundación grande que validar. La utilidad del indicador debe comprobarse en eventos conocidos (p. ej. inundaciones de la costa en marzo-abril de 2023 o 2025) antes de usarlo como predictor.

## Validación v2 sobre 2023 completo (52 semanas)

- Archivos: `data/raw/sentinel1/sentinel1_cambio_v2_inec_2023_se01..se52.csv` (52 CSV, 1.248 filas = 24 provincias × 52 semanas, sin duplicados).
- Todas las filas `estado_observacion = observada`; cobertura válida mínima 0,83; 33–40 escenas por ventana de 12 días.

### Patrón estacional
- Guayas y Los Ríos: 3–4,4 % de agua nueva entre SE1 y ~SE24 (pico Los Ríos 4,4 % en SE8–9), bajan a ~0,7–2 % en SE37–45 y suben de nuevo desde SE47. Coincide con la estación lluviosa costera (enero–mayo).
- Manabí: alto solo en SE1–5 (3,4–4,1 %), luego 0,3–0,5 %.
- Sierra y Amazonía: planos, < 1 %.

### Correlación de Spearman con lluvia CHIRPS (misma provincia, 2023)
| Provincia | ρ semana actual | ρ suma 4 semanas |
|---|---|---|
| Guayas | 0,61 | 0,76 |
| Los Ríos | 0,60 | 0,69 |
| Galápagos | 0,72 | 0,73 |
| Zamora Chinchipe | 0,31 | 0,13 |
| El Oro | −0,36 | — |
| Manabí | −0,60 | — |
| Santa Elena | −0,57 | — |
| Santo Domingo | −0,72 | — |
| Pichincha | −0,64 | — |
| Imbabura | −0,70 | — |

(ρ calculada por rangos sin scipy; un solo año, n = 52, no se corrigió autocorrelación: es evidencia exploratoria, no inferencial.)

### Interpretación y limitaciones
- El indicador es defendible como proxy de inundación en llanuras bajas (cuenca del Guayas). En provincias montañosas o con otra dinámica (vegetación, humedad del suelo, riego) la señal no sigue a la lluvia o va en contra.
- Resolución efectiva ~12 días: semanas consecutivas pueden repetir valores.
- Sin validación contra inundaciones observadas (p. ej., reportes de la SNGR); pendiente si hay tiempo.
