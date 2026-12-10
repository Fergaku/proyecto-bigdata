"""Extrae casos semanales de dengue de las gacetas vectoriales del MSP."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

import pandas as pd
import pdfplumber

CARPETA_RAW = Path("data/raw/dengue")
CARPETA_SALIDA = Path("data/extracted")

# Códigos de provincia de la División Político-Administrativa del Ecuador.
PROVINCIAS = {
    "Azuay": "01", "Bolívar": "02", "Cañar": "03", "Carchi": "04",
    "Cotopaxi": "05", "Chimborazo": "06", "El Oro": "07",
    "Esmeraldas": "08", "Guayas": "09", "Imbabura": "10",
    "Loja": "11", "Los Ríos": "12", "Manabí": "13",
    "Morona Santiago": "14", "Napo": "15", "Pastaza": "16",
    "Pichincha": "17", "Tungurahua": "18", "Zamora Chinchipe": "19",
    "Galápagos": "20", "Sucumbíos": "21", "Orellana": "22",
    "Santo Domingo de los Tsáchilas": "23", "Santa Elena": "24",
}


def clave(texto: str) -> str:
    """Quita acentos, espacios y puntuación para comparar texto del PDF."""
    texto = unicodedata.normalize("NFD", texto)
    return re.sub(r"[^A-Z]", "", texto.upper())


ALIASES_PROVINCIA = {clave(nombre): nombre for nombre in PROVINCIAS}
ALIASES_PROVINCIA.update({
    "MORONASANTIA": "Morona Santiago",
    "ZAMORACHINCHI": "Zamora Chinchipe",
    "SANTODOMINGO": "Santo Domingo de los Tsáchilas",
    "SANTODOMINGODELOSTSACHILAS": "Santo Domingo de los Tsáchilas",
})


def normalizar_provincia(nombre: str) -> str | None:
    nombre_clave = clave(nombre)
    exacta = ALIASES_PROVINCIA.get(nombre_clave)
    if exacta:
        return exacta
    # En ediciones antiguas el MSP trunca únicamente al final de etiquetas largas.
    # Se acepta un prefijo solo si corresponde a una única provincia conocida.
    candidatas = [provincia for alias, provincia in ALIASES_PROVINCIA.items()
                  if len(nombre_clave) >= 8 and alias.startswith(nombre_clave)]
    if len(set(candidatas)) == 1:
        return candidatas[0]
    return None


def convertir_numero(texto: str) -> int | None:
    """Convierte separadores de miles; un vacío es ausente, nunca cero."""
    limpio = re.sub(r"[.,\s]", "", texto or "")
    if not limpio:
        return None
    if not limpio.isdigit():
        raise ValueError(f"Número no reconocible: {texto!r}")
    return int(limpio)


def centro(palabra: dict) -> float:
    return (palabra["x0"] + palabra["x1"]) / 2


def agrupar_filas(palabras: list[dict], tolerancia: float) -> list[list[dict]]:
    filas: list[list[dict]] = []
    for palabra in sorted(palabras, key=lambda item: item["top"]):
        # La comparación con la última palabra evita que una etiqueta vecina del
        # mapa, ligeramente más alta, corte una misma fila de la tabla en dos.
        if not filas or abs(palabra["top"] - filas[-1][-1]["top"]) > tolerancia:
            filas.append([palabra])
        else:
            filas[-1].append(palabra)
    return [sorted(fila, key=lambda item: item["x0"]) for fila in filas]


def encontrar_encabezado(filas: list[list[dict]], semana_archivo: int) -> tuple[int, list[float], float]:
    """Ubica PROVINCIA ... TOTAL y deriva columnas y borde de la tabla."""
    for indice, fila in enumerate(filas):
        textos = [palabra["text"].upper() for palabra in fila]
        if "PROVINCIA" not in textos or "TOTAL" not in textos:
            continue
        inicio = textos.index("PROVINCIA")
        fin = textos.index("TOTAL", inicio + 1)
        intermedias = fila[inicio + 1:fin]
        texto = "".join(palabra["text"].upper() for palabra in intermedias)
        # El MSP usa tanto "SE 01-03 | SE 04" como "SE 01 | SE 02".
        # Algunas gacetas 2023 escriben el rango como "SE 1 a SE 3".
        coincidencia = re.fullmatch(r"(SE\d{1,2}(?:[-–—A]\d{1,2})?)?(SE\d{1,2})", texto)
        if not coincidencia:
            continue
        semana_tabla = int(coincidencia.group(2).replace("SE", ""))
        if semana_tabla != semana_archivo:
            raise ValueError(f"Semana inconsistente: archivo SE {semana_archivo:02d}; encabezado SE {semana_tabla:02d}")
        centros = []
        for grupo in (1, 2):
            if coincidencia.group(grupo) is None:
                continue
            desde, hasta = coincidencia.span(grupo)
            posicion, palabras_grupo = 0, []
            for palabra in intermedias:
                siguiente = posicion + len(palabra["text"])
                if posicion < hasta and siguiente > desde:
                    palabras_grupo.append(palabra)
                posicion = siguiente
            centros.append((palabras_grupo[0]["x0"] + palabras_grupo[-1]["x1"]) / 2)
        total = fila[fin]
        centros.append(centro(total))
        if all(b > a for a, b in zip(centros, centros[1:])):
            return indice, centros, total["x1"]
    raise ValueError("Encabezado provincial semanal no encontrado")


def columnas_de_fila(fila: list[dict], centros: list[float], borde_derecho: float) -> list[str]:
    if len(centros) < 2:
        raise ValueError("Encabezado sin suficientes columnas numéricas")
    distancia = centros[1] - centros[0]
    limites = [centros[0] - distancia / 2]
    limites.extend((a + b) / 2 for a, b in zip(centros, centros[1:]))
    columnas = [[] for _ in range(len(centros) + 1)]
    for palabra in fila:
        # Algunos PDFs incluyen la etiqueta de Galápagos en un recuadro de mapa
        # con coordenadas negativas. No pertenece a la página ni a la tabla.
        if palabra["x0"] < 0 or palabra["x0"] > borde_derecho:
            continue
        columnas[sum(centro(palabra) >= limite for limite in limites)].append(palabra["text"])
    return [" ".join(columna).strip() for columna in columnas]


def localizar_tabla(pdf: pdfplumber.PDF, semana: int) -> tuple[int, list[list[dict]], int, list[float], float]:
    """Busca la página de dengue, en vez de asumir siempre una página concreta."""
    for pagina_numero, pagina in enumerate(pdf.pages, start=1):
        texto = pagina.extract_text() or ""
        if "DENGUE" not in texto.upper() or "PROVINCIA" not in texto.upper():
            continue
        filas = agrupar_filas(pagina.extract_words(), pagina.height * 0.0025)
        try:
            indice, centros, x_total = encontrar_encabezado(filas, semana)
        except ValueError as error:
            if "Semana inconsistente" in str(error):
                raise
            continue
        # TOTAL delimita el final real de la tabla; así se excluye el mapa lateral.
        return pagina_numero, filas, indice, centros, x_total + pagina.width * 0.025
    raise ValueError("No se encontró tabla provincial de dengue")


def extraer_gaceta(ruta: Path) -> pd.DataFrame:
    coincidencia = re.fullmatch(r"(\d{4})_SE(\d{1,2})", ruta.stem)
    if not coincidencia:
        raise ValueError("Nombre de archivo no válido")
    anio, semana = map(int, coincidencia.groups())
    with pdfplumber.open(ruta) as pdf:
        pagina, filas, indice, centros, borde = localizar_tabla(pdf, semana)

    registros, total_reportado = [], None
    for fila in filas[indice + 1:]:
        datos = columnas_de_fila(fila, centros, borde)
        nombre = datos[0]
        if not nombre:
            continue
        if nombre.upper() == "TOTAL":
            if len(datos) == 3:
                semanal, acumulado = map(convertir_numero, datos[1:])
                anterior = None
            else:
                anterior, semanal, acumulado = map(convertir_numero, datos[1:])
            if semanal is None or acumulado is None:
                raise ValueError("Total nacional incompleto")
            if anterior is None and semanal != acumulado:
                raise ValueError("Total de SE 1 no coincide con acumulado")
            if anterior is not None and anterior + semanal != acumulado:
                raise ValueError("Total nacional inconsistente")
            total_reportado = semanal
            break

        provincia = normalizar_provincia(nombre)
        if provincia is None:
            if any(convertir_numero(valor) is not None for valor in datos[1:]):
                raise ValueError(f"Provincia no reconocida: {nombre}")
            continue
        if len(datos) == 3:
            semanal, acumulado = map(convertir_numero, datos[1:])
            anterior = None
        else:
            anterior, semanal, acumulado = map(convertir_numero, datos[1:])
        # En estas gacetas el MSP omite el 0 de la columna semanal. Solo se
        # reconstruye cuando los dos acumulados publicados prueban ese valor.
        if semanal is None and anterior is not None and acumulado == anterior:
            semanal = 0
        if semanal is None or acumulado is None:
            raise ValueError(f"Fila incompleta para {provincia}")
        if anterior is None and semanal != acumulado:
            raise ValueError(f"SE 1 inconsistente en {provincia}")
        if anterior is not None and anterior + semanal != acumulado:
            raise ValueError(f"Totales incorrectos en {provincia}")
        registros.append({"anio": anio, "semana": semana, "codigo_provincia": PROVINCIAS[provincia], "provincia": provincia, "enfermedad": "dengue", "casos": semanal, "fuente": ruta.name, "pagina_tabla": pagina})

    if total_reportado is None or not registros:
        raise ValueError("Tabla provincial incompleta")
    resultado = pd.DataFrame(registros)
    if resultado["provincia"].duplicated().any():
        raise ValueError("Provincias duplicadas")
    if int(resultado["casos"].sum()) != total_reportado:
        raise ValueError(f"Suma provincial {resultado['casos'].sum()} != total MSP {total_reportado}")
    resultado.attrs["provincias_ausentes"] = sorted(set(PROVINCIAS) - set(resultado["provincia"]))
    resultado.attrs["total_msp"] = total_reportado
    return resultado


def main() -> None:
    CARPETA_SALIDA.mkdir(parents=True, exist_ok=True)
    datasets, cobertura, cobertura_provincial = [], [], []
    urls = {}
    reporte_descargas = CARPETA_SALIDA / "reporte_descargas.csv"
    if reporte_descargas.exists():
        descargas = pd.read_csv(reporte_descargas)
        urls = descargas.dropna(subset=["archivo", "url"]).set_index("archivo")["url"].to_dict()
    for ruta in sorted(CARPETA_RAW.glob("*.pdf")):
        anio, semana = map(int, re.fullmatch(r"(\d{4})_SE(\d{1,2})", ruta.stem).groups())
        try:
            datos = extraer_gaceta(ruta)
            faltantes = datos.attrs["provincias_ausentes"]
            datos["url_fuente"] = urls.get(ruta.name, "")
            datasets.append(datos)
            estado = "validado_parcial" if faltantes else "validado_completo"
            cobertura.append({"anio": anio, "semana": semana, "archivo": ruta.name, "url": urls.get(ruta.name, ""), "estado": estado, "registros": len(datos), "casos_semanales": int(datos["casos"].sum()), "total_msp": datos.attrs["total_msp"], "provincias_ausentes": "; ".join(faltantes), "error": ""})
            presentes = set(datos["provincia"])
            for provincia, codigo in PROVINCIAS.items():
                cobertura_provincial.append({"anio": anio, "semana": semana, "codigo_provincia": codigo, "provincia": provincia, "archivo": ruta.name, "estado": "observada" if provincia in presentes else "ausente_en_pdf"})
            print(f"OK {ruta.name}: {len(datos)} provincias, {datos['casos'].sum()} casos")
        except Exception as error:
            cobertura.append({"anio": anio, "semana": semana, "archivo": ruta.name, "url": urls.get(ruta.name, ""), "estado": "error", "registros": 0, "casos_semanales": "", "total_msp": "", "provincias_ausentes": "", "error": str(error)})
            print(f"ERROR {ruta.name}: {error}")

    columnas = ["anio", "semana", "codigo_provincia", "provincia", "enfermedad", "casos", "fuente", "pagina_tabla", "url_fuente"]
    historico = pd.concat(datasets, ignore_index=True) if datasets else pd.DataFrame(columns=columnas)
    historico.to_csv(CARPETA_SALIDA / "dengue_historico.csv", index=False)
    reporte = pd.DataFrame(cobertura).sort_values(["anio", "semana"])
    def patron_error(error: str) -> str:
        if not error:
            return ""
        if "Semana inconsistente" in error:
            return "nombre_y_encabezado_inconsistentes"
        if "No se encontró tabla" in error:
            return "formato_sin_encabezado_reconocido"
        if "Provincia no reconocida" in error or "Número no reconocible" in error:
            return "texto_superpuesto_o_nombre_truncado"
        if "Suma provincial" in error or "Totales incorrectos" in error:
            return "total_provincial_no_cuadra"
        if "Fila incompleta" in error:
            return "celda_incompleta"
        return "otro"
    reporte["patron_error"] = reporte["error"].fillna("").map(patron_error)
    reporte.to_csv(CARPETA_SALIDA / "cobertura_dengue.csv", index=False)
    pd.DataFrame(cobertura_provincial).to_csv(CARPETA_SALIDA / "cobertura_provincial_dengue.csv", index=False)
    reporte.loc[reporte["estado"] == "error", ["anio", "semana", "archivo", "url", "patron_error", "error"]].to_csv(CARPETA_SALIDA / "errores_dengue.csv", index=False)
    aceptados = reporte["estado"].str.startswith("validado").sum()
    print(f"\nCobertura: {aceptados}/{len(reporte)} PDFs con datos verificables")


if __name__ == "__main__":
    main()
