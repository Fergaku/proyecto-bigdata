"""Construye las dimensiones provinciales canónicas a partir de INEC validado.

No descarga ni altera datos fuente. Separa atributos geográficos estables de
la población anual para evitar atribuir una población de un año a otro o
duplicar el GeoJSON de geometrías oficiales validadas.
"""

from __future__ import annotations

import hashlib
import json
import unicodedata
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

CARTOGRAPHY = Path("data/processed/cartography/dim_provincias_inec_dpa_2020.csv")
GEOJSON = Path("data/extracted/cartography/provincias_inec_dpa_2020_validado.geojson")
POPULATION = Path("data/extracted/population/poblacion_provincial_inec_epp_revision_2024_2020_2026.csv")
OUTPUT_DIR = Path("data/processed/dimensions")
FACT_DIR = Path("data/processed/facts")
DIMENSION = OUTPUT_DIR / "dim_provincia_inec_dpa_2020.csv"
POPULATION_FACT = FACT_DIR / "fact_poblacion_provincia_anual_inec_epp_revision_2024.csv"
MANIFEST = OUTPUT_DIR / "manifiesto_dim_provincial_inec_2020.json"
REPORT = Path("reports/dimensions/validacion_dim_provincial_inec_2020.md")
EXPECTED_CODES = {f"{number:02d}" for number in range(1, 25)}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def normalise(value: object) -> str:
    text = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode()
    return " ".join(text.lower().replace("-", " ").split())


def read_sources() -> tuple[pd.DataFrame, pd.DataFrame]:
    for required in (CARTOGRAPHY, GEOJSON, POPULATION):
        if not required.exists():
            raise FileNotFoundError(
                f"Falta {required}. Ejecute primero el extractor INEC correspondiente; "
                "este constructor no inventa ni descarga entradas."
            )
    geography = pd.read_csv(CARTOGRAPHY, dtype={"codigo_provincia": "string"})
    population = pd.read_csv(POPULATION, dtype={"codigo_provincia": "string"})
    geography["codigo_provincia"] = geography["codigo_provincia"].str.zfill(2)
    population["codigo_provincia"] = population["codigo_provincia"].str.zfill(2)
    return geography, population


def build(geography: pd.DataFrame, population: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    dimension_columns = [
        "codigo_provincia", "provincia", "nombre_publicado_inec", "tipo_geometria",
        "superficie_geodesica_calculada_km2", "perimetro_geodesico_calculado_km",
        "vertices", "bbox_min_lon", "bbox_min_lat", "bbox_max_lon", "bbox_max_lat",
        "geometria_valida", "crs", "fuente_geometria", "version_fuente", "metodo_superficie",
    ]
    dimension = geography.loc[:, dimension_columns].copy().sort_values("codigo_provincia")
    dimension["referencia_geometria"] = str(GEOJSON)
    dimension["uso_superficie"] = (
        "Control técnico y denominador potencial para densidad; no es superficie oficial publicada"
    )
    fact_columns = [
        "codigo_provincia", "provincia", "anio", "poblacion", "fecha_referencia",
        "tipo_dato", "fuente", "hoja_origen", "fila_origen_excel",
    ]
    fact = population.loc[:, fact_columns].copy().sort_values(["anio", "codigo_provincia"])
    return dimension, fact


def validate(dimension: pd.DataFrame, fact: pd.DataFrame) -> list[str]:
    errors: list[str] = []
    codes = set(dimension["codigo_provincia"])
    if len(dimension) != 24:
        errors.append(f"La dimensión tiene {len(dimension)} filas; se esperaban 24")
    if codes != EXPECTED_CODES:
        errors.append("Los códigos DPA de dimensión no son exactamente 01–24")
    if dimension["codigo_provincia"].duplicated().any():
        errors.append("Hay códigos DPA duplicados en la dimensión")
    if not dimension["geometria_valida"].astype(str).str.lower().eq("true").all():
        errors.append("La dimensión contiene geometrías no válidas")
    if dimension["superficie_geodesica_calculada_km2"].isna().any() or (dimension["superficie_geodesica_calculada_km2"] <= 0).any():
        errors.append("Hay superficies geodésicas ausentes o no positivas")
    if len(fact) != 168:
        errors.append(f"El hecho poblacional tiene {len(fact)} filas; se esperaban 168")
    if fact.duplicated(["codigo_provincia", "anio"]).any():
        errors.append("Hay claves provincia × año duplicadas en población")
    if not set(fact["codigo_provincia"]).issubset(codes):
        errors.append("Hay población sin provincia en la dimensión")
    if set(fact["anio"]) != set(range(2020, 2027)):
        errors.append("Los años de población no son exactamente 2020–2026")
    if fact["poblacion"].isna().any() or (fact["poblacion"] <= 0).any():
        errors.append("Hay población ausente o no positiva")
    names = dimension.set_index("codigo_provincia")["provincia"].to_dict()
    mismatch = fact.loc[fact.apply(lambda row: normalise(row["provincia"]) != normalise(names.get(row["codigo_provincia"], "")), axis=1)]
    if not mismatch.empty:
        errors.append("Hay nombres de población que no corresponden a la dimensión")
    return errors


def write_report(dimension: pd.DataFrame, fact: pd.DataFrame, errors: list[str]) -> None:
    status = "APROBADA" if not errors else "RECHAZADA"
    totals = fact.groupby("anio", as_index=False)["poblacion"].sum()
    total_rows = "\n".join(f"| {row.anio} | {row.poblacion:,} |" for row in totals.itertuples(index=False))
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        f"""# Validación de la dimensión provincial canónica

## Resultado

- Estado: **{status}**.
- Dimensión geográfica: {len(dimension)} provincias, códigos DPA 01–24.
- Hecho poblacional: {len(fact)} filas, grano provincia × año, 2020–2026.
- Geometrías válidas heredadas: {int(dimension['geometria_valida'].astype(str).str.lower().eq('true').sum())}/{len(dimension)}.

## Contrato de datos

`dim_provincia_inec_dpa_2020.csv` contiene atributos geográficos estables y una referencia al GeoJSON INEC validado. `fact_poblacion_provincia_anual_inec_epp_revision_2024.csv` contiene población a 30 de junio de cada año. La unión permitida es `codigo_provincia`; para hechos semanales se deberá unir población por el año de la fecha epidemiológica, sin rellenar años ausentes.

La columna `superficie_geodesica_calculada_km2` es un cálculo técnico WGS84 heredado de la validación cartográfica. No se presenta como superficie oficial de INEC y no se calcula densidad en esta fase.

## Totales de población heredados

| Año | Población provincial total |
| --- | ---: |
{total_rows}

## Errores

{chr(10).join('- ' + error for error in errors) if errors else '- Ninguno.'}
""",
        encoding="utf-8",
    )


def main() -> None:
    geography, population = read_sources()
    dimension, fact = build(geography, population)
    errors = validate(dimension, fact)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    FACT_DIR.mkdir(parents=True, exist_ok=True)
    dimension.to_csv(DIMENSION, index=False)
    fact.to_csv(POPULATION_FACT, index=False)
    write_report(dimension, fact, errors)
    manifest = {
        "producto": "Dimensión provincial canónica para el proyecto",
        "grano_dimension": "una fila por provincia",
        "grano_poblacion": "una fila por provincia y año",
        "clave_unica": "codigo_provincia (DPA, texto de dos dígitos)",
        "entradas": [
            {"archivo": str(CARTOGRAPHY), "sha256": sha256(CARTOGRAPHY)},
            {"archivo": str(GEOJSON), "sha256": sha256(GEOJSON)},
            {"archivo": str(POPULATION), "sha256": sha256(POPULATION)},
        ],
        "salidas": [str(DIMENSION), str(POPULATION_FACT), str(REPORT)],
        "reglas": [
            "No se copian geometrías al CSV; se conserva referencia al GeoJSON INEC validado.",
            "No se sustituye población faltante por cero.",
            "La superficie geodésica calculada no se declara como cifra oficial.",
        ],
        "validacion": "aprobada" if not errors else "rechazada",
        "errores": errors,
        "fecha_generacion_utc": datetime.now(UTC).isoformat(),
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    if errors:
        raise SystemExit("Dimensión rechazada; revise el reporte antes de usarla.")
    print(f"Dimensión provincial validada: {len(dimension)} provincias; población: {len(fact)} filas")


if __name__ == "__main__":
    main()
