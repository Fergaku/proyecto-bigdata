"""Extrae población provincial anual del tabulado oficial INEC EPP Revisión 2024.

Conserva el XLSX original y genera una tabla normalizada de 2020–2026. No
modifica la dimensión provincial previa ni asigna población a años ausentes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import unicodedata
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import requests

SOURCE_URL = "https://www.ecuadorencifras.gob.ec/documentos/web-inec/Poblacion_y_Demografia/Proyecciones_Poblacionales/censo_2022/revision_2024_areas/Tabulados_Estimacion_Proyeccion_v2.xlsx"
RAW = Path("data/raw/population/inec_epp_revision_2024_original.xlsx")
OUTPUT = Path("data/extracted/population/poblacion_provincial_inec_epp_revision_2024_2020_2026.csv")
MANIFEST = Path("data/extracted/population/manifiesto_procedencia_inec_epp_revision_2024.json")
REPORT = Path("reports/population/validacion_poblacion_provincial_inec_epp_revision_2024.md")
CARTOGRAPHY_DIM = Path("data/processed/cartography/dim_provincias_inec_dpa_2020.csv")
START_YEAR, END_YEAR = 2020, 2026


def normalize(value: object) -> str:
    plain = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode().lower()
    return " ".join(plain.replace("-", " ").split())


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def ensure_raw(refresh: bool) -> None:
    RAW.parent.mkdir(parents=True, exist_ok=True)
    if RAW.exists() and not refresh:
        return
    response = requests.get(SOURCE_URL, timeout=300)
    response.raise_for_status()
    if not response.content.startswith(b"PK"):
        raise ValueError("La respuesta de INEC no parece ser un XLSX")
    RAW.write_bytes(response.content)


def find_table(sheet: pd.DataFrame) -> tuple[int, int, dict[int, int]]:
    header_row = header_col = None
    for row in range(len(sheet)):
        for col in range(sheet.shape[1]):
            if str(sheet.iat[row, col]).strip() == "Código Provincia":
                header_row, header_col = row, col
                break
        if header_row is not None:
            break
    if header_row is None or header_col is None:
        raise ValueError("No se encontró el encabezado Código Provincia en la hoja 2.1")
    year_row = header_row + 1
    total_columns: dict[int, int] = {}
    for col in range(header_col + 3, sheet.shape[1]):
        value = sheet.iat[year_row, col]
        if isinstance(value, (int, float)) and not pd.isna(value) and START_YEAR <= int(value) <= END_YEAR:
            if str(sheet.iat[year_row + 1, col]).strip() != "Hombre":
                raise ValueError(f"Encabezado inesperado para {int(value)}")
            total_columns[int(value)] = col + 2
    expected = set(range(START_YEAR, END_YEAR + 1))
    if set(total_columns) != expected:
        raise ValueError(f"Años no encontrados en la hoja 2.1: {sorted(expected - set(total_columns))}")
    return header_row, header_col, total_columns


def extract() -> tuple[pd.DataFrame, dict[int, int], int]:
    sheet = pd.read_excel(RAW, sheet_name="2.1", header=None)
    header_row, header_col, total_columns = find_table(sheet)
    rows: list[dict[str, object]] = []
    national_totals: dict[int, int] | None = None
    for row in range(header_row + 3, len(sheet)):
        code_raw, name, age = sheet.iat[row, header_col], sheet.iat[row, header_col + 1], sheet.iat[row, header_col + 2]
        if str(code_raw).strip() == "Total Nacional":
            national_totals = {year: int(sheet.iat[row, col]) for year, col in total_columns.items()}
            continue
        if str(age).strip() != "Total" or pd.isna(code_raw):
            continue
        code = str(code_raw).split(".")[0].zfill(2)
        for year, col in total_columns.items():
            population = int(sheet.iat[row, col])
            rows.append({
                "codigo_provincia": code, "provincia": str(name).strip(), "anio": year,
                "poblacion": population, "fecha_referencia": f"{year}-06-30",
                "tipo_dato": "estimación" if year <= 2022 else "proyección",
                "fuente": "INEC, Estimaciones y Proyecciones de Población, Revisión 2024",
                "hoja_origen": "2.1", "fila_origen_excel": row + 1,
            })
    if national_totals is None:
        raise ValueError("No se encontró Total Nacional en la hoja 2.1")
    result = pd.DataFrame(rows).sort_values(["anio", "codigo_provincia"])
    return result, national_totals, header_row + 1


def validate(result: pd.DataFrame, national_totals: dict[int, int]) -> list[str]:
    errors: list[str] = []
    expected_codes = {f"{number:02d}" for number in range(1, 25)}
    if result.duplicated(["codigo_provincia", "anio"]).any():
        errors.append("Hay claves provincia × año duplicadas")
    if set(result["codigo_provincia"]) != expected_codes:
        errors.append("Los códigos DPA no son exactamente 01–24")
    if result["poblacion"].isna().any() or (result["poblacion"] <= 0).any():
        errors.append("Hay poblaciones nulas o no positivas")
    for year, national in national_totals.items():
        provincial_sum = int(result.loc[result["anio"] == year, "poblacion"].sum())
        if provincial_sum != national:
            errors.append(f"La suma provincial {year} ({provincial_sum}) no coincide con total nacional ({national})")
    if CARTOGRAPHY_DIM.exists():
        cartography = pd.read_csv(CARTOGRAPHY_DIM, dtype={"codigo_provincia": "string"})
        expected_names = {str(row.codigo_provincia).zfill(2): normalize(row.provincia) for row in cartography.itertuples(index=False)}
        names = result[["codigo_provincia", "provincia"]].drop_duplicates()
        mismatches = names.loc[names.apply(lambda row: expected_names.get(row.codigo_provincia) != normalize(row.provincia), axis=1)]
        if not mismatches.empty:
            errors.append("Hay nombres provinciales sin correspondencia con cartografía INEC")
    return errors


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="Vuelve a descargar exclusivamente el XLSX original de población.")
    args = parser.parse_args()
    ensure_raw(args.refresh)
    result, national_totals, header_excel = extract()
    errors = validate(result, national_totals)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUTPUT, index=False)
    manifest = {
        "institucion": "Instituto Nacional de Estadística y Censos (INEC)", "url_descarga": SOURCE_URL,
        "archivo_original": str(RAW), "sha256_original": sha256(RAW),
        "producto": "Estimaciones y Proyecciones de Población, Revisión 2024", "hoja_origen": "2.1",
        "descripcion_hoja": "Edad simple por sexo – Nivel Provincial, 1990–2035", "fecha_referencia": "30 de junio de cada año",
        "periodo_extraido": [START_YEAR, END_YEAR], "filas": len(result), "total_nacional_publicado": national_totals,
        "validacion": "aprobada" if not errors else "rechazada", "errores": errors,
        "fecha_extraccion_utc": datetime.now(UTC).isoformat(),
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = "\n".join(f"| {year} | {national:,} |" for year, national in national_totals.items())
    report = f"""# Validación de población provincial INEC

- Fuente: Estimaciones y Proyecciones de Población, Revisión 2024, INEC.
- Hoja: `2.1`, Edad simple por sexo – Nivel Provincial.
- Fecha de referencia: 30 de junio de cada año.
- Periodo extraído: {START_YEAR}–{END_YEAR}; {len(result)} filas.
- Estado: **{'APROBADA' if not errors else 'RECHAZADA'}**.

## Controles

Se extrajeron únicamente las filas `Edad = Total`, se verificaron 24 códigos DPA, unicidad de provincia × año, población positiva, correspondencia con la cartografía INEC y suma provincial igual al total nacional publicado.

| Año | Total nacional publicado |
| --- | ---: |
{lines}

## Alcance

Los valores 2020–2022 están etiquetados como estimaciones y 2023–2026 como proyecciones dentro del producto EPP; no se presentan como conteos censales. No se incorporó superficie ni densidad: esas variables se integrarán posteriormente con la cartografía oficial.

## Errores

""" + ("\n".join(f"- {error}" for error in errors) if errors else "- Ninguno.\n")
    REPORT.write_text(report, encoding="utf-8")
    if errors:
        raise SystemExit("Población rechazada; revise el reporte")
    print(f"Población provincial validada: {len(result)} filas ({START_YEAR}–{END_YEAR})")


if __name__ == "__main__":
    main()
