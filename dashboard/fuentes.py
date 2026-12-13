"""Fuentes de datos del dashboard: alertas de Kafka y datos demo."""
from __future__ import annotations

import json
import threading
from datetime import date, timedelta
from typing import Any
from uuid import uuid4

import pandas as pd
from confluent_kafka import Consumer

from data.geo.provincias import PROVINCIAS

COLUMNAS = [
    "provincia_cod",
    "semana_key",
    "enfermedad",
    "prob_brote",
    "nivel_riesgo",
    "casos",
    "lluvia_mm",
    "tasa_100k",
    "origen",
    "modelo",
    "horizonte",
]


def _numero(valor: Any, campo: str) -> float | None:
    if valor is None:
        return None
    try:
        return float(valor)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"El campo {campo} debe ser numérico.") from exc


def _codigo_provincia(valor: Any) -> str:
    codigo = str(valor).strip().zfill(2)
    if codigo not in PROVINCIAS:
        raise ValueError(f"Código de provincia desconocido: {valor!r}.")
    return codigo


def _fila_larga(mensaje: dict[str, Any]) -> dict[str, Any]:
    try:
        anio = int(mensaje["anio"])
        semana = int(mensaje["se"])
        enfermedad = str(mensaje["enfermedad"]).strip().lower()
        codigo = _codigo_provincia(mensaje["provincia_cod"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("Mensaje largo sin provincia, enfermedad o semana válida.") from exc

    if enfermedad not in {"dengue", "leptospirosis"} or not 1 <= semana <= 53:
        raise ValueError("Enfermedad o semana epidemiológica inválida.")
    return {
        "provincia_cod": codigo,
        "semana_key": anio * 100 + semana,
        "enfermedad": enfermedad,
        "prob_brote": _numero(mensaje.get("prob_brote"), "prob_brote"),
        "nivel_riesgo": mensaje.get("nivel_riesgo"),
        "casos": _numero(mensaje.get("casos"), "casos"),
        "lluvia_mm": _numero(mensaje.get("lluvia_mm"), "lluvia_mm"),
        "tasa_100k": _numero(mensaje.get("tasa_100k"), "tasa_100k"),
        "origen": mensaje.get("origen", "Kafka"),
        "modelo": mensaje.get("modelo"),
        "horizonte": mensaje.get("horizonte"),
    }


def _filas_spark(mensaje: dict[str, Any]) -> list[dict[str, Any]]:
    try:
        codigo = _codigo_provincia(mensaje["codigo_provincia"])
        anio = int(mensaje["anio_epi"])
        semana = int(mensaje["semana_epi"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("Mensaje Spark sin provincia o semana epidemiológica válida.") from exc

    if not 1 <= semana <= 53:
        raise ValueError("Semana epidemiológica inválida.")

    semana_key = anio * 100 + semana
    comunes = {
        "provincia_cod": codigo,
        "semana_key": semana_key,
        "casos": _numero(mensaje.get("casos_dengue"), "casos_dengue"),
        "lluvia_mm": _numero(mensaje.get("lluvia_mm"), "lluvia_mm"),
        "origen": mensaje.get("origen", "Spark"),
        "modelo": mensaje.get("modelo"),
        "horizonte": mensaje.get("horizonte"),
    }
    dengue_nivel = mensaje.get("dengue_nivel")
    if dengue_nivel not in {"bajo", "medio", "alto"}:
        dengue_nivel = None

    lepto_nivel = "alto" if mensaje.get("lepto_alerta") is True else "bajo"
    return [
        {
            **comunes,
            "enfermedad": "dengue",
            "prob_brote": _numero(mensaje.get("dengue_prob_alto"), "dengue_prob_alto"),
            "nivel_riesgo": dengue_nivel,
            "tasa_100k": _numero(mensaje.get("dengue_tasa_predicha_100k"), "dengue_tasa_predicha_100k"),
        },
        {
            **comunes,
            "enfermedad": "leptospirosis",
            "prob_brote": _numero(mensaje.get("lepto_prob"), "lepto_prob"),
            "nivel_riesgo": lepto_nivel,
            "tasa_100k": None,
        },
    ]


def _normalizar(mensaje: Any) -> list[dict[str, Any]]:
    if not isinstance(mensaje, dict):
        raise ValueError("El mensaje Kafka debe ser un objeto JSON.")
    if "codigo_provincia" in mensaje:
        return _filas_spark(mensaje)
    return [_fila_larga(mensaje)]


class AlertasKafka:
    """Consume alertas Spark de Kafka y las adapta al formato del dashboard."""

    def __init__(self, bootstrap: str, topic: str) -> None:
        self._consumer = Consumer(
            {
                "bootstrap.servers": bootstrap,
                "group.id": f"dashboard-{uuid4()}",
                "auto.offset.reset": "earliest",
                "enable.auto.commit": False,
            }
        )
        self._consumer.subscribe([topic])
        self._filas: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        self.total = 0
        self.invalidos = 0
        self.error: str | None = None

    def dataframe(self) -> pd.DataFrame:
        with self._lock:
            while True:
                mensaje = self._consumer.poll(0)
                if mensaje is None:
                    break
                if mensaje.error():
                    self.error = str(mensaje.error())
                    continue
                try:
                    contenido = json.loads(mensaje.value().decode("utf-8"))
                    self._filas.extend(_normalizar(contenido))
                    self.total += 1
                except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError):
                    self.invalidos += 1

            return pd.DataFrame(self._filas, columns=COLUMNAS)


def generar_demo() -> pd.DataFrame:
    """Crea registros marcados como simulados para probar la interfaz sin Kafka."""
    filas = []
    hoy = date.today()
    lunes = hoy - timedelta(days=hoy.weekday())
    for desfase in range(7, -1, -1):
        anio, semana, _ = (lunes - timedelta(weeks=desfase)).isocalendar()
        for indice, codigo in enumerate(PROVINCIAS):
            for enfermedad in ("dengue", "leptospirosis"):
                probabilidad = ((indice * 17 + desfase * 11 + (23 if enfermedad == "leptospirosis" else 0)) % 90) / 100
                nivel = "alto" if probabilidad >= 0.7 else "medio" if probabilidad >= 0.4 else "bajo"
                filas.append(
                    {
                        "provincia_cod": codigo,
                        "semana_key": anio * 100 + semana,
                        "enfermedad": enfermedad,
                        "prob_brote": probabilidad,
                        "nivel_riesgo": nivel,
                        "casos": int(probabilidad * (80 if enfermedad == "dengue" else 25)),
                        "lluvia_mm": 15.0 + ((indice * 7 + desfase * 13) % 120),
                        "tasa_100k": probabilidad * 35 if enfermedad == "dengue" else None,
                        "origen": "simulado",
                        "modelo": "demo",
                        "horizonte": "demo",
                    }
                )
    return pd.DataFrame(filas, columns=COLUMNAS)
