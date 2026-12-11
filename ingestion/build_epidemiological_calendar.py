"""Construye y valida el calendario de semanas epidemiológicas del Ecuador.

El MSP define la semana epidemiológica de domingo a sábado. Cada semana
pertenece al año que contiene al menos cuatro de sus siete días, es decir, al
año de su miércoles (domingo + 3 días). La SE 01 es la semana cuyo miércoles cae
entre el 1 y el 7 de enero. Es la convención internacional (MMWR/OPS).

Corrección 2026-12-11: la versión anterior numeraba con la semana ISO del lunes
(domingo + 1 día). Esa regla difiere cuando el 1 de enero cae en jueves (p. ej.,
2026): asignaba 2025-12-28..2026-01-03 a 2026-SE01, mientras el MSP la publicó
como 2025-SE53 (gaceta ETV SE 53, corte 03/01/2026).
"""

from __future__ import annotations

import argparse
import csv
import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

OUTPUT = Path("data/processed/calendar/dim_calendario_epidemiologico_2020_2026.csv")
MANIFEST = Path("data/extracted/calendar/manifiesto_calendario_epidemiologico_2020_2026.json")
REPORT = Path("reports/calendar/validacion_calendario_epidemiologico_2020_2026.md")
MSP_DEFINITION_URL = "https://www.salud.gob.ec/wp-content/uploads/2021/06/INFOGRAFIA-NACIONALCOVID19-COE-NACIONAL-08h00-15062021.pdf"
MSP_ANCHOR_URL = "https://www.salud.gob.ec/boletin-epidemiologico-no-10-de-la-situacion-de-dengue-en-el-ecuador-2013/"
MSP_2025_SE53_URL = "https://www.salud.gob.ec/wp-content/uploads/2026/01/Enfermedades-Trasmitidas-por-Vectores-DNVE-SE-53.pdf"
MSP_2026_SE01_URL = "https://www.salud.gob.ec/wp-content/uploads/2026/01/Gaceta_-ETV_-2026-_SE01.pdf"
CDC_MMWR_URL = "https://ndc.services.cdc.gov/wp-content/uploads/MMWR-Week-Log-2025-2026.pdf"

# Anclas verificadas: fecha de inicio (domingo) -> (año epi, semana epi).
ANCHORS: dict[date, tuple[int, int]] = {
    date(2013, 3, 3): (2013, 10),    # boletín dengue MSP 2013
    date(2019, 12, 29): (2020, 1),   # corte de la gaceta 2020-SE01
    date(2020, 12, 27): (2020, 53),  # 2020 tiene 53 semanas
    date(2025, 12, 28): (2025, 53),  # gaceta MSP 2025-SE53, corte 03/01/2026
    date(2026, 1, 4): (2026, 1),     # gaceta MSP 2026-SE01, corte 10/01/2026
}


def epidemiological_key(sunday: date) -> tuple[int, int]:
    """Retorna año y semana epidemiológicos para una fecha de inicio domingo."""
    if sunday.weekday() != 6:
        raise ValueError("La fecha de inicio epidemiológica debe ser domingo")
    wednesday = sunday + timedelta(days=3)
    week = (wednesday.timetuple().tm_yday - 1) // 7 + 1
    return wednesday.year, week


def weeks_for_years(start_year: int, end_year: int) -> list[dict[str, object]]:
    if end_year < start_year:
        raise ValueError("El año final debe ser mayor o igual al inicial")
    cursor = date(start_year, 1, 1)
    cursor -= timedelta(days=(cursor.weekday() + 1) % 7)  # domingo de esa semana
    rows: list[dict[str, object]] = []
    while True:
        year, week = epidemiological_key(cursor)
        if year > end_year:
            break
        if year >= start_year:
            end = cursor + timedelta(days=6)
            rows.append({
                "anio_epi": year,
                "semana_epi": week,
                "fecha_inicio": cursor.isoformat(),
                "fecha_fin": end.isoformat(),
                "dias": 7,
                "convencion": "MSP Ecuador: domingo a sábado; numeración epidemiológica internacional",
                "fuente_definicion": MSP_DEFINITION_URL,
            })
        cursor += timedelta(days=7)
    return rows


def validate(rows: list[dict[str, object]]) -> list[str]:
    errors: list[str] = []
    seen: set[tuple[int, int]] = set()
    previous_end: date | None = None
    for row in rows:
        key = (int(row["anio_epi"]), int(row["semana_epi"]))
        start = date.fromisoformat(str(row["fecha_inicio"]))
        end = date.fromisoformat(str(row["fecha_fin"]))
        if key in seen:
            errors.append(f"Clave duplicada: {key}")
        seen.add(key)
        if start.weekday() != 6 or end.weekday() != 5:
            errors.append(f"Intervalo no domingo-sábado: {key}")
        if (end - start).days != 6 or int(row["dias"]) != 7:
            errors.append(f"Duración distinta de siete días: {key}")
        if previous_end is not None and start != previous_end + timedelta(days=1):
            errors.append(f"Hueco o superposición antes de {key}")
        if epidemiological_key(start) != key:
            errors.append(f"Numeración inconsistente: {key}")
        previous_end = end
    for sunday, expected in ANCHORS.items():
        if epidemiological_key(sunday) != expected:
            errors.append(f"Falló ancla: {sunday} debería ser {expected}")
    return errors


def write_outputs(rows: list[dict[str, object]], errors: list[str], start_year: int, end_year: int) -> None:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    fields = list(rows[0])
    with OUTPUT.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    counts: dict[int, int] = {}
    for row in rows:
        counts[int(row["anio_epi"])] = counts.get(int(row["anio_epi"]), 0) + 1
    manifest = {
        "descripcion": "Dimensión temporal generada a partir de la definición publicada por el MSP; no es un dataset epidemiológico.",
        "fuente_institucional": "Ministerio de Salud Pública del Ecuador",
        "fuente_definicion_url": MSP_DEFINITION_URL,
        "ancla_verificacion_url": [MSP_ANCHOR_URL, MSP_2025_SE53_URL, MSP_2026_SE01_URL, CDC_MMWR_URL],
        "periodo": {"inicio": start_year, "fin": end_year},
        "regla": "Domingo a sábado; la semana pertenece al año de su miércoles (inicio + 3 días); SE01 = semana cuyo miércoles cae entre el 1 y el 7 de enero.",
        "ancla_verificacion": [{"fecha_inicio": d.isoformat(), "anio_epi": k[0], "semana_epi": k[1]} for d, k in ANCHORS.items()],
        "filas": len(rows), "semanas_por_anio": counts,
        "validacion": "aprobada" if not errors else "rechazada", "errores": errors,
        "generado_utc": datetime.now(UTC).isoformat(),
    }
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    table = "\n".join(f"| {year} | {count} |" for year, count in counts.items())
    report = f"""# Validación del calendario epidemiológico ecuatoriano

## Regla aplicada

El MSP define una semana epidemiológica de **domingo a sábado**. Cada semana pertenece al año que contiene al menos cuatro de sus días (el año de su miércoles); la SE 01 es la semana cuyo miércoles cae entre el 1 y el 7 de enero.

Corrección del 11-dic-2026: la regla anterior (semana ISO del lunes) asignaba 2025-12-28..2026-01-03 a 2026-SE01. El MSP publicó esa semana como **2025-SE53** (corte 03/01/2026) y la 2026-SE01 con corte 10/01/2026.

## Resultado

- Período: {start_year}–{end_year}.
- Filas: {len(rows)}.
- Validación: **{'APROBADA' if not errors else 'RECHAZADA'}**.
- Anclas verificadas: 2013-SE10 (boletín de dengue MSP), 2020-SE01, 2020-SE53, 2025-SE53 y 2026-SE01 (gacetas ETV del MSP y calendario MMWR de los CDC).

| Año epidemiológico | Semanas |
| --- | ---: |
{table}

## Alcance

Este calendario es la dimensión temporal canónica. CHIRPS y Open-Meteo se etiquetan uniendo sus fechas de inicio (domingo) con este calendario.

## Fuente

- Definición MSP: {MSP_DEFINITION_URL}
- Ancla dengue MSP 2013: {MSP_ANCHOR_URL}
- Gaceta MSP 2025-SE53: {MSP_2025_SE53_URL}
- Gaceta MSP 2026-SE01: {MSP_2026_SE01_URL}
- Calendario MMWR CDC 2025–2026: {CDC_MMWR_URL}

## Errores

""" + ("\n".join(f"- {error}" for error in errors) if errors else "- Ninguno.\n")
    REPORT.write_text(report, encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start-year", type=int, default=2020)
    parser.add_argument("--end-year", type=int, default=2026)
    args = parser.parse_args()
    rows = weeks_for_years(args.start_year, args.end_year)
    errors = validate(rows)
    write_outputs(rows, errors, args.start_year, args.end_year)
    if errors:
        raise SystemExit("Calendario rechazado; revise el reporte de validación")
    print(f"Calendario epidemiológico validado: {len(rows)} semanas ({args.start_year}–{args.end_year})")


if __name__ == "__main__":
    main()
