"""Cliente reutilizable e idempotente para archivar insumos en Google Drive.

Las credenciales no viven en el repositorio. Configure las rutas locales con
GOOGLE_DRIVE_CREDENTIALS_FILE y GOOGLE_DRIVE_TOKEN_FILE antes de iniciar OAuth.
"""

from __future__ import annotations

import hashlib
import mimetypes
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

DRIVE_SCOPE = "https://www.googleapis.com/auth/drive.file"
DRIVE_ARCHIVE_SCOPE = "https://www.googleapis.com/auth/drive"
FOLDER_MIME_TYPE = "application/vnd.google-apps.folder"


@dataclass(frozen=True)
class DriveFile:
    """Metadatos mínimos de un objeto archivado en Drive."""

    id: str
    name: str
    size: int
    sha256: str
    web_view_link: str | None
    created_time: str | None
    reused: bool


def sha256_file(path: Path, block_size: int = 1024 * 1024) -> str:
    """Calcula el hash SHA-256 sin cargar el archivo entero en memoria."""
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(block_size), b""):
            digest.update(block)
    return digest.hexdigest()


def _google_dependencies() -> tuple[Any, Any, Any, Any, Any, Any]:
    """Importa SDKs solo al autenticar, para permitir pruebas offline del módulo."""
    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload
    except ImportError as error:
        raise RuntimeError(
            "Faltan dependencias de Google Drive. Instale requirements.txt antes de usar OAuth."
        ) from error
    return Request, Credentials, InstalledAppFlow, build, MediaFileUpload, MediaIoBaseDownload


def create_drive_service(
    credentials_file: Path,
    token_file: Path,
    scopes: Iterable[str] = (DRIVE_SCOPE,),
    allow_interactive_oauth: bool = True,
) -> Any:
    """Crea un servicio Drive v3 y persiste el token solo en la ruta ignorada.

    Si no hay token válido y ``allow_interactive_oauth`` es falso, falla sin
    abrir navegador; resulta útil para ejecuciones no interactivas.
    """
    Request, Credentials, InstalledAppFlow, build, _, _ = _google_dependencies()
    scopes = list(scopes)
    credentials = None
    if token_file.exists():
        credentials = Credentials.from_authorized_user_file(str(token_file), scopes)
    if credentials and credentials.expired and credentials.refresh_token:
        credentials.refresh(Request())
    if not credentials or not credentials.valid:
        if not allow_interactive_oauth:
            raise RuntimeError("No existe un token OAuth válido y OAuth interactivo está deshabilitado.")
        if not credentials_file.exists():
            raise FileNotFoundError(f"No se encontró el archivo OAuth: {credentials_file}")
        credentials = InstalledAppFlow.from_client_secrets_file(
            str(credentials_file), scopes
        ).run_local_server(port=0)
    token_file.parent.mkdir(parents=True, exist_ok=True)
    token_file.write_text(credentials.to_json(), encoding="utf-8")
    return build("drive", "v3", credentials=credentials, cache_discovery=False)


class GoogleDriveClient:
    """Operaciones de Drive con deduplicación por SHA-256 y verificación."""

    def __init__(self, service: Any) -> None:
        self.service = service

    @staticmethod
    def _escape_query(value: str) -> str:
        return value.replace("\\", "\\\\").replace("'", "\\'")

    def _list(self, query: str, fields: str) -> list[dict[str, Any]]:
        response = self.service.files().list(
            q=query,
            spaces="drive",
            fields=f"files({fields})",
            pageSize=100,
        ).execute()
        return response.get("files", [])

    def ensure_folder(self, name: str, parent_id: str | None = None) -> str:
        """Obtiene o crea una carpeta; útil para enfermedad/año."""
        clauses = [f"name = '{self._escape_query(name)}'", f"mimeType = '{FOLDER_MIME_TYPE}'", "trashed = false"]
        if parent_id:
            clauses.append(f"'{self._escape_query(parent_id)}' in parents")
        found = self._list(" and ".join(clauses), "id,name")
        if found:
            return found[0]["id"]
        metadata: dict[str, Any] = {"name": name, "mimeType": FOLDER_MIME_TYPE}
        if parent_id:
            metadata["parents"] = [parent_id]
        return self.service.files().create(body=metadata, fields="id").execute()["id"]

    def folder(self, folder_id: str) -> dict[str, Any]:
        """Obtiene y valida una carpeta conocida por ID, sin listar todo Drive."""
        item = self.service.files().get(
            fileId=folder_id, fields="id,name,mimeType,webViewLink,parents"
        ).execute()
        if item.get("mimeType") != FOLDER_MIME_TYPE:
            raise ValueError(f"El identificador {folder_id!r} no corresponde a una carpeta de Drive")
        return item

    def move_to_folder(self, file_id: str, destination_parent_id: str) -> DriveFile:
        """Reubica una copia existente para evitar una segunda carga del mismo hash."""
        item = self.service.files().get(
            fileId=file_id,
            fields="id,name,size,webViewLink,createdTime,parents,appProperties",
        ).execute()
        current_parents = item.get("parents", [])
        if current_parents != [destination_parent_id]:
            item = self.service.files().update(
                fileId=file_id,
                addParents=destination_parent_id,
                removeParents=",".join(current_parents),
                fields="id,name,size,webViewLink,createdTime,appProperties",
            ).execute()
        return DriveFile(
            id=item["id"], name=item["name"], size=int(item.get("size", 0)),
            sha256=item.get("appProperties", {}).get("sha256", ""),
            web_view_link=item.get("webViewLink"), created_time=item.get("createdTime"), reused=True,
        )

    def find_by_sha256(
        self, sha256: str, parent_id: str | None = None, name: str | None = None
    ) -> DriveFile | None:
        """Encuentra una carga previa por contenido e identidad documental."""
        clauses = [
            "appProperties has { key='sha256' and value='%s' }" % self._escape_query(sha256),
            "trashed = false",
        ]
        if parent_id:
            clauses.append(f"'{self._escape_query(parent_id)}' in parents")
        if name:
            clauses.append(f"name = '{self._escape_query(name)}'")
        matches = self._list(
            " and ".join(clauses),
            "id,name,size,webViewLink,createdTime,appProperties",
        )
        if not matches:
            return None
        item = matches[0]
        return DriveFile(
            id=item["id"], name=item["name"], size=int(item.get("size", 0)),
            sha256=item.get("appProperties", {}).get("sha256", sha256),
            web_view_link=item.get("webViewLink"), created_time=item.get("createdTime"), reused=True,
        )

    def upload(
        self,
        path: Path,
        parent_id: str,
        *,
        source_url: str,
        disease: str,
        year: int,
        week: int,
    ) -> DriveFile:
        """Sube un archivo o devuelve la copia existente con el mismo SHA-256."""
        path = Path(path)
        if not path.is_file():
            raise FileNotFoundError(path)
        checksum = sha256_file(path)
        existing = self.find_by_sha256(checksum, parent_id, path.name)
        if existing:
            if existing.size != path.stat().st_size:
                raise ValueError(f"Integridad inconsistente para copia existente: {existing.id}")
            return existing
        _, _, _, _, MediaFileUpload, _ = _google_dependencies()
        metadata = {
            "name": path.name,
            "parents": [parent_id],
            "appProperties": {
                "sha256": checksum,
                "source_url": source_url,
                "disease": disease,
                "year": str(year),
                "week": str(week),
            },
        }
        media = MediaFileUpload(
            str(path), mimetype=mimetypes.guess_type(path.name)[0] or "application/octet-stream",
            resumable=True,
        )
        item = self.service.files().create(
            body=metadata, media_body=media,
            fields="id,name,size,webViewLink,createdTime,appProperties",
        ).execute()
        archived = DriveFile(
            id=item["id"], name=item["name"], size=int(item.get("size", 0)),
            sha256=item.get("appProperties", {}).get("sha256", ""),
            web_view_link=item.get("webViewLink"), created_time=item.get("createdTime"), reused=False,
        )
        if archived.size != path.stat().st_size or archived.sha256 != checksum:
            raise ValueError(f"Verificación posterior a carga falló para {path.name}")
        return archived

    def download(self, file_id: str, destination: Path, expected_sha256: str) -> Path:
        """Descarga y valida SHA-256 antes de considerar la copia utilizable."""
        _, _, _, _, _, MediaIoBaseDownload = _google_dependencies()
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        request = self.service.files().get_media(fileId=file_id)
        with destination.open("wb") as target:
            downloader = MediaIoBaseDownload(target, request)
            done = False
            while not done:
                _, done = downloader.next_chunk()
        actual_sha256 = sha256_file(destination)
        if actual_sha256 != expected_sha256:
            destination.unlink(missing_ok=True)
            raise ValueError(f"SHA-256 no coincide al descargar {file_id}")
        return destination
