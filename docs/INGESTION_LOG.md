# Bitácora de ingesta

## 2026-12-10 — Transferencia y respaldo

- Decisión: preservar el avance local antes de integrar Google Drive.
- Verificación: repositorio `proyecto-bigdata`, rama `ingestion-datos`; se partió de `ecd56cf`.
- Resultado: commit local `1310487` (`chore: respaldar avance de ingesta historica de dengue`), sin push.
- Verificación de insumos: 331 PDF locales de dengue, 562.353.963 bytes; 95 validaciones completas, 53 parciales y 183 errores en `cobertura_dengue.csv`.
- Seguridad: se actualizó `.gitignore` para credenciales OAuth, tokens, secretos y claves antes de generar credenciales.
- Pendiente inmediato: diseñar cliente de Google Drive y pedir intervención del usuario únicamente al requerir Google Cloud/OAuth.
