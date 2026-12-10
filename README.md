# proyecto-bigdata

Proyecto final de Procesamiento Masivo de Datos: alerta temprana de dengue.

## Extracción de gacetas del MSP

Ejecutar desde la raíz del repositorio:

```bash
.venv/bin/python ingestion/extract_dengue.py
```

El extractor localiza en cada PDF la página que contiene `DENGUE` y el
encabezado `PROVINCIA ... TOTAL`. A partir de ese encabezado identifica las
columnas acumulado anterior, semana actual y acumulado, y usa el borde de
`TOTAL` para excluir el mapa lateral. No depende de una página ni de un
rectángulo fijo. Normaliza las 24 provincias y agrega su código DPA.

Una fila se acepta solo si el acumulado anterior + los casos semanales es igual
al acumulado publicado; el total de las 24 provincias debe ser igual al total
nacional. Las celdas semanales vacías se convierten en 0 únicamente cuando los
dos acumulados publicados son iguales, lo que lo prueba aritméticamente. Una
provincia ausente no se inventa: el PDF se reporta como error.

Resultados generados:

- `data/extracted/dengue_historico.csv`: registros que superaron validación.
- `data/extracted/cobertura_dengue.csv`: estado por PDF, año y semana.
- `data/extracted/errores_dengue.csv`: documentos descartados y causa.
- `data/extracted/regresion_antes_refactor/`: copia de los resultados previos.

En el lote local de 2024, las SE 01–09 tienen formatos tempranos que omiten
provincias de la tabla. Se conservan como errores de cobertura, no como ceros.
La SE 07 además declara SE 06 en su contenido, por lo que requiere revisar la
fuente de descarga antes de incorporarse al histórico.
