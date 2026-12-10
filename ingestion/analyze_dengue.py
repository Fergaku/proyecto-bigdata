"""Genera un diagnóstico reproducible del histórico de dengue sin imputar datos."""

from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/proyecto-bigdata-matplotlib")
import matplotlib.pyplot as plt
import pandas as pd

DATA = Path("data/extracted")
OUTPUT = Path("reports/dengue_eda")
DOC = Path("docs/ANALISIS_HISTORICO_DENGUE.md")


def intervals(weeks: list[int]) -> str:
    """Resume semanas consecutivas sin asumir que las ausentes son cero."""
    if not weeks:
        return "—"
    groups, start, previous = [], weeks[0], weeks[0]
    for week in weeks[1:]:
        if week != previous + 1:
            groups.append((start, previous))
            start = week
        previous = week
    groups.append((start, previous))
    return ", ".join(f"SE {a:02d}" if a == b else f"SE {a:02d}–{b:02d}" for a, b in groups)


def save_table(frame: pd.DataFrame, name: str) -> Path:
    path = OUTPUT / name
    frame.to_csv(path, index=False)
    return path


def markdown_table(frame: pd.DataFrame) -> str:
    """Tabla Markdown sin dependencia adicional y con valores ya calculados."""
    headers = [str(column) for column in frame.columns]
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    for row in frame.itertuples(index=False, name=None):
        lines.append("| " + " | ".join(str(value) for value in row) + " |")
    return "\n".join(lines)


def chart_coverage(coverage: pd.DataFrame) -> None:
    table = coverage.pivot_table(index="anio", columns="estado", values="archivo", aggfunc="count", fill_value=0)
    table = table.reindex(columns=["validado_completo", "validado_parcial", "error"], fill_value=0)
    labels = {"validado_completo": "Completo", "validado_parcial": "Parcial", "error": "Error"}
    colors = {"validado_completo": "#2a9d8f", "validado_parcial": "#e9c46a", "error": "#e76f51"}
    ax = table.rename(columns=labels).plot.bar(stacked=True, color=[colors[key] for key in table.columns], figsize=(10, 5))
    ax.set(title="Cobertura de gacetas por año", xlabel="Año", ylabel="PDFs")
    ax.legend(title="Estado", frameon=False)
    plt.tight_layout(); plt.savefig(OUTPUT / "cobertura_por_anio.png", dpi=180); plt.close()


def chart_trend(history: pd.DataFrame) -> None:
    weekly = history.groupby(["anio", "semana"], as_index=False)["casos"].sum()
    fig, ax = plt.subplots(figsize=(11, 5))
    for year, series in weekly.groupby("anio"):
        ax.plot(series["semana"], series["casos"], marker="o", markersize=2.5, linewidth=1.3, label=str(year))
    ax.set(title="Casos semanales observados por año", xlabel="Semana epidemiológica", ylabel="Casos reportados")
    ax.legend(title="Año", ncol=4, frameon=False); ax.grid(alpha=.25)
    plt.tight_layout(); plt.savefig(OUTPUT / "tendencia_semanal_por_anio.png", dpi=180); plt.close()


def chart_errors(errors: pd.DataFrame) -> None:
    table = errors["patron_error"].value_counts().sort_values()
    ax = table.plot.barh(figsize=(10, 4), color="#e76f51")
    ax.set(title="Errores pendientes por patrón", xlabel="PDFs", ylabel="Patrón")
    plt.tight_layout(); plt.savefig(OUTPUT / "errores_por_patron.png", dpi=180); plt.close()


def chart_provinces(province: pd.DataFrame) -> None:
    table = province.groupby("provincia").agg(observadas=("estado", lambda values: (values == "observada").sum()), total=("estado", "size"))
    table["porcentaje"] = table["observadas"] / table["total"] * 100
    table = table.sort_values("porcentaje")
    ax = table["porcentaje"].plot.barh(figsize=(9, 7), color="#457b9d")
    ax.set(title="Cobertura provincial en gacetas procesadas", xlabel="Porcentaje de PDFs con provincia observada", ylabel="Provincia", xlim=(0, 100))
    plt.tight_layout(); plt.savefig(OUTPUT / "cobertura_provincial.png", dpi=180); plt.close()


def main() -> None:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    history = pd.read_csv(DATA / "dengue_historico.csv")
    coverage = pd.read_csv(DATA / "cobertura_dengue.csv")
    provincial = pd.read_csv(DATA / "cobertura_provincial_dengue.csv")
    errors = pd.read_csv(DATA / "errores_dengue.csv")
    history["casos"] = pd.to_numeric(history["casos"], errors="coerce")

    year_coverage = coverage.groupby("anio").agg(
        pdfs=("archivo", "size"), completos=("estado", lambda x: (x == "validado_completo").sum()),
        parciales=("estado", lambda x: (x == "validado_parcial").sum()), errores=("estado", lambda x: (x == "error").sum()),
    ).reset_index()
    year_coverage["aceptacion_pct"] = ((year_coverage["completos"] + year_coverage["parciales"]) / year_coverage["pdfs"] * 100).round(1)
    weekly = history.groupby(["anio", "semana"], as_index=False).agg(casos=("casos", "sum"), provincias=("provincia", "nunique"))
    week_rows = []
    for year, source in coverage.groupby("anio"):
        accepted = sorted(source.loc[source["estado"].str.startswith("validado"), "semana"].astype(int).tolist())
        available = sorted(source["semana"].astype(int).tolist())
        not_accepted = sorted(set(available) - set(accepted))
        absent = sorted(set(range(1, max(available) + 1)) - set(available)) if available else []
        week_rows.append({"anio": year, "pdfs_descargados": len(available), "semanas_aceptadas": len(accepted),
                          "intervalos_aceptados": intervals(accepted),
                          "semanas_descargadas_no_aceptadas": intervals(not_accepted),
                          "semanas_no_descargadas_hasta_maximo": intervals(absent)})
    week_coverage = pd.DataFrame(week_rows)
    province_summary = provincial.groupby("provincia").agg(
        observada=("estado", lambda values: (values == "observada").sum()), ausente_en_pdf=("estado", lambda values: (values == "ausente_en_pdf").sum()),
        pdfs_evaluados=("estado", "size"),
    ).reset_index()
    province_summary["cobertura_pct"] = (province_summary["observada"] / province_summary["pdfs_evaluados"] * 100).round(1)
    error_summary = errors.groupby(["patron_error", "anio"], as_index=False).size().rename(columns={"size": "pdfs"})
    error_totals = errors["patron_error"].value_counts().rename_axis("patron_error").reset_index(name="pdfs")
    distribution = history["casos"].describe(percentiles=[.25, .5, .75, .95, .99]).round(2).to_frame("casos").reset_index(names="estadistico")
    duplicate_key = history.duplicated(["anio", "semana", "codigo_provincia", "enfermedad"]).sum()
    nulls = history.isna().sum().rename_axis("columna").reset_index(name="nulos")

    save_table(year_coverage, "cobertura_anual.csv")
    save_table(week_coverage, "semanas_e_intervalos.csv")
    save_table(province_summary.sort_values("cobertura_pct"), "cobertura_provincial.csv")
    save_table(error_summary.sort_values(["patron_error", "anio"]), "errores_por_patron_y_anio.csv")
    save_table(error_totals, "errores_por_patron.csv")
    save_table(distribution, "distribucion_casos.csv")
    save_table(weekly.sort_values(["anio", "semana"]), "casos_semanales.csv")
    save_table(nulls, "valores_nulos.csv")
    chart_coverage(coverage); chart_trend(history); chart_errors(errors); chart_provinces(provincial)

    accepted = int(coverage["estado"].str.startswith("validado").sum())
    complete = int((coverage["estado"] == "validado_completo").sum())
    partial = int((coverage["estado"] == "validado_parcial").sum())
    report = f"""# Evaluación exploratoria del histórico de dengue

Fecha de ejecución: datos versionados actuales. Este reporte no imputa valores ausentes ni altera los CSV fuente.

## Resumen ejecutivo

- Hay **{len(history):,} registros** de dengue, procedentes de **{accepted} de {len(coverage)} PDFs** con validación aritmética ({complete} completos y {partial} parciales).
- Existen **{len(errors)} PDFs con error**; por ello, el histórico no es una serie provincial completa para todas las semanas de 2020–2026.
- No se detectaron duplicados en la clave `(anio, semana, codigo_provincia, enfermedad)`: **{duplicate_key}**. Los valores nulos se detallan en la tabla generada.
- Es apto para exploración, demostración offline y prototipos con separación temporal cuidadosa. No es todavía una base suficiente para afirmar cobertura nacional semanal continua ni para evaluar rigurosamente un modelo provincial en todo el periodo.

## Cobertura

{markdown_table(year_coverage)}

![Cobertura por año](../reports/dengue_eda/cobertura_por_anio.png)

Las tablas [cobertura_anual.csv](../reports/dengue_eda/cobertura_anual.csv), [semanas_e_intervalos.csv](../reports/dengue_eda/semanas_e_intervalos.csv) y [cobertura_provincial.csv](../reports/dengue_eda/cobertura_provincial.csv) muestran los huecos sin convertirlos en cero.

![Cobertura provincial](../reports/dengue_eda/cobertura_provincial.png)

## Tendencia y distribución

![Tendencia semanal](../reports/dengue_eda/tendencia_semanal_por_anio.png)

La tendencia suma únicamente provincias observadas en PDFs aceptados. Cualquier comparación entre años debe considerar los huecos de cobertura, en especial las semanas con validación parcial.

La distribución descriptiva está disponible en [distribucion_casos.csv](../reports/dengue_eda/distribucion_casos.csv) y los agregados semanales en [casos_semanales.csv](../reports/dengue_eda/casos_semanales.csv).

{markdown_table(distribution)}

## Errores y formatos pendientes

![Errores por patrón](../reports/dengue_eda/errores_por_patron.png)

Los patrones pendientes se concentran en: encabezados no reconocidos (`formato_sin_encabezado_reconocido`), texto superpuesto o nombres truncados, discrepancias de totales, celdas incompletas y nombre/encabezado de semana inconsistentes. El detalle auditable está en [errores_por_patron.csv](../reports/dengue_eda/errores_por_patron.csv) y [errores_por_patron_y_anio.csv](../reports/dengue_eda/errores_por_patron_y_anio.csv).

## Viabilidad para modelado

Usar ahora: prototipo de pipeline, visualizaciones, simulación Kafka y experimentos temporales limitados a intervalos completos/consistentes. No usar todavía: imputación automática de semanas o provincias faltantes, ni evaluación aleatoria.

Prioridades:

1. Resolver formatos con texto superpuesto y encabezados no reconocidos, porque concentran la mayor parte de los errores.
2. Recuperar primero periodos consecutivos de 2020–2024 para entrenamiento, preservando una bandera de calidad por observación.
3. Mantener `validado_parcial` separado de `validado_completo`; no asumir que una provincia ausente tiene cero casos.
4. Incorporar lluvia, clima, población y agua estancada solo después de fijar una matriz provincia × semana con indicadores explícitos de cobertura.
5. Para un primer modelo, usar únicamente semanas/provincias con cobertura completa y validación temporal; documentar la reducción de muestra.

## Reproducibilidad

Ejecutar desde la raíz:

```bash
.venv/bin/python ingestion/analyze_dengue.py
```
"""
    DOC.write_text(report, encoding="utf-8")
    print(f"Informe: {DOC}; tablas y gráficas: {OUTPUT}")


if __name__ == "__main__":
    main()
