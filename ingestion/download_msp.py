
import requests
import pandas as pd
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse, unquote

BASE_URL = "https://www.salud.gob.ec" 
CARPETA_RAW = Path("data/raw/dengue") #carpeta donde se descargarán los archivos
CARPETA_SALIDA = Path("data/extracted")

# El proceso es incremental: no vuelve a descargar PDFs válidos ya guardados.
ANIOS = list(range(2020, 2027))

session = requests.Session()
session.headers.update({
    "User-Agent": "Mozilla/5.0 (Proyecto academico UEES)"
})


def obtener_enlaces(anio):

    url = f"{BASE_URL}/gacetas-vectoriales-{anio}/"

    respuesta = session.get(url, timeout=60)
    respuesta.raise_for_status()

    soup = BeautifulSoup(
        respuesta.text,
        "html.parser"
    )

    gacetas = {}

    for enlace in soup.find_all("a", href=True):

        href = urljoin(url, enlace["href"])
        ruta_url = unquote(urlparse(href).path)

        # Solo queremos documentos PDF
        if not ruta_url.lower().endswith(".pdf"):
            continue

        texto = enlace.get_text(" ", strip=True)

        # Los archivos antiguos pueden decir "Click aquí"
        if re.search(r"click|clic|aquí", texto, re.I):
            texto = enlace.parent.get_text(
                " ", strip=True
            )

        # Excluir documentos que no son la gaceta de vectores/dengue.
        contexto = f"{texto} {ruta_url}"
        if re.search(r"fiebre\s*amarilla|zoon[oó]tic|leptosp", contexto, re.I):
            continue

        # Identificar la semana epidemiológica
        patron = r"\bSE[\s_\-–—]*(\d{1,2})\b"

        coincidencia = re.search(patron, texto, re.IGNORECASE)

        if not coincidencia:
            coincidencia = re.search(
                patron, ruta_url, re.IGNORECASE
            )

        if not coincidencia:
            continue

        semana = int(coincidencia.group(1))

        if not 1 <= semana <= 53:
            continue

        if semana in gacetas:
            if gacetas[semana] != href:
                print(
                    f"ADVERTENCIA: enlaces distintos "
                    f"para SE {semana}: "
                    f"{gacetas[semana]} | {href}"
                )
            continue

        gacetas[semana] = href

    return gacetas


def descargar_pdf(anio, semana, url):

    nombre = f"{anio}_SE{semana:02d}.pdf"
    destino = CARPETA_RAW / nombre

    # Evitar descargar archivos que ya tenemos
    if destino.exists():
        with destino.open("rb") as archivo:
            if archivo.read(5) == b"%PDF-":
                print(f"Ya existe: {nombre}")
                return "existente"

    respuesta = session.get(url, timeout=90)
    respuesta.raise_for_status()

    # Comprobar que recibimos un PDF real
    if not respuesta.content.startswith(b"%PDF-"):
        raise ValueError("El archivo recibido no es un PDF")

    destino.write_bytes(respuesta.content)

    print(f"Descargado: {nombre}")

    # Evitar saturar el servidor del MSP
    time.sleep(0.5)

    return "descargado"


def main():

    CARPETA_RAW.mkdir(
        parents=True, exist_ok=True
    )

    CARPETA_SALIDA.mkdir(
        parents=True, exist_ok=True
    )

    resultados = []

    for anio in ANIOS:

        print(f"\n--- GACETAS {anio} ---")

        try:
            enlaces = obtener_enlaces(anio)

        except Exception as error:

            print(f"Error consultando {anio}: {error}")

            resultados.append({
                "anio": anio,
                "estado": "error_consulta",
                "error": str(error)
            })

            continue

        print(f"Gacetas encontradas: {len(enlaces)}")

        if not enlaces:
            resultados.append({
                "anio": anio,
                "estado": "sin_enlaces"
            })

        for semana, url in sorted(enlaces.items()):

            error_descarga = ""

            try:
                estado = descargar_pdf(
                    anio, semana, url
                )

            except Exception as error:
                estado = "error"
                error_descarga = str(error)
                print(f"Error SE {semana}: {error}")

            resultados.append({
                "anio": anio,
                "semana": semana,
                "archivo": f"{anio}_SE{semana:02d}.pdf",
                "url": url,
                "estado": estado,
                "fecha_consulta": datetime.now(
                    timezone.utc
                ).isoformat(),
                "error": error_descarga
            })

    reporte = pd.DataFrame(resultados)

    reporte.to_csv(
        CARPETA_SALIDA / "reporte_descargas.csv",
        index=False
    )

    print("\nProceso finalizado.")
    print(f"PDF disponibles: {len(list(CARPETA_RAW.glob('*.pdf')))}")
    print("Reporte de descargas generado.")


if __name__ == "__main__":
    main()
