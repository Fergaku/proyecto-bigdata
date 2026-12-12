"""Extrae casos de dengue por provincia y semana con el lector posicional de leptospirosis (v2).

Por qué existe: extract_dengue.py (v1) solo reconoce un encabezado ('PROVINCIA SE.. SE n TOTAL')
y acepta 150/331 gacetas. Las tablas rechazadas existen, pero cambian de encabezado
('SE 1 a 19', 'Total general', tablas de dos años en SE01) o mezclan en la misma línea
las etiquetas del mapa vecino. Este script reutiliza el lector por posición de columnas y
las validaciones de extract_leptospirosis.py, sin modificar ni sobrescribir la salida v1.

Entradas: data/raw/dengue/{anio}_SE{nn}.pdf, data/extracted/reporte_descargas.csv (URL)
Salidas (data/extracted/):
  dengue_historico_v2.csv    una fila por gaceta aceptada x 24 provincias
  cobertura_dengue_v2.csv    estado de cada PDF
  errores_dengue_v2.csv      solo rechazados
  manifiesto_dengue_v2.json  reglas y conteos

Reglas: las mismas de leptospirosis. La semana se lee del encabezado del PDF; la tabla se
acepta solo si la suma provincial cuadra con su Total; casos = acumulado(n) - acumulado(previa)
(semana de reporte) y casos_semana_publicada = columna 'SE n'. Las tablas de tasas por 100 mil
(2025-SE21 en adelante) se excluyen aquí y se tratan en un paso aparte.
"""
from __future__ import annotations

import argparse
import json
import pickle
import re
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

try:
    from ingestion import extract_leptospirosis as lector
except ModuleNotFoundError:
    import extract_leptospirosis as lector

construir_serie, extraer_gaceta = lector.construir_serie, lector.extraer_gaceta
lector.EXCLUIR_SOLO_TITULO_PROVINCIA = True

CARPETA_RAW = Path("data/raw/dengue")
CARPETA_SALIDA = Path("data/extracted")
PATRON = r"dengue"
EXCLUIR = r"tasa|edad|sexo|tipo|clasific|cant[oó]n|establecim|fallec|muert|serotipo|grupo"


def leer_pdfs(anios: set[int] | None, urls: dict) -> tuple[list[dict], list[dict]]:
    gacetas, cobertura = [], []
    for ruta in sorted(CARPETA_RAW.glob("*.pdf")):
        m = re.fullmatch(r"(\d{4})_SE(\d{1,2})", ruta.stem)
        if not m or (anios and int(m.group(1)) not in anios):
            continue
        anio, semana_archivo = map(int, m.groups())
        fila = {"anio": anio, "archivo": ruta.name, "url": urls.get(ruta.name, ""), "semana_archivo": semana_archivo}
        try:
            g = extraer_gaceta(ruta, anio, PATRON, EXCLUIR)
            g["era"] = "confirmados"
            g.update({"anio": anio, "archivo": ruta.name, "url": fila["url"]})
            fila.update({"estado": "aceptado", "semana_pdf": g["semana"], "tiene_columna_semanal": g["tiene_semanal"],
                         "total_acumulado": g["total"]["acumulado"], "total_semanal": g["total"].get("semanal"),
                         "semana_coincide_archivo": g["semana"] == semana_archivo, "nota": g["nota"], "error": ""})
            gacetas.append(g)
            print(f"OK    {ruta.name} SE{g['semana']:02d} total={g['total']['acumulado']}", flush=True)
        except Exception as error:
            fila.update({"estado": "error", "error": str(error)})
            print(f"ERROR {ruta.name}: {error}", flush=True)
        cobertura.append(fila)
    return gacetas, cobertura


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--anios", type=int, nargs="*", help="leer solo estos años y guardarlos en --cache")
    parser.add_argument("--cache", type=Path, help="carpeta para resultados parciales por año (equipos lentos)")
    args = parser.parse_args()
    urls = {}
    rep = CARPETA_SALIDA / "reporte_descargas.csv"
    if rep.exists():
        d = pd.read_csv(rep)
        urls = d.dropna(subset=["archivo", "url"]).set_index("archivo")["url"].to_dict()
    if args.anios:
        gacetas, cobertura = leer_pdfs(set(args.anios), urls)
        if args.cache:
            args.cache.mkdir(parents=True, exist_ok=True)
            for a in args.anios:
                parte = ([g for g in gacetas if g["anio"] == a], [f for f in cobertura if f["anio"] == a])
                (args.cache / f"dengue_v2_{a}.pkl").write_bytes(pickle.dumps(parte))
            return
    elif args.cache:
        gacetas, cobertura = [], []
        for parte in sorted(args.cache.glob("dengue_v2_*.pkl")):
            g, c = pickle.loads(parte.read_bytes())
            gacetas += g
            cobertura += c
    else:
        gacetas, cobertura = leer_pdfs(None, urls)

    vistas = {}
    for g in sorted(gacetas, key=lambda g: (g["anio"], g["semana"], g["archivo"])):
        k = (g["anio"], g["semana"])
        if k in vistas:
            for f in cobertura:
                if f["archivo"] == g["archivo"]:
                    f["estado"], f["error"] = "duplicado", f"Misma semana que {vistas[k]}"
        else:
            vistas[k] = g["archivo"]
    aceptadas = [g for g in gacetas if vistas.get((g["anio"], g["semana"])) == g["archivo"]]

    serie = construir_serie(aceptadas, enfermedad="dengue")
    serie["era_definicion"] = "confirmados"
    serie.to_csv(CARPETA_SALIDA / "dengue_historico_v2.csv", index=False)
    cob = pd.DataFrame(cobertura).sort_values(["anio", "semana_archivo"])
    cob.to_csv(CARPETA_SALIDA / "cobertura_dengue_v2.csv", index=False)
    cob[cob["estado"] != "aceptado"].to_csv(CARPETA_SALIDA / "errores_dengue_v2.csv", index=False)
    semanas = {int(a): sorted(int(s) for s in grupo) for a, grupo in serie.groupby("anio")["semana"].unique().items()} if not serie.empty else {}
    manifiesto = {
        "fuente": "MSP Ecuador, gacetas de enfermedades vectoriales",
        "ejecutado_utc": datetime.now(timezone.utc).isoformat(),
        "pdfs_leidos": len(cobertura), "pdfs_aceptados": len(aceptadas),
        "pdfs_error": int((cob["estado"] == "error").sum()),
        "semanas_por_anio": {a: len(s) for a, s in semanas.items()},
        "metodos": serie["metodo"].value_counts().to_dict() if not serie.empty else {},
    }
    (CARPETA_SALIDA / "manifiesto_dengue_v2.json").write_text(json.dumps(manifiesto, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nAceptados {len(aceptadas)}/{len(cobertura)} PDF. Filas: {len(serie)}")


if __name__ == "__main__":
    main()
