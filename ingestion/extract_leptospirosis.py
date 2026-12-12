"""Extrae casos de leptospirosis por provincia y semana de las gacetas zoonóticas del MSP.

Entradas
  data/raw/leptospirosis/{anio}/*.pdf          (descargados por download_leptospirosis.py)
  data/extracted/reporte_descargas_leptospirosis.csv  (URL y semana candidata)
Salidas (data/extracted/)
  leptospirosis_historico.csv     una fila por gaceta aceptada x 24 provincias
  cobertura_leptospirosis.csv     estado de cada PDF (aceptado / error y motivo)
  errores_leptospirosis.csv       solo los PDF rechazados
  manifiesto_leptospirosis.json   reglas, conteos y fecha de ejecución

Decisiones metodológicas
1. La semana se lee del encabezado de la tabla del PDF, no del nombre del archivo.
2. Una tabla solo se acepta si la suma de provincias coincide con su fila Total.
   Con esa prueba, una provincia que no aparece en la tabla vale 0 y se marca
   como 'ausente_tabla_validada' (no como dato publicado).
3. 2020-2022 publican solo acumulados: el caso semanal es la diferencia entre
   gacetas consecutivas ('diferencia_acumulados'). Si falta la gaceta anterior,
   la diferencia cubre varias semanas y se marca 'diferencia_multisemana';
   no se reparte entre semanas porque eso sería inventar datos.
4. Desde 2023 la tabla trae la columna semanal ('publicado').
5. Se registra la definición de caso de la tabla: 'confirmados' (2020-2022)
   o 'A270-A279' (desde 2023; según las gacetas 2025 incluye probables y
   confirmados). Las dos eras no son comparables sin ajuste.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import pdfplumber

try:
    from ingestion.extract_dengue import PROVINCIAS, clave, convertir_numero, normalizar_provincia
except ModuleNotFoundError:
    from extract_dengue import PROVINCIAS, clave, convertir_numero, normalizar_provincia

CARPETA_RAW = Path("data/raw/leptospirosis")
CARPETA_SALIDA = Path("data/extracted")
REPORTE_DESCARGAS = CARPETA_SALIDA / "reporte_descargas_leptospirosis.csv"
NUMERO = re.compile(r"^\d{1,3}(?:[.,]\d{3})*$")


# ---------------------------------------------------------------- lectura PDF
def lineas(pagina, tolerancia: float = 3.0) -> list[dict]:
    """Reconstruye líneas y celdas desde caracteres (el texto del MSP viene muy espaciado)."""
    filas: list[dict] = []
    for c in sorted(pagina.chars, key=lambda c: (c["top"], c["x0"])):
        if not c["text"].strip():
            continue
        for fila in filas:
            if abs(fila["top"] - c["top"]) < tolerancia:
                fila["chars"].append(c)
                break
        else:
            filas.append({"top": c["top"], "chars": [c]})
    salida = []
    for fila in sorted(filas, key=lambda f: f["top"]):
        cs = sorted(fila["chars"], key=lambda c: c["x0"])
        celdas, actual = [], [cs[0]]
        for a, b in zip(cs, cs[1:]):
            if b["x0"] - a["x1"] > 6:
                celdas.append(actual)
                actual = [b]
            else:
                actual.append(b)
        celdas.append(actual)
        salida.append({
            "top": fila["top"],
            "celdas": [{"x0": c[0]["x0"], "x1": c[-1]["x1"], "texto": "".join(ch["text"] for ch in c)} for c in celdas],
        })
    return salida


def texto_linea(linea: dict) -> str:
    return " ".join(c["texto"] for c in linea["celdas"])


ETIQUETA_SE = re.compile(r"^(?:SE0?(\d{1,2})(?:(?:A|-|AL)(?:SE)?0?(\d{1,2}))?|0?(1)(?:A|-)(?:SE)?0?(\d{1,2}))$")
ETIQUETA_TOTAL = {"TOTAL", "TOT", "GENERAL", "TOTALGENERAL", "CASOS"}


def clasificar_encabezado(celdas: list[dict], anios: list[tuple[int, float]], anio: int,
                          semana_titulo: int | None) -> tuple[int, dict[str, float], str] | None:
    """Interpreta las etiquetas de columna. Devuelve (semana, {tipo: centro_x}, nota).

    Tipos: 'anterior' (acumulado hasta n-1), 'semanal' (SE n) y 'acumulado' (SE1..n).
    El MSP publica etiquetas inconsistentes (p. ej. 'SE01-52 | SE10 | Total' en 2026 o
    'SE39 | SE40 | Total' en 2023); por eso la columna anterior se identifica por su
    posición y se valida después con anterior + semana = total en cada fila.
    """
    etiquetas = []
    for c in celdas:
        texto = re.sub(r"[\s_]", "", c["texto"]).upper()
        centro = (c["x0"] + c["x1"]) / 2
        if anios:  # tablas con dos años (SE01): solo columnas bajo el año de la gaceta
            anio_col = min(anios, key=lambda a: abs(a[1] - centro))[0]
            if anio_col != anio:
                continue
        if texto in ETIQUETA_TOTAL:
            if anios:  # 'Total general' mezcla los dos años
                continue
            etiquetas.append(("total", None, None, centro))
        elif m := ETIQUETA_SE.match(texto):
            a = int(m.group(1) or m.group(3))
            b = int(m.group(2) or m.group(4) or a)
            etiquetas.append(("se", a, b, centro))
    ses = [e for e in etiquetas if e[0] == "se"]
    total = next((e[3] for e in etiquetas if e[0] == "total"), None)
    nota = ""
    if not ses:
        if total is not None and semana_titulo:  # 'Provincia | Casos' (acumulado del título)
            return semana_titulo, {"acumulado": total}, "semana_del_titulo"
        return None
    unicas = [e for e in ses if e[1] == e[2]]
    rangos = [e for e in ses if e[1] != e[2]]
    if len(ses) == 1:
        _, a, b, centro = ses[0]
        if a != 1:
            return None
        if b == 1 and total is not None:  # 'SE1 | Total'
            return 1, {"semanal": centro, "acumulado": total}, nota
        if total is not None and semana_titulo == b + 1:
            # 'SE01-29 | Total' en la gaceta SE30: anterior + acumulado
            return b + 1, {"anterior": centro, "acumulado": total}, nota
        # 'SE1aSE30' o 'SE01-30 | Total' (el Total repite el acumulado)
        semana = semana_titulo or b
        if semana_titulo and semana_titulo != b:
            nota = f"titulo_SE{semana_titulo:02d}_encabezado_SE{b:02d}"
        return semana, {"acumulado": total if total is not None else centro}, nota
    if len(ses) == 2:
        izq, der = sorted(ses, key=lambda e: e[3])
        if der[1] != der[2]:
            return None
        semana = der[1]
        esperado = (1, semana - 1)
        if (izq[1], izq[2]) != esperado and not (izq[1] == izq[2] == semana - 1):
            nota = f"etiqueta_anterior_inconsistente:SE{izq[1]:02d}-{izq[2]:02d}"
        if semana_titulo and semana_titulo != semana:
            nota = (nota + ";" if nota else "") + f"titulo_SE{semana_titulo:02d}"
        columnas = {"anterior": izq[3], "semanal": der[3]}
        if total is not None:
            columnas["acumulado"] = total
        return semana, columnas, nota
    return None


def semana_de_titulo(texto: str) -> int | None:
    t = re.sub(r"\s", "", texto).upper()
    for patron in (r"SE0?1(?:A|-)(?:SE)?0?(\d{1,2})(?!\d)", r"SE0?(\d{1,2})(?:/|ECUADOR|DEL?|$)", r"SE0?(\d{1,2})(?=20\d\d)"):
        if m := re.search(patron, t):
            return int(m.group(1))
    return None


PATRON_TITULO = r"lepto"
EXCLUIR_SOLO_TITULO_PROVINCIA = False
TOLERANCIA_FILA = 4.0  # pt; números a menor distancia vertical se agrupan en la misma fila
PATRON_EXCLUIR = r"edad|sexo|cant[oó]n|establecim"


def localizar_tabla(pdf, anio: int, patron: str = PATRON_TITULO, excluir: str = PATRON_EXCLUIR
                    ) -> tuple[int, list[dict], int, int, dict[str, float], str]:
    for numero, pagina in enumerate(pdf.pages, start=1):
        ls = lineas(pagina)
        for i, linea in enumerate(ls):
            celdas = linea["celdas"]
            if not re.fullmatch(r"(INF)?PROV(INCIA)?(DE)?(DOMIC(ILIO)?)?", clave(celdas[0]["texto"])):
                continue
            # El título (hasta ~60 pt arriba) debe hablar de leptospirosis y no de edad/sexo.
            previas = [l for l in ls[max(0, i - 5):i] if linea["top"] - l["top"] < 60]
            # Solo el texto sobre la tabla (a la derecha suele haber otro título: mapa, establecimientos).
            titulo = " ".join(c["texto"] for l in previas for c in l["celdas"] if c["x0"] < celdas[0]["x0"] + 200)
            # Con EXCLUIR_SOLO_TITULO_PROVINCIA, la exclusión mira solo las líneas del título que
            # dicen "por provincia" (en dengue el párrafo previo menciona tasas y letalidad).
            titulo_excl = titulo
            if EXCLUIR_SOLO_TITULO_PROVINCIA:
                titulo_excl = " ".join(c["texto"] for l in previas for c in l["celdas"]
                                       if c["x0"] < celdas[0]["x0"] + 200 and "PROVINCIA" in clave(c["texto"])) or titulo
            if not re.search(patron, titulo, re.I) or re.search(excluir, titulo_excl, re.I):
                continue
            lineas_titulo = [texto_linea(l) for l in previas if "PORPROVINCIA" in clave(texto_linea(l))]
            anios_titulo = {int(a) for t in lineas_titulo for a in re.findall(r"(?:AÑO|ECUADOR)(20\d\d)", re.sub(r"\s", "", t).upper())}
            if anios_titulo and anio not in anios_titulo:  # p. ej. la gaceta 2022 SE1 publica el cierre de 2021
                raise ValueError(f"La tabla corresponde a otro año: {sorted(anios_titulo)}")
            # Línea de años encima del encabezado (gacetas SE01 con dos años).
            anios = []
            if previas and linea["top"] - previas[-1]["top"] < 16:
                anios = [(int(c["texto"]), (c["x0"] + c["x1"]) / 2) for c in previas[-1]["celdas"]
                         if re.fullmatch(r"20\d\d", c["texto"]) and c["x0"] - celdas[0]["x0"] < 280]
                if len({a for a, _ in anios}) < 2:
                    anios = []
            limite = celdas[0]["x0"] + 280  # a la derecha empieza el mapa
            encabezado = [c for c in celdas[1:] if c["x0"] < limite]
            clasificado = clasificar_encabezado(encabezado, anios, anio, semana_de_titulo(titulo))
            if clasificado is None and not any(ETIQUETA_SE.match(re.sub(r"\s", "", c["texto"]).upper()) for c in encabezado):
                # Encabezado sin etiquetas ('ProvDomicilio'): semana y columna desde el título.
                semana = semana_de_titulo(titulo)
                if semana:
                    clasificado = (semana, {"acumulado": None}, "semana_del_titulo")
            if clasificado:
                semana, columnas, nota = clasificado
                return numero, ls, i, semana, columnas | {"_x_nombre": celdas[0]["x0"]}, nota
    raise ValueError(f"No se encontró tabla provincial ({patron})")


def era_definicion(pdf, numero_pagina: int) -> str:
    """Definición de caso declarada en la página de la tabla."""
    texto = pdf.pages[numero_pagina - 1].extract_text() or ""
    if re.search(r"A\s*27\d", texto):
        return "A270-A279"
    if re.search(r"confirmad", texto, re.I):
        return "confirmados"
    return "no_especificada"


def reparar_texto(texto: str) -> str:
    """Corrige nombres con codificación rota en algunos PDF ('CAÃ‘AR' -> 'CAÑAR')."""
    try:
        return texto.encode("cp1252").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return texto


def quitar_etiqueta_mapa(texto: str) -> str:
    """Quita nombres completos de provincia al inicio del texto (etiquetas del mapa superpuestas)."""
    t = clave(reparar_texto(texto))
    cambiado = True
    while cambiado:
        cambiado = False
        for nombre in sorted((clave(p) for p in PROVINCIAS), key=len, reverse=True):
            if t.startswith(nombre) and len(t) > len(nombre) + 3:
                t, cambiado = t[len(nombre):], True
                break
    return t


ZONA_NO_DELIMITADA = "Zona no delimitada"


def provincia_de(nombre: str) -> str | None:
    # 'Zona no delimitada' es una fila real del MSP (territorio sin provincia asignada):
    # entra en la suma que se valida contra el Total, pero no en la serie por provincia.
    if clave(reparar_texto(nombre)).startswith("ZONANODELIM"):
        return ZONA_NO_DELIMITADA
    return normalizar_provincia(reparar_texto(nombre))


def extraer_gaceta(ruta: Path, anio: int, patron: str = PATRON_TITULO, excluir: str = PATRON_EXCLUIR) -> dict:
    with pdfplumber.open(ruta) as pdf:
        numero, ls, inicio, semana, columnas, nota = localizar_tabla(pdf, anio, patron, excluir)
        era = era_definicion(pdf, numero)
    x_nombre = columnas.pop("_x_nombre")
    centros = dict(columnas)

    # 1) Recorrer las líneas bajo el encabezado hasta la fila Total, separando
    #    fragmentos de nombre (izquierda) y números (cerca de una columna).
    fragmentos, numeros, top_total = [], [], None
    for linea in ls[inicio + 1:inicio + 80]:
        if top_total is not None and linea["top"] > top_total + 5:
            break
        for c in linea["celdas"]:
            if c["x0"] < x_nombre - 8:
                # Etiqueta del mapa (a la izquierda) pegada al nombre de la fila:
                # 'GALAPAGOS' + 'ZAMORACHINC'. Se conserva solo si invade la columna de nombres.
                if c["x1"] < x_nombre + 20:
                    continue
                c = dict(c, texto=quitar_etiqueta_mapa(c["texto"]))
            centro = (c["x0"] + c["x1"]) / 2
            if NUMERO.match(c["texto"]):
                if centros.get("acumulado", 0) is None:  # columna única sin etiqueta
                    centros["acumulado"] = centro
                if all(v is not None for v in centros.values()) and min(abs(v - centro) for v in centros.values()) <= 22:
                    numeros.append({"top": linea["top"], "centro": centro, "valor": convertir_numero(c["texto"])})
            elif (c["x1"] < min(v for v in centros.values() if v is not None) - 15 or c["x0"] <= x_nombre + 10) if any(v is not None for v in centros.values()) else c["x0"] - x_nombre < 120:
                # (un nombre largo que empieza en la columna de nombres puede acercarse a la primera columna numérica)
                if clave(c["texto"]) in ("TOTAL", "TOTALGENERAL"):
                    top_total = linea["top"]
                    continue
                if clave(c["texto"]):
                    fragmentos.append({"top": linea["top"], "texto": c["texto"], "usado": False})
        if top_total is not None and linea["top"] > top_total + 5:
            break  # los números del Total pueden ir en la línea siguiente (~3 pt más abajo)
    if top_total is None:
        raise ValueError("Tabla sin fila Total")

    # 2) Agrupar números en filas (misma altura ± 4 pt).
    #    Una fila admite un solo número por columna: si la columna ya está ocupada, empieza
    #    otra fila aunque la distancia sea menor (dengue tiene filas a ~3 pt y la columna
    #    Total a veces va ~3 pt más arriba que el resto de su fila).
    def columna_de(n: dict) -> str:
        return min((t for t, v in centros.items() if v is not None), key=lambda t: abs(centros[t] - n["centro"]))

    filas_num: list[list[dict]] = []
    for n in sorted(numeros, key=lambda n: (n["top"], n["centro"])):
        if (filas_num and n["top"] - filas_num[-1][-1]["top"] <= TOLERANCIA_FILA
                and columna_de(n) not in {columna_de(m) for m in filas_num[-1]}):
            filas_num[-1].append(n)
        else:
            filas_num.append([n])

    def valores_de(grupo: list[dict], donde: str) -> dict[str, int]:
        valores: dict[str, int] = {}
        for n in grupo:
            tipo = min(centros, key=lambda t: abs(centros[t] - n["centro"]))
            if tipo in valores:
                raise ValueError(f"Dos números en la columna {tipo} ({donde})")
            valores[tipo] = n["valor"]
        return valores

    tops_filas = [sum(n["top"] for n in g) / len(g) for g in filas_num]
    total, filas = None, []
    for grupo in filas_num:
        top = sum(n["top"] for n in grupo) / len(grupo)
        if abs(top - top_total) <= 5:
            total = valores_de(grupo, "Total")
            continue
        if top > top_total:
            continue
        # 3) Nombre: fragmentos libres a <= 14 pt; se prueba el más cercano, luego combinaciones.
        # Un fragmento a más de 5 pt solo se acepta si esta es la fila numérica más cercana a él;
        # así un nombre faltante no desplaza en cascada los nombres de las filas siguientes.
        cerca = sorted((f for f in fragmentos if not f["usado"] and (abs(f["top"] - top) <= 5 or (
                           abs(f["top"] - top) <= 14 and abs(f["top"] - top) <= min(abs(f["top"] - t) for t in tops_filas) + 0.01))),
                       key=lambda f: abs(f["top"] - top))
        elegido = None
        opciones = [[f] for f in cerca[:1]] + [sorted(cerca[:k], key=lambda f: f["top"]) for k in (2, 3) if len(cerca) >= k]
        for opcion in opciones:
            nombre = "".join(f["texto"] for f in opcion)
            if provincia_de(nombre):
                elegido = opcion
                break
        if elegido is None:
            raise ValueError(f"Provincia no reconocida cerca de y={top:.0f}: {[f['texto'] for f in cerca]}")
        for f in elegido:
            f["usado"] = True
        provincia = provincia_de("".join(f["texto"] for f in elegido))
        filas.append((provincia, valores_de(grupo, provincia)))
    if total is None:
        raise ValueError("Fila Total sin números")

    def completar(valores: dict[str, int], donde: str) -> dict[str, int]:
        v = dict(valores)
        # El MSP deja en blanco el 0 de la columna semanal: solo se reconstruye
        # cuando los acumulados publicados lo prueban.
        if "semanal" in centros and "semanal" not in v and "anterior" in v and v.get("acumulado") == v["anterior"]:
            v["semanal"] = 0
        if "anterior" in centros and "anterior" not in v and "semanal" in v and v.get("acumulado") == v["semanal"]:
            v["anterior"] = 0
        if "acumulado" not in centros and "anterior" in centros:
            v.setdefault("anterior", 0)
            v.setdefault("semanal", 0)
            v["acumulado"] = v["anterior"] + v["semanal"]
        if "acumulado" not in centros and "anterior" not in centros and "semanal" in v:
            v["acumulado"] = v["semanal"]
        if "acumulado" not in v:
            raise ValueError(f"Sin acumulado en {donde}")
        if "anterior" in v and "semanal" in v and v["anterior"] + v["semanal"] != v["acumulado"]:
            raise ValueError(f"Anterior + semana != total en {donde}")
        return v

    total = completar(total, "Total")
    registros = {}
    for provincia, valores in filas:
        if provincia in registros:
            raise ValueError(f"Provincia duplicada: {provincia}")
        registros[provincia] = completar(valores, provincia)
    suma = sum(v["acumulado"] for v in registros.values())
    if suma != total["acumulado"]:
        raise ValueError(f"Suma provincial {suma} != Total publicado {total['acumulado']}")
    tiene_semanal = "semanal" in centros
    if tiene_semanal:
        suma_s = sum(v.get("semanal", 0) for v in registros.values())
        if suma_s != total.get("semanal", suma_s):
            raise ValueError(f"Suma semanal {suma_s} != Total semanal {total.get('semanal')}")
    return {"semana": semana, "pagina": numero, "era": era, "tiene_semanal": tiene_semanal,
            "registros": registros, "total": total, "nota": nota}


# ------------------------------------------------------------- serie semanal
def marcar_anomalias(del_anio: list[dict]) -> None:
    """Marca gacetas cuyo Total publicado baja respecto de la anterior y luego se recupera
    (p. ej. 2026 SE27: 407 entre 497 y 550). No se usan como base de diferencias."""
    for i in range(1, len(del_anio) - 1):
        antes, ahora, despues = (del_anio[j]["total"]["acumulado"] for j in (i - 1, i, i + 1))
        if ahora < antes and despues >= antes:
            del_anio[i]["anomala"] = True


def construir_serie(gacetas: list[dict], enfermedad: str = "leptospirosis") -> pd.DataFrame:
    """Una fila por gaceta aceptada x 24 provincias.

    casos                    = acumulado(n) - acumulado(gaceta previa válida): casos
                               NOTIFICADOS en la semana de reporte (incluye casos tardíos
                               de semanas anteriores). Es la serie comparable entre eras.
    casos_semana_publicada   = columna 'SE n' de la tabla (desde 2021-2023): primer reporte de
                               la semana n; se revisa al alza en gacetas siguientes.
    """
    filas = []
    for anio in sorted({g["anio"] for g in gacetas}):
        del_anio = sorted((g for g in gacetas if g["anio"] == anio), key=lambda g: g["semana"])
        marcar_anomalias(del_anio)
        previa = None
        for g in del_anio:
            anomala = g.get("anomala", False)
            for provincia, codigo in PROVINCIAS.items():
                v = g["registros"].get(provincia)
                acumulado = v["acumulado"] if v else 0
                publicada = (v.get("semanal", 0) if v else 0) if g["tiene_semanal"] else None
                casos, metodo, cubiertas = None, "", None
                if anomala:
                    metodo = "gaceta_anomala_excluida"
                elif g["semana"] == 1:
                    casos, metodo, cubiertas = acumulado, "acumulado_SE1", 1
                elif previa is not None:
                    pv = previa["registros"].get(provincia)
                    cubiertas = g["semana"] - previa["semana"]
                    casos = acumulado - (pv["acumulado"] if pv else 0)
                    metodo = "diferencia_acumulados" if cubiertas == 1 else "diferencia_multisemana"
                    if casos < 0:
                        casos, metodo = None, "diferencia_negativa"
                else:
                    metodo = "sin_gaceta_previa"
                filas.append({
                    "anio": anio, "semana": g["semana"], "codigo_provincia": codigo, "provincia": provincia,
                    "enfermedad": enfermedad, "casos": casos, "metodo": metodo,
                    "semanas_cubiertas": cubiertas, "acumulado_anual": acumulado,
                    "casos_semana_publicada": publicada,
                    "observacion": "fila_publicada" if v else "ausente_tabla_validada",
                    "era_definicion": g["era"], "nota_encabezado": g.get("nota", ""),
                    "fuente": g["archivo"], "pagina_tabla": g["pagina"], "url_fuente": g["url"],
                })
            if not anomala:
                previa = g
    serie = pd.DataFrame(filas)
    for col in ("casos", "semanas_cubiertas", "casos_semana_publicada"):
        if col in serie:
            serie[col] = serie[col].astype("Int64")
    return serie


def main() -> None:
    CARPETA_SALIDA.mkdir(parents=True, exist_ok=True)
    descargas = pd.read_csv(REPORTE_DESCARGAS) if REPORTE_DESCARGAS.exists() else pd.DataFrame()
    info = {}
    if not descargas.empty:
        for _, r in descargas.dropna(subset=["ruta_local"]).iterrows():
            info[Path(r["ruta_local"]).as_posix()] = r

    gacetas, cobertura = [], []
    for ruta in sorted(CARPETA_RAW.glob("*/*.pdf")):
        anio = int(ruta.parent.name)
        meta = info.get(ruta.as_posix())
        url = meta["url"] if meta is not None else ""
        candidata = meta["semana_candidata"] if meta is not None and pd.notna(meta["semana_candidata"]) else None
        fila = {"anio": anio, "archivo": ruta.name, "url": url,
                "semana_candidata": int(candidata) if candidata else None}
        try:
            g = extraer_gaceta(ruta, anio)
            g.update({"anio": anio, "archivo": ruta.as_posix(), "url": url})
            coincide = candidata is None or int(candidata) == g["semana"]
            fila.update({"estado": "aceptado", "semana_pdf": g["semana"], "era_definicion": g["era"],
                         "tiene_columna_semanal": g["tiene_semanal"], "total_acumulado": g["total"]["acumulado"],
                         "total_semanal": g["total"].get("semanal"), "provincias_con_casos": len(g["registros"]),
                         "semana_coincide_enlace": coincide, "nota": g["nota"], "error": ""})
            gacetas.append(g)
            print(f"OK    {anio} SE{g['semana']:02d} {g['era']:12s} total={g['total']['acumulado']:5d} {ruta.name}")
        except Exception as error:
            fila.update({"estado": "error", "error": str(error)})
            print(f"ERROR {anio} {ruta.name}: {error}")
        cobertura.append(fila)

    # Semanas repetidas dentro de un año: se conserva la primera y se marca la otra.
    vistas = {}
    for g in sorted(gacetas, key=lambda g: (g["anio"], g["semana"], g["archivo"])):
        clave_semana = (g["anio"], g["semana"])
        if clave_semana in vistas:
            for f in cobertura:
                if f["archivo"] == Path(g["archivo"]).name and f["anio"] == g["anio"]:
                    f["estado"], f["error"] = "duplicado", f"Misma semana que {Path(vistas[clave_semana]).name}"
        else:
            vistas[clave_semana] = g["archivo"]
    aceptadas = [g for g in gacetas if vistas.get((g["anio"], g["semana"])) == g["archivo"]]

    serie = construir_serie(aceptadas)
    serie.to_csv(CARPETA_SALIDA / "leptospirosis_historico.csv", index=False)
    cob = pd.DataFrame(cobertura).sort_values(["anio", "semana_pdf", "archivo"], na_position="last")
    cob.to_csv(CARPETA_SALIDA / "cobertura_leptospirosis.csv", index=False)
    cob[cob["estado"] != "aceptado"].to_csv(CARPETA_SALIDA / "errores_leptospirosis.csv", index=False)

    semanas = {int(a): sorted(int(s) for s in grupo) for a, grupo in serie.groupby("anio")["semana"].unique().items()} if not serie.empty else {}
    manifiesto = {
        "fuente": "MSP Ecuador, gacetas de enfermedades zoonóticas (https://www.salud.gob.ec/enfermedades-zoonoticas/)",
        "ejecutado_utc": datetime.now(timezone.utc).isoformat(),
        "pdfs_leidos": len(cobertura),
        "pdfs_aceptados": len(aceptadas),
        "pdfs_error": int((cob["estado"] == "error").sum()),
        "semanas_por_anio": {a: len(s) for a, s in semanas.items()},
        "semanas_faltantes": {a: [w for w in range(1, max(s) + 1) if w not in s] for a, s in semanas.items()},
        "metodos": serie["metodo"].value_counts().to_dict() if not serie.empty else {},
        "reglas": [
            "Semana leída del encabezado de la tabla del PDF.",
            "Tabla aceptada solo si la suma provincial coincide con el Total publicado.",
            "casos = acumulado(n) - acumulado(gaceta previa): casos notificados en la semana de reporte (igual criterio que dengue).",
            "casos_semana_publicada = columna 'SE n' (primer reporte; el MSP la revisa al alza en semanas siguientes).",
            "Gacetas cuyo Total baja y luego se recupera se excluyen como base (gaceta_anomala_excluida).",
            "Provincia ausente de una tabla validada = 0 (observacion=ausente_tabla_validada).",
            "Si falta la gaceta anterior, la diferencia cubre varias semanas (diferencia_multisemana) y no se reparte.",
            "era_definicion distingue 'confirmados' de 'A270-A279' (no comparables sin ajuste).",
        ],
    }
    (CARPETA_SALIDA / "manifiesto_leptospirosis.json").write_text(json.dumps(manifiesto, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nAceptados {len(aceptadas)}/{len(cobertura)} PDF. Filas: {len(serie)}")


if __name__ == "__main__":
    main()
