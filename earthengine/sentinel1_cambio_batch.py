"""Envía a Earth Engine una tarea de exportación por semana epidemiológica (Sentinel-1, método v2).

Es la misma lógica que earthengine/sentinel1_cambio_agua_epidemiologica_inec.js (v2),
traducida a la API de Python para no lanzar cientos de tareas a mano en el Code Editor.

Uso (desde la raíz del repo, con el .venv activo):
    pip install earthengine-api            # una sola vez
    earthengine authenticate               # una sola vez, abre el navegador
    python earthengine/sentinel1_cambio_batch.py --anio 2023 --dry-run   # solo lista semanas
    python earthengine/sentinel1_cambio_batch.py --anio 2023
    python earthengine/sentinel1_cambio_batch.py --anio 2020 --directo   # sin Drive

Modo --directo: pide cada semana a GEE como consulta interactiva (getInfo) y escribe el
CSV directamente en data/raw/sentinel1/. Es el mismo cálculo; solo cambia el canal de salida.
Las consultas interactivas tienen menos memoria y tiempo (~5 min) que las tareas de exportación:
si una semana falla, se informa y se puede reenviar en modo exportación. Omite los CSV que ya
existen, así que se puede relanzar sin duplicar trabajo.

Semanas: se leen del calendario epidemiológico corregido del repo
(data/processed/calendar/dim_calendario_epidemiologico_2020_2026.csv).
Salida: CSV en la carpeta de Drive 'proyecto-bigdata', uno por semana:
    sentinel1_cambio_v2_inec_{anio}_se{nn}.csv  -> mover a data/raw/sentinel1/
"""
from __future__ import annotations

import argparse
import csv
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

GEE_PROJECT = "calcium-aria-419017"
PROVINCES_ASSET = "projects/calcium-aria-419017/assets/provincias_inec_dpa_2020_earth_engine"
CALENDARIO = Path("data/processed/calendar/dim_calendario_epidemiologico_2020_2026.csv")
SALIDA_DIRECTA = Path("data/raw/sentinel1")

REFERENCE_WINDOWS = [("2018-06-01", "2018-12-01"), ("2019-06-01", "2019-12-01")]
DIFFERENCE_THRESHOLD = 1.25
SLOPE_MAX = 5
JRC_PERMANENT_MONTHS = 10
WINDOW_DAYS = 12
MIN_COVERAGE = 0.5
SCALE_METERS = 200
SIMPLIFY_METERS = 100
COLUMNS = ["codigo_provincia", "provincia", "fecha_inicio", "fecha_fin_exclusiva",
           "ventana_inicio", "escenas_s1_ventana", "fecha_ultima_escena", "pixeles_validos",
           "pixeles_analizables", "cobertura_valida", "porcentaje_agua_nueva",
           "estado_observacion", "metodo", "escala_m"]
METODO = ("cambio VH despues/antes > 1.25 (dB) vs mediana jun-nov 2018-2019 por orbita (asc+desc); "
          "mascaras JRC seasonality>10 y pendiente>5")


def semanas(anio: int, desde: int, hasta: int) -> list[tuple[int, str]]:
    with CALENDARIO.open(encoding="utf-8") as f:
        filas = [r for r in csv.DictReader(f) if int(r["anio_epi"]) == anio]
    return [(int(r["semana_epi"]), r["fecha_inicio"]) for r in filas
            if desde <= int(r["semana_epi"]) <= hasta]


def construir(ee):
    provinces_full = ee.FeatureCollection(PROVINCES_ASSET).select(
        ["codigo_dpa", "provincia"], ["codigo_provincia", "provincia"])
    provinces = provinces_full.map(lambda f: f.simplify(SIMPLIFY_METERS))
    region = provinces_full.geometry().bounds()
    permanent = (ee.Image("JRC/GSW1_4/GlobalSurfaceWater").select("seasonality")
                 .unmask(0).gt(JRC_PERMANENT_MONTHS))
    slope = ee.Terrain.slope(ee.Image("WWF/HydroSHEDS/03VFDEM"))
    analyzable = permanent.Not().And(slope.lte(SLOPE_MAX))
    s1 = (ee.ImageCollection("COPERNICUS/S1_GRD").filterBounds(region)
          .filter(ee.Filter.eq("instrumentMode", "IW"))
          .filter(ee.Filter.eq("resolution_meters", 10))
          .filter(ee.Filter.listContains("transmitterReceiverPolarisation", "VH"))
          .select("VH"))
    reference = s1.filterDate(*REFERENCE_WINDOWS[0]).merge(s1.filterDate(*REFERENCE_WINDOWS[1]))

    def change(image):
        before = (reference
                  .filter(ee.Filter.eq("relativeOrbitNumber_start", image.get("relativeOrbitNumber_start")))
                  .filter(ee.Filter.eq("orbitProperties_pass", image.get("orbitProperties_pass")))
                  .median())
        water = image.divide(before).gt(DIFFERENCE_THRESHOLD).rename("agua_nueva")
        return water.updateMask(analyzable).set("system:time_start", image.get("system:time_start"))

    def week_stats(fecha_inicio: str):
        week_start = ee.Date(fecha_inicio)
        week_end = week_start.advance(1, "week")
        window_start = week_end.advance(-WINDOW_DAYS, "day")
        scenes = s1.filterDate(window_start, week_end)
        water = scenes.map(change).sort("system:time_start").mosaic()
        stack = water.addBands(analyzable.selfMask().rename("analizable"))
        stats = stack.reduceRegions(
            collection=provinces,
            reducer=ee.Reducer.mean().combine(reducer2=ee.Reducer.count(), sharedInputs=True),
            scale=SCALE_METERS, tileScale=16)
        props = {
            "fecha_inicio": week_start.format("YYYY-MM-dd"),
            "fecha_fin_exclusiva": week_end.format("YYYY-MM-dd"),
            "ventana_inicio": window_start.format("YYYY-MM-dd"),
            "escenas_s1_ventana": scenes.size(),
            "fecha_ultima_escena": ee.Algorithms.If(
                scenes.size().gt(0),
                ee.Date(scenes.aggregate_max("system:time_start")).format("YYYY-MM-dd"), None),
            "metodo": METODO,
            "escala_m": SCALE_METERS,
        }

        def finish(f):
            valid = ee.Number(ee.Algorithms.If(f.get("agua_nueva_count"), f.get("agua_nueva_count"), 0))
            base = ee.Number(ee.Algorithms.If(f.get("analizable_count"), f.get("analizable_count"), 0))
            coverage = ee.Number(ee.Algorithms.If(base.gt(0), valid.divide(base), 0))
            ok = coverage.gte(MIN_COVERAGE)
            mean = ee.Number(ee.Algorithms.If(f.get("agua_nueva_mean"), f.get("agua_nueva_mean"), 0))
            return f.setGeometry(None).set(props).set({
                "pixeles_validos": valid,
                "pixeles_analizables": base,
                "cobertura_valida": coverage,
                "porcentaje_agua_nueva": ee.Algorithms.If(ok, mean.multiply(100), None),
                "estado_observacion": ee.Algorithms.If(
                    ok, "observada",
                    ee.Algorithms.If(valid.gt(0), "cobertura_insuficiente", "sin_escenas_s1")),
            })

        return stats.map(finish).select(COLUMNS)

    return week_stats


def descargar_directo(week_stats, nombre: str, inicio: str) -> str:
    """Calcula una semana con getInfo y la guarda como CSV con las mismas columnas que el export."""
    destino = SALIDA_DIRECTA / f"{nombre}.csv"
    datos = week_stats(inicio).getInfo()
    filas = [f["properties"] for f in datos["features"]]
    if len(filas) != 24:
        raise RuntimeError(f"se esperaban 24 provincias y llegaron {len(filas)}")
    temporal = destino.with_suffix(".csv.tmp")
    with temporal.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        w.writeheader()
        for fila in sorted(filas, key=lambda r: str(r.get("codigo_provincia"))):
            w.writerow({c: ("" if fila.get(c) is None else fila.get(c)) for c in COLUMNS})
    temporal.replace(destino)
    return str(destino)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--anio", type=int, required=True)
    parser.add_argument("--desde", type=int, default=1, help="primera semana epidemiológica")
    parser.add_argument("--hasta", type=int, default=53, help="última semana epidemiológica")
    parser.add_argument("--dry-run", action="store_true", help="solo lista las semanas, no envía tareas")
    parser.add_argument("--directo", action="store_true",
                        help="calcula con getInfo y escribe en data/raw/sentinel1/ (sin Drive)")
    parser.add_argument("--hilos", type=int, default=4, help="semanas en paralelo en modo --directo")
    args = parser.parse_args()

    lista = semanas(args.anio, args.desde, args.hasta)
    if not lista:
        raise SystemExit(f"No hay semanas {args.desde}-{args.hasta} de {args.anio} en {CALENDARIO}")
    for semana, inicio in lista:
        print(f"{args.anio} SE{semana:02d} desde {inicio}")
    if args.dry_run:
        return

    import ee  # earthengine-api
    ee.Initialize(project=GEE_PROJECT)
    week_stats = construir(ee)
    if args.directo:
        SALIDA_DIRECTA.mkdir(parents=True, exist_ok=True)
        pendientes = []
        for semana, inicio in lista:
            nombre = f"sentinel1_cambio_v2_inec_{args.anio}_se{semana:02d}"
            if (SALIDA_DIRECTA / f"{nombre}.csv").exists():
                print(f"ya existe {nombre}.csv, se omite")
            else:
                pendientes.append((nombre, inicio))
        fallidas = []
        with ThreadPoolExecutor(max_workers=args.hilos) as pool:
            futuros = {pool.submit(descargar_directo, week_stats, n, i): n for n, i in pendientes}
            for fut in as_completed(futuros):
                nombre = futuros[fut]
                try:
                    print(f"ok {fut.result()}")
                except Exception as e:  # noqa: BLE001 - se informa y se sigue con las demás semanas
                    fallidas.append(nombre)
                    print(f"FALLÓ {nombre}: {e}")
        print(f"Listo: {len(pendientes) - len(fallidas)} escritas, {len(fallidas)} fallidas")
        if fallidas:
            print("Relanza el mismo comando para reintentar solo las que faltan.")
        return
    for semana, inicio in lista:
        nombre = f"sentinel1_cambio_v2_inec_{args.anio}_se{semana:02d}"
        tarea = ee.batch.Export.table.toDrive(
            collection=week_stats(inicio), description=nombre, folder="proyecto-bigdata",
            fileNamePrefix=nombre, fileFormat="CSV", selectors=COLUMNS)
        tarea.start()
        print(f"enviada {nombre} (id {tarea.id})")
    print("Sigue el avance en la pestaña Tasks de code.earthengine.google.com")


if __name__ == "__main__":
    main()
