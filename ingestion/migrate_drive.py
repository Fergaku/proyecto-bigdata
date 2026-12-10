"""Migra PDFs del MSP a una carpeta conocida de Drive, sin duplicarlos.

Google Drive es archivo documental auxiliar: este programa nunca borra los
PDF locales y los CSV procesados siguen disponibles para la demostración
offline. Requiere un ID explícito de la carpeta raíz compartida.
"""

from __future__ import annotations

import argparse
import csv
import re
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

try:  # Permite ejecutarlo como módulo o como script desde la raíz del repositorio.
    from ingestion.drive_client import DRIVE_ARCHIVE_SCOPE, GoogleDriveClient, create_drive_service, sha256_file
except ModuleNotFoundError:
    from drive_client import DRIVE_ARCHIVE_SCOPE, GoogleDriveClient, create_drive_service, sha256_file

RAW_DENGUE = Path("data/raw/dengue")
DOWNLOAD_REPORT = Path("data/extracted/reporte_descargas.csv")
MANIFEST = Path("data/extracted/drive_manifest.csv")
MIGRATION_COLUMNS = [
    "archivo", "ruta_local", "enfermedad", "anio", "semana", "url_msp", "sha256",
    "tamano_bytes", "drive_id", "enlace_visualizacion", "fecha_consulta_utc", "estado", "error",
]


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat()


def load_manifest(path: Path) -> dict[str, dict[str, str]]:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as source:
        return {row["archivo"]: row for row in csv.DictReader(source) if row.get("archivo")}


def write_manifest(path: Path, records: dict[str, dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as target:
        writer = csv.DictWriter(target, fieldnames=MIGRATION_COLUMNS, lineterminator="\n")
        writer.writeheader()
        for filename in sorted(records):
            writer.writerow({column: records[filename].get(column, "") for column in MIGRATION_COLUMNS})


def source_urls() -> dict[str, str]:
    report = pd.read_csv(DOWNLOAD_REPORT)
    return report.dropna(subset=["archivo", "url"]).set_index("archivo")["url"].to_dict()


def destination_for_year(client: GoogleDriveClient, root_id: str, year: int) -> str:
    original = client.ensure_folder("01 - Datos originales", root_id)
    msp = client.ensure_folder("MSP", original)
    dengue = client.ensure_folder("Dengue", msp)
    return client.ensure_folder(str(year), dengue)


def record_for(
    path: Path, year: int, week: int, source_url: str, archived, status: str, error: str = ""
) -> dict[str, str]:
    return {
        "archivo": path.name, "ruta_local": str(path), "enfermedad": "dengue",
        "anio": str(year), "semana": str(week), "url_msp": source_url,
        "sha256": archived.sha256 if archived else sha256_file(path),
        "tamano_bytes": str(archived.size if archived else path.stat().st_size),
        "drive_id": archived.id if archived else "",
        "enlace_visualizacion": archived.web_view_link or "" if archived else "",
        "fecha_consulta_utc": now_utc(), "estado": status, "error": error,
    }


def migrate(root_id: str, limit: int | None = None, only: str | None = None) -> tuple[int, int]:
    service = create_drive_service(
        Path("secrets/credentials.json"), Path("secrets/token.json"),
        scopes=(DRIVE_ARCHIVE_SCOPE,), allow_interactive_oauth=False,
    )
    client = GoogleDriveClient(service)
    root = client.folder(root_id)
    print(f"Raíz validada: {root['name']} ({root['id']})")
    urls, manifest = source_urls(), load_manifest(MANIFEST)
    paths = sorted(RAW_DENGUE.glob("*.pdf"))
    if only is not None:
        paths = [path for path in paths if path.name == only]
        if not paths:
            raise FileNotFoundError(f"No se encontró el PDF solicitado: {only}")
    if limit is not None:
        paths = paths[:limit]
    completed = failed = 0
    for path in paths:
        match = re.fullmatch(r"(\d{4})_SE(\d{1,2})\.pdf", path.name)
        if not match:
            print(f"OMITIDO {path.name}: nombre no canónico")
            continue
        year, week = map(int, match.groups())
        checksum = sha256_file(path)
        try:
            parent_id = destination_for_year(client, root_id, year)
            existing = client.find_by_sha256(checksum, name=path.name)
            if existing:
                archived = client.move_to_folder(existing.id, parent_id)
                if archived.size != path.stat().st_size or archived.sha256 != checksum:
                    raise ValueError("La copia existente no supera la verificación de integridad")
                status = "reutilizado_y_verificado"
            else:
                archived = client.upload(
                    path, parent_id, source_url=urls.get(path.name, ""), disease="dengue", year=year, week=week,
                )
                status = "subido_y_verificado"
            manifest[path.name] = record_for(path, year, week, urls.get(path.name, ""), archived, status)
            completed += 1
            print(f"OK {path.name}: {status}")
        except Exception as error:
            manifest[path.name] = record_for(path, year, week, urls.get(path.name, ""), None, "error", str(error))
            failed += 1
            print(f"ERROR {path.name}: {error}")
        write_manifest(MANIFEST, manifest)
    return completed, failed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root-folder-id", required=True, help="ID de la carpeta compartida existente en Drive")
    parser.add_argument("--limit", type=int, help="Límite de PDFs; úselo para una prueba controlada")
    parser.add_argument("--only", help="Migra un PDF canónico concreto; útil para la prueba inicial")
    args = parser.parse_args()
    completed, failed = migrate(args.root_folder_id, args.limit, args.only)
    print(f"Migración terminada: {completed} correctos, {failed} errores")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
