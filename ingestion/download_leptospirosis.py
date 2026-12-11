"""Descarga las gacetas de enfermedades zoonóticas (leptospirosis) del MSP.

Objetivo: reunir los PDF originales de 2020-2026 para extraer después los casos
de leptospirosis por provincia y semana epidemiológica.

Entradas: páginas anuales del MSP
  2020-2023: https://www.salud.gob.ec/enfermedades-zoonoticas-{anio}/
  2024-2026: https://www.salud.gob.ec/gacetas-enfermedades-zoonoticas-{anio}/
Salidas:
  data/raw/leptospirosis/{anio}/<nombre original del PDF>
  data/extracted/reporte_descargas_leptospirosis.csv

Decisión: el nombre del archivo y el texto del enlace NO son fiables para saber
la semana (p. ej. 2023 "SE-39.pdf" enlazado como SE 09, 2026 "SE-333",
2022 "Leptospira-161"). Por eso se conserva el nombre original y aquí solo se
registra una semana candidata; la semana definitiva la lee el extractor desde
el encabezado del PDF y la contrasta con esta.

El proceso es incremental: no vuelve a descargar PDF válidos ya guardados.
"""
from __future__ import annotations

import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urljoin, urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.salud.gob.ec"
CARPETA_RAW = Path("data/raw/leptospirosis")
CARPETA_SALIDA = Path("data/extracted")
ANIOS = list(range(2020, 2027))
PLANTILLAS = [
    "{base}/enfermedades-zoonoticas-{anio}/",
    "{base}/gacetas-enfermedades-zoonoticas-{anio}/",
]

session = requests.Session()
session.headers.update({"User-Agent": "Mozilla/5.0 (Proyecto academico UEES)"})


def semana_desde_texto(texto: str) -> int | None:
    """Semana en textos como 'Gaceta Zoonóticas SE – 20 – 2025' o 'SE-30-2020'."""
    m = re.search(r"\bSE\s*[\-–—]?\s*(\d{1,2})\s*[\-–—]\s*20\d\d\b", texto, re.I)
    return int(m.group(1)) if m and 1 <= int(m.group(1)) <= 53 else None


def semana_desde_url(nombre: str) -> int | None:
    """Semana candidata desde el nombre del archivo; None si es ambigua."""
    base = re.sub(r"\.pdf$", "", nombre, flags=re.I)
    # Acumulados 2025: 'SE-01-20_2025' -> 20 (la semana es el final del rango)
    m = re.search(r"SE[\-_ ]*0?1[\-_ ](\d{1,2})_20\d\d", base, re.I)
    if not m:
        m = re.search(r"SE(?:M)?[\-_ ]*(\d{1,2})(?!\d)", base, re.I)
    if not m:
        m = re.search(r"ZOON[OÓ]TICAS[\-_ ]+(\d{1,2})(?!\d)", base, re.I)
    if not m:
        return None
    semana = int(m.group(1))
    return semana if 1 <= semana <= 53 else None


def obtener_enlaces(anio: int) -> tuple[str, list[dict]]:
    ultimo_error = None
    for plantilla in PLANTILLAS:
        url = plantilla.format(base=BASE_URL, anio=anio)
        try:
            r = session.get(url, timeout=60)
            r.raise_for_status()
        except requests.RequestException as error:
            ultimo_error = error
            continue
        soup = BeautifulSoup(r.text, "html.parser")
        enlaces, vistos = [], set()
        for a in soup.find_all("a", href=True):
            href = urljoin(url, a["href"])
            nombre = unquote(urlparse(href).path).rsplit("/", 1)[-1]
            if not nombre.lower().endswith(".pdf") or href in vistos:
                continue
            texto = a.get_text(" ", strip=True)
            if not re.search(r"zoon|lepto|eventos|gaceta|\bSE\b", f"{texto} {nombre}", re.I):
                continue
            vistos.add(href)
            semana_texto = semana_desde_texto(texto)
            semana_url = semana_desde_url(nombre)
            enlaces.append({
                "anio": anio,
                "pagina": url,
                "url": href,
                "archivo": nombre,
                "texto_enlace": texto,
                "semana_texto": semana_texto,
                "semana_url": semana_url,
                "semana_candidata": semana_texto or semana_url,
                "conflicto_semana": bool(semana_texto and semana_url and semana_texto != semana_url),
            })
        if enlaces:
            return url, enlaces
    raise RuntimeError(f"Sin página de gacetas zoonóticas para {anio}: {ultimo_error}")


def descargar(enlace: dict) -> str:
    destino = CARPETA_RAW / str(enlace["anio"]) / enlace["archivo"]
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists() and destino.read_bytes()[:5] == b"%PDF-":
        return "existente"
    r = session.get(enlace["url"], timeout=90)
    r.raise_for_status()
    if not r.content.startswith(b"%PDF-"):
        raise ValueError("El archivo recibido no es un PDF")
    destino.write_bytes(r.content)
    time.sleep(0.5)  # no saturar el servidor del MSP
    return "descargado"


def main() -> None:
    CARPETA_SALIDA.mkdir(parents=True, exist_ok=True)
    filas = []
    for anio in ANIOS:
        print(f"\n--- ZOONÓTICAS {anio} ---")
        try:
            pagina, enlaces = obtener_enlaces(anio)
        except Exception as error:
            print(f"Error consultando {anio}: {error}")
            filas.append({"anio": anio, "estado": "error_consulta", "error": str(error)})
            continue
        print(f"{pagina}: {len(enlaces)} PDF")
        for enlace in enlaces:
            error = ""
            try:
                estado = descargar(enlace)
            except Exception as e:
                estado, error = "error", str(e)
            print(f"  {estado:10s} SE {enlace['semana_candidata']} {enlace['archivo']}")
            filas.append({**enlace, "ruta_local": str(CARPETA_RAW / str(anio) / enlace["archivo"]),
                          "estado": estado, "error": error,
                          "fecha_consulta_utc": datetime.now(timezone.utc).isoformat()})
    reporte = pd.DataFrame(filas)
    reporte.to_csv(CARPETA_SALIDA / "reporte_descargas_leptospirosis.csv", index=False)
    ok = reporte["estado"].isin(["descargado", "existente"]).sum() if "estado" in reporte else 0
    print(f"\nPDF disponibles: {ok}. Reporte: {CARPETA_SALIDA / 'reporte_descargas_leptospirosis.csv'}")


if __name__ == "__main__":
    main()
