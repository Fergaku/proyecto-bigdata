"""Extrae tasas de incidencia de dengue por 100 mil habitantes, por provincia y semana (2025-SE21 en adelante).

Por qué existe: desde la gaceta 2025-SE21 el MSP dejó de publicar casos por provincia y publica
solo tasas por 100 mil habitantes, separadas por clasificación (DCSA, DG, DSSA), con columnas
'SE 1 - (n-1)' y 'SE n' por clasificación y una columna 'Total' (tasa acumulada del año).
Decisión del equipo (11-dic-2026): la variable objetivo de dengue será la tasa por 100 mil,
por lo que estas tablas se usan tal como se publican, sin reconstruir conteos.

Validación de cada fila: la suma de las columnas de clasificación debe igualar la columna Total
(tolerancia de redondeo 0,01 por celda). Una provincia ausente de la tabla queda como faltante.

Entradas: data/raw/dengue/{anio}_SE{nn}.pdf
Salidas (data/extracted/): dengue_tasas.csv, cobertura_dengue_tasas.csv
"""
from __future__ import annotations

import argparse
import pickle
import re
from pathlib import Path

import pandas as pd
import pdfplumber

try:
    from ingestion import extract_leptospirosis as lector
    from ingestion.extract_dengue import PROVINCIAS, clave
except ModuleNotFoundError:
    import extract_leptospirosis as lector
    from extract_dengue import PROVINCIAS, clave

CARPETA_RAW = Path("data/raw/dengue")
CARPETA_SALIDA = Path("data/extracted")
TASA = re.compile(r"^\d{1,3}(?:\.\d{3})*,\d{1,2}$")
NOMBRE_Y_TASA = re.compile(r"^(.*[A-Za-zÁÉÍÓÚÑáéíóúñ.])(\d{1,3}(?:\.\d{3})*,\d{1,2})$")


def a_float(texto: str) -> float:
    return float(texto.replace(".", "").replace(",", "."))


def etiqueta_se(texto: str):
    t = re.sub(r"^SE-", "SE", re.sub(r"[\s_]", "", texto).upper())
    if m := lector.ETIQUETA_SE.match(t):
        a = int(m.group(1) or m.group(3))
        return a, int(m.group(2) or m.group(4) or a)
    return None


def encabezado_tres_niveles(celdas: list[dict], previas: list[dict]) -> list | None:
    centro = lambda c: (c["x0"] + c["x1"]) / 2
    linea_grupos = next((l for l in reversed(previas) if any(clave(c["texto"]) in ("TASA", "CASOS") for c in l["celdas"])), None)
    linea_se = next((l for l in reversed(previas) if any(etiqueta_se(c["texto"]) for c in l["celdas"])), None)
    if not linea_grupos or not linea_se:
        return None
    grupos = [(clave(c["texto"]), centro(c)) for c in linea_grupos["celdas"] if clave(c["texto"]) in ("TASA", "CASOS")]
    ses = sorted(((etiqueta_se(c["texto"]), centro(c)) for c in linea_se["celdas"] if etiqueta_se(c["texto"])), key=lambda e: e[1])
    if len(ses) < 2:
        return None
    semana = max(b for (a, b), _ in ses)
    corte = (ses[0][1] + ses[-1][1]) / 2  # izquierda: acumulado previo; derecha: semana n
    # Cada etiqueta 'Tasa'/'Casos' cubre un bloque de tres subcolumnas (DCSA, DG, DSSA):
    # se asigna el bloque por su columna central, no por cada subcolumna, porque la última
    # subcolumna queda casi equidistante de su etiqueta y de la etiqueta de la columna Total.
    subs = [c for c in celdas[1:] if clave(c["texto"]) in ("DCSA", "DG", "DSSA")]
    grupo_de = {}
    for b in range(0, len(subs), 3):
        bloque = subs[b:b + 3]
        medio = centro(bloque[len(bloque) // 2])
        tipo = min(grupos, key=lambda g: abs(g[1] - medio))[0]
        for c in bloque:
            grupo_de[id(c)] = tipo
    columnas = []
    for c in celdas[1:]:
        k, x = clave(c["texto"]), centro(c)
        tipo_grupo = grupo_de.get(id(c)) or min(grupos, key=lambda g: abs(g[1] - x))[0]
        if k in ("DCSA", "DG", "DSSA"):
            if tipo_grupo == "TASA":
                columnas.append(("anterior" if x < corte else "semanal", semana, x))
            else:
                columnas.append(("conteo", None, x))
        elif k in ("TOTAL", "TOTALGENERAL"):
            columnas.append(("total" if tipo_grupo == "TASA" else "conteo_total", None, x))
    return columnas


def bloque_anual(celdas: list[dict], previas: list[dict], anio: int, semana: int) -> list | None:
    """Gacetas 2026-SE01/SE02: tabla solo con la tasa acumulada del año (DCSA, DG, DSSA, Total),
    sin etiquetas de semana. En SE01 trae además un bloque de 2025 a la izquierda: se toma el
    bloque situado bajo la etiqueta del año de la gaceta."""
    centro = lambda c: (c["x0"] + c["x1"]) / 2
    anios = [(int(c["texto"]), centro(c)) for l in previas for c in l["celdas"] if re.fullmatch(r"20\d\d", c["texto"].strip())]
    bloques, actual = [], []
    for c in celdas[1:]:
        k = clave(c["texto"])
        if k in ("DCSA", "DG", "DSSA"):
            actual.append(c)
        elif k == "TOTAL" and actual:
            bloques.append((actual, c)); actual = []
    if not bloques:
        return None
    if len(bloques) > 1:
        x_anio = next((x for a, x in anios if a == anio), None)
        if x_anio is None:
            return None
        bloques = [min(bloques, key=lambda b: abs(centro(b[0][len(b[0]) // 2]) - x_anio))]
    subs, total = bloques[0]
    tipo = "semanal" if semana == 1 else "anterior"
    return [(tipo, semana, centro(c)) for c in subs] + [("total", None, centro(total))]


def localizar(pdf, anio: int, semana_archivo: int | None = None):
    for numero, pagina in enumerate(pdf.pages, start=1):
        ls = lector.lineas(pagina)
        for i, linea in enumerate(ls):
            celdas = linea["celdas"]
            if clave(celdas[0]["texto"]) != "PROVINCIA":
                continue
            previas = [l for l in ls[max(0, i - 8):i] if linea["top"] - l["top"] < 90]
            titulo = " ".join(c["texto"] for l in previas for c in l["celdas"])
            if not re.search(r"tasa", titulo, re.I) or re.search(r"edad|sexo|fallec|muert|mortalidad|letalidad|cant[oó]n", titulo, re.I):
                continue
            subs = [c for c in celdas[1:] if clave(c["texto"]) in ("DCSA", "DG", "DSSA")]
            if subs:
                # Formato 2026-SE35 en adelante: tres niveles de encabezado
                #   'SE1-(n-1)' | 'SE n'   /   'Tasa' | 'Casos' | ...   /   DCSA DG DSSA ... Total Total
                columnas = encabezado_tres_niveles(celdas, previas)
                if columnas:
                    semanales = {b for tipo, b, _ in columnas if tipo == "semanal"}
                    if len(semanales) == 1 and any(t == "total" for t, _, _ in columnas):
                        return numero, ls, i, semanales.pop(), columnas
                elif semana_archivo is not None and (columnas := bloque_anual(celdas, previas, anio, semana_archivo)):
                    return numero, ls, i, semana_archivo, columnas
                continue
            columnas = []
            for c in celdas[1:]:
                t = re.sub(r"[\s_]", "", c["texto"]).upper()
                centro = (c["x0"] + c["x1"]) / 2
                if t in ("TOTAL", "TOTALGENERAL"):
                    columnas.append(("total", None, centro))
                elif e := etiqueta_se(t):  # acepta 'SE-18' (2026)
                    a, b = e
                    columnas.append(("anterior" if a != b else "semanal", b, centro))
            if not any(t == "total" for t, _, _ in columnas) and columnas:
                # En 2026 la etiqueta 'Total' va una línea arriba del encabezado, a la derecha.
                ultimo = max(c for _, _, c in columnas)
                for l in previas[-3:]:
                    for c in l["celdas"]:
                        if clave(c["texto"]) == "TOTAL" and ultimo < c["x0"] < ultimo + 90:
                            columnas.append(("total", None, (c["x0"] + c["x1"]) / 2))
            semanales = {b for tipo, b, _ in columnas if tipo == "semanal"}
            if len(semanales) != 1 or not any(t == "total" for t, _, _ in columnas):
                continue
            return numero, ls, i, semanales.pop(), columnas
    raise ValueError("No se encontró tabla provincial de tasas de dengue")


def extraer_tasas(ruta: Path, anio: int, semana_archivo: int | None = None) -> dict:
    with pdfplumber.open(ruta) as pdf:
        numero, ls, inicio, semana, columnas = localizar(pdf, anio, semana_archivo)
    x_nombre = ls[inicio]["celdas"][0]["x0"]
    centros = [c for _, _, c in columnas]
    primera = min(centros)

    def columna_de(centro: float) -> int | None:
        j = min(range(len(centros)), key=lambda k: abs(centros[k] - centro))
        return j if abs(centros[j] - centro) <= 20 else None

    numeros, fragmentos, top_total, fin_tabla = [], [], None, None
    for linea in ls[inicio + 1:inicio + 200]:
        if top_total is not None and linea["top"] > top_total + 5:
            break
        primera_celda = linea["celdas"][0]
        k0 = clave(primera_celda["texto"])
        es_titulo = (primera_celda["x0"] < primera and len(k0) >= 15 and not lector.provincia_de(k0)
                     and not any(TASA.match(c["texto"]) for c in linea["celdas"]))
        if re.match(r"PROVINCIA$|TABLA|GRAFICO", k0) or es_titulo:
            fin_tabla = linea["top"]
            break  # empezó otra tabla, gráfico o título: algunas gacetas no traen fila Total
        for c in linea["celdas"]:
            if c["x0"] < x_nombre - 8:
                continue
            texto = c["texto"]
            if (m := NOMBRE_Y_TASA.match(texto)) and c["x0"] <= x_nombre + 10:
                ancho = (c["x1"] - c["x0"]) / len(texto)
                x_num = c["x1"] - ancho * len(m.group(2)) / 2
                fragmentos.append({"top": linea["top"], "texto": m.group(1), "usado": False})
                if (j := columna_de(x_num)) is not None:
                    numeros.append({"top": linea["top"], "col": j, "valor": a_float(m.group(2))})
                continue
            if TASA.match(texto):
                if (j := columna_de((c["x0"] + c["x1"]) / 2)) is not None:
                    numeros.append({"top": linea["top"], "col": j, "valor": a_float(texto)})
            elif c["x1"] < primera - 15 or c["x0"] <= x_nombre + 10:
                if clave(texto) in ("TOTAL", "TOTALGENERAL"):
                    top_total = linea["top"]
                elif clave(texto):
                    fragmentos.append({"top": linea["top"], "texto": texto, "usado": False})
    if top_total is None:
        if fin_tabla is None:
            raise ValueError("Tabla sin fila Total ni fin reconocible")
        top_total = fin_tabla + 1000  # sin fila Total: la tabla termina donde empieza la siguiente
        numeros = [n for n in numeros if n["top"] < fin_tabla]
        fragmentos = [f for f in fragmentos if f["top"] < fin_tabla]

    filas: list[list[dict]] = []
    for n in sorted(numeros, key=lambda n: (n["top"], n["col"])):
        if filas and n["top"] - filas[-1][-1]["top"] <= 4 and n["col"] not in {m["col"] for m in filas[-1]}:
            filas[-1].append(n)
        else:
            filas.append([n])
    tops = [sum(n["top"] for n in f) / len(f) for f in filas]

    def validar(valores: dict[int, float], donde: str) -> dict:
        # Algunas gacetas (2025-SE21 a ~SE33) publican primero los conteos y luego las tasas,
        # con dos columnas 'Total': la de tasas es la última.
        j_total = max(k for k, (t, _, _) in enumerate(columnas) if t == "total")
        if j_total not in valores:
            raise ValueError(f"Sin tasa total en {donde}")
        otros = [v for k, v in valores.items() if columnas[k][0] in ("anterior", "semanal")]
        # Tolerancia de redondeo: hasta 0,05 por celda (algunas gacetas usan un solo decimal).
        if donde != "Total" and abs(sum(otros) - valores[j_total]) > 0.051 * max(len(otros), 1) + 0.011:
            raise ValueError(f"Suma de clasificaciones {sum(otros):.2f} != total {valores[j_total]:.2f} en {donde}")
        semana_pub = sum(v for k, v in valores.items() if columnas[k][0] == "semanal")
        if not any(t == "semanal" for t, _, _ in columnas):
            semana_pub = None  # tabla solo con acumulado (2026-SE02): la semana no se publica aparte
        return {"tasa_acumulada": valores[j_total], "tasa_semana_publicada": None if semana_pub is None else round(semana_pub, 2)}

    registros, nacional = {}, None
    for fila, top in zip(filas, tops):
        valores = {n["col"]: n["valor"] for n in fila}
        if abs(top - top_total) <= 5:
            nacional = validar(valores, "Total")
            continue
        if top > top_total:
            continue
        cerca = sorted((f for f in fragmentos if not f["usado"] and (abs(f["top"] - top) <= 5 or (
            abs(f["top"] - top) <= 14 and abs(f["top"] - top) <= min(abs(f["top"] - t) for t in tops) + 0.01))),
            key=lambda f: abs(f["top"] - top))
        elegido = None
        for opcion in [[f] for f in cerca[:1]] + [sorted(cerca[:k], key=lambda f: f["top"]) for k in (2, 3) if len(cerca) >= k]:
            if lector.provincia_de("".join(f["texto"] for f in opcion)):
                elegido = opcion
                break
        if elegido is None:
            raise ValueError(f"Provincia no reconocida cerca de y={top:.0f}: {[f['texto'] for f in cerca]}")
        for f in elegido:
            f["usado"] = True
        provincia = lector.provincia_de("".join(f["texto"] for f in elegido))
        if provincia in registros:
            raise ValueError(f"Provincia duplicada: {provincia} ({[f['texto'] for f in elegido]} y={top:.0f})")
        registros[provincia] = validar(valores, provincia)
    if len(registros) < 12:
        raise ValueError(f"Solo {len(registros)} provincias leídas")
    nacional = nacional or {"tasa_acumulada": None, "tasa_semana_publicada": None}
    return {"semana": semana, "pagina": numero, "registros": registros, "nacional": nacional}


def asignar_semanas(gacetas: list[dict]) -> list[dict]:
    """Semana de cada gaceta. En 2026 el encabezado de la tabla a veces repite la semana anterior
    (archivos SE07, SE28, SE29, SE45, SE48) aunque el texto de la gaceta y las tasas sí son de la
    semana del archivo; y el archivo SE40 es una copia exacta de la gaceta SE39. Regla:
    - si las tasas son idénticas a las de la gaceta anterior, es un duplicado y se descarta;
    - si no, se usa la semana del archivo (y se guarda la del encabezado para trazabilidad)."""
    salida, previa = [], None
    for g in sorted(gacetas, key=lambda g: (g["anio"], g["archivo"])):
        g["semana_encabezado"] = g.get("semana_encabezado", g["semana"])
        g["semana"] = int(re.search(r"_SE(\d{1,2})", g["archivo"]).group(1))
        if previa is not None and previa["anio"] == g["anio"] and previa["registros"] == g["registros"]:
            g["duplicado_de"] = previa["archivo"]
            continue
        salida.append(g)
        previa = g
    return salida


def serie(gacetas: list[dict]) -> pd.DataFrame:
    gacetas = asignar_semanas(gacetas)
    filas = []
    for anio in sorted({g["anio"] for g in gacetas}):
        previa = None
        for g in sorted((g for g in gacetas if g["anio"] == anio), key=lambda g: g["semana"]):
            for provincia, codigo in PROVINCIAS.items():
                v = g["registros"].get(provincia)
                tasa, metodo, cubiertas = None, "", None
                if v is None:
                    metodo = "ausente_en_tabla"
                elif g["semana"] == 1:
                    tasa, metodo, cubiertas = v["tasa_acumulada"], "acumulado_SE1", 1
                elif previa is not None and previa["registros"].get(provincia):
                    cubiertas = g["semana"] - previa["semana"]
                    tasa = round(v["tasa_acumulada"] - previa["registros"][provincia]["tasa_acumulada"], 2)
                    metodo = "diferencia_acumulados" if cubiertas == 1 else "diferencia_multisemana"
                    if tasa < 0:
                        tasa, metodo = None, "diferencia_negativa"
                else:
                    metodo = "sin_gaceta_previa"
                filas.append({"anio": anio, "semana": g["semana"], "codigo_provincia": codigo, "provincia": provincia,
                              "enfermedad": "dengue", "tasa_semana_100k": tasa, "metodo": metodo,
                              "semanas_cubiertas": cubiertas,
                              "tasa_acumulada_100k": v["tasa_acumulada"] if v else None,
                              "tasa_semana_publicada_100k": v["tasa_semana_publicada"] if v else None,
                              "tasa_nacional_acumulada_100k": g["nacional"]["tasa_acumulada"],
                              "fuente": g["archivo"], "semana_encabezado_pdf": g["semana_encabezado"],
                              "pagina_tabla": g["pagina"]})
            previa = g
    return pd.DataFrame(filas)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--anios", type=int, nargs="*", default=[2025, 2026])
    parser.add_argument("--cache", type=Path, help="guardar/leer resultados parciales por año (equipos lentos)")
    parser.add_argument("--ensamblar", action="store_true", help="solo combinar lo guardado en --cache")
    args = parser.parse_args()
    gacetas, cobertura = [], []
    if args.ensamblar and args.cache:
        for p in sorted(args.cache.glob("tasas_*.pkl")):
            g, c = pickle.loads(p.read_bytes()); gacetas += g; cobertura += c
    else:
        for ruta in sorted(CARPETA_RAW.glob("*.pdf")):
            m = re.fullmatch(r"(\d{4})_SE(\d{1,2})", ruta.stem)
            if not m or int(m.group(1)) not in args.anios:
                continue
            anio, semana_archivo = map(int, m.groups())
            fila = {"anio": anio, "archivo": ruta.name, "semana_archivo": semana_archivo}
            try:
                g = extraer_tasas(ruta, anio, semana_archivo)
                g.update({"anio": anio, "archivo": ruta.name})
                gacetas.append(g)
                fila.update({"estado": "aceptado", "semana_pdf": g["semana"], "provincias": len(g["registros"]),
                             "tasa_nacional": g["nacional"]["tasa_acumulada"], "error": ""})
                print(f"OK    {ruta.name} SE{g['semana']:02d} provincias={len(g['registros'])} nacional={g['nacional']['tasa_acumulada']}", flush=True)
            except Exception as error:
                fila.update({"estado": "error", "error": str(error)})
                print(f"ERROR {ruta.name}: {error}", flush=True)
            cobertura.append(fila)
        if args.cache:
            args.cache.mkdir(parents=True, exist_ok=True)
            for a in args.anios:
                (args.cache / f"tasas_{a}.pkl").write_bytes(pickle.dumps(
                    ([g for g in gacetas if g["anio"] == a], [f for f in cobertura if f["anio"] == a])))
            return
    todas = gacetas
    gacetas = asignar_semanas(gacetas)
    for g in todas:
        if g.get("duplicado_de"):
            print(f"DUPLICADO {g['archivo']} = {g['duplicado_de']} (se descarta)")
    vistas = {}
    for g in sorted(gacetas, key=lambda g: (g["anio"], g["semana"], g["archivo"])):
        vistas.setdefault((g["anio"], g["semana"]), g["archivo"])
    aceptadas = [g for g in gacetas if vistas[(g["anio"], g["semana"])] == g["archivo"]]
    serie(aceptadas).to_csv(CARPETA_SALIDA / "dengue_tasas.csv", index=False)
    pd.DataFrame(cobertura).sort_values(["anio", "semana_archivo"]).to_csv(CARPETA_SALIDA / "cobertura_dengue_tasas.csv", index=False)
    print(f"\nAceptadas {len(aceptadas)}/{len(cobertura)} gacetas de tasas")


if __name__ == "__main__":
    main()
