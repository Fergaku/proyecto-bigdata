# Bitácora de ingesta

## 2026-12-10 — Transferencia y respaldo

- Decisión: preservar el avance local antes de integrar Google Drive.
- Verificación: repositorio `proyecto-bigdata`, rama `ingestion-datos`; se partió de `ecd56cf`.
- Resultado: commit local `1310487` (`chore: respaldar avance de ingesta historica de dengue`), sin push.
- Verificación de insumos: 331 PDF locales de dengue, 562.353.963 bytes; 95 validaciones completas, 53 parciales y 183 errores en `cobertura_dengue.csv`.
- Seguridad: se actualizó `.gitignore` para credenciales OAuth, tokens, secretos y claves antes de generar credenciales.
- Pendiente inmediato: diseñar cliente de Google Drive y pedir intervención del usuario únicamente al requerir Google Cloud/OAuth.

## 2026-12-10 — Cliente de Google Drive sin OAuth

- Decisión: implementar la lógica reutilizable sin crear credenciales, tokens ni abrir un navegador.
- Resultado: `ingestion/drive_client.py` ofrece autenticación diferida, carpetas idempotentes, deduplicación SHA-256, subida resumible, descarga validada y metadatos de procedencia.
- Control: el módulo importa SDKs de Google únicamente durante autenticación/transferencia para permitir pruebas offline de su lógica local.
- Pendiente: instalar las dependencias, configurar un proyecto Google Cloud y ejecutar la prueba de un único PDF con autorización del usuario.
