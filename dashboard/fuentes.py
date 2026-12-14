"""Fuentes de datos del dashboard.

1. AlertasKafka: consume el tópico `alertas-riesgo` en un hilo de fondo y convierte cada
   mensaje al "formato largo" que usa app.py (una fila por provincia, enfermedad y semana).
2. generar_demo(): datos SINTÉTICOS para probar la interfaz sin el clúster
   (llevan origen = "simulado" y la app muestra un aviso).

Formato largo (columnas):
    provincia_cod, enfermedad, anio, se, semana_key (= anio*100 + se), prob_brote,
    nivel_riesgo, tasa_100k, casos, lluvia_mm, modelo, horizonte, origen

Mensaje de Spark (streaming_alertas.py, ver docs/FLUJO_STREAMING.md):
    codigo_provincia, anio_epi, semana_epi, provincia, horizonte, dengue_tasa_predicha_100k,
    dengue_prob_alto, dengue_nivel, dengue_ranking, lepto_prob, lepto_alerta, modelo, generado_en
Cada mensaje de Spark se divide en dos filas: dengue y leptospirosis.
"""
from __future__ import annotations

import json
import threading
import time
import uuid

import numpy as np
import pandas as pd

from provincias import NOMBRE_A_COD, PROVINCIAS, normalizar

COLUMNAS = ["provincia_cod", "enfermedad", "anio", "se", "semana_key", "prob_brote", "nivel_riesgo",
            "tasa_100k", "casos", "lluvia_mm", "modelo", "horizonte", "origen", "generado_en", "recibido_en"]
NIVELES_VALIDOS = {"bajo", "medio", "alto"}

# Nombres alternativos aceptados para los campos opcionales de casos y lluvia.
CAMPOS_CASOS = {"dengue": ["casos_dengue", "dengue_casos"], "leptospirosis": ["casos_lepto", "lepto_casos"]}
CAMPOS_LLUVIA = ["lluvia_mm", "lluvia_semanal_mm"]


def _primero(msg: dict, claves: list[str]):
    for c in claves:
        if msg.get(c) is not None:
            return msg[c]
    return None


def _codigo(msg: dict) -> str | None:
    cod = msg.get("codigo_provincia", msg.get("provincia_cod"))
    if cod is not None:
        cod = str(cod).strip().zfill(2)
        return cod if cod in PROVINCIAS else None
    if msg.get("provincia"):
        return NOMBRE_A_COD.get(normalizar(msg["provincia"]))
    return None


def _fila(cod, enf, anio, se, prob, nivel, tasa, casos, lluvia, msg) -> dict:
    anio, se = int(anio), int(se)
    nivel = str(nivel).lower() if nivel is not None else None
    return {"provincia_cod": cod, "enfermedad": enf, "anio": anio, "se": se, "semana_key": anio * 100 + se,
            "prob_brote": None if prob is None else float(prob),
            "nivel_riesgo": nivel if nivel in NIVELES_VALIDOS else None,
            "tasa_100k": None if tasa is None else float(tasa),
            "casos": None if casos is None else float(casos),
            "lluvia_mm": None if lluvia is None else float(lluvia),
            "modelo": msg.get("modelo"), "horizonte": msg.get("horizonte"),
            "origen": msg.get("origen", "modelo"), "generado_en": msg.get("generado_en"), "recibido_en": None}


def mensaje_a_filas(msg: dict) -> list[dict]:
    """Convierte un mensaje (formato Spark o formato largo) en filas del formato largo.
    Lanza ValueError si el mensaje no se puede interpretar."""
    cod = _codigo(msg)
    if cod is None:
        raise ValueError("provincia desconocida")
    lluvia = _primero(msg, CAMPOS_LLUVIA)

    if "anio_epi" in msg:  # formato de Spark
        anio, se = msg["anio_epi"], msg["semana_epi"]
        if "dengue_prob_brote" in msg:  # contrato v2 (14-dic-2026): probabilidad de brote según el canal endémico
            filas = [_fila(cod, "dengue", anio, se, msg.get("dengue_prob_brote"), msg.get("dengue_nivel"),
                           msg.get("dengue_tasa_predicha_100k"), _primero(msg, CAMPOS_CASOS["dengue"]), lluvia,
                           {**msg, "modelo": msg.get("modelo_dengue")})]
            filas.append(_fila(cod, "leptospirosis", anio, se, msg.get("lepto_prob_brote"), msg.get("lepto_nivel"), None,
                               _primero(msg, CAMPOS_CASOS["leptospirosis"]), lluvia, {**msg, "modelo": msg.get("modelo_lepto")}))
            return filas
        filas = [_fila(cod, "dengue", anio, se, msg.get("dengue_prob_alto"), msg.get("dengue_nivel"),
                       msg.get("dengue_tasa_predicha_100k"), _primero(msg, CAMPOS_CASOS["dengue"]), lluvia, msg)]
        if "lepto_prob" in msg:
            # El modelo de leptospirosis es binario (al menos un caso en t+2..t+4): solo hay
            # "alto" (alerta) o "bajo". No se inventa un nivel medio sin un umbral validado.
            alerta = msg.get("lepto_alerta")
            nivel = None if alerta is None else ("alto" if alerta else "bajo")
            # `modelo` del mensaje es el de la alerta de dengue; el de lepto no viene en el contrato.
            filas.append(_fila(cod, "leptospirosis", anio, se, msg.get("lepto_prob"), nivel, None,
                               _primero(msg, CAMPOS_CASOS["leptospirosis"]), lluvia, {**msg, "modelo": None}))
        return filas

    if "enfermedad" in msg:  # formato largo
        return [_fila(cod, str(msg["enfermedad"]).lower(), msg["anio"], msg["se"], msg.get("prob_brote"),
                      msg.get("nivel_riesgo"), msg.get("tasa_100k"), msg.get("casos"), lluvia, msg)]
    raise ValueError("formato no reconocido")


class AlertasKafka:
    """Consumidor en segundo plano. Lee el tópico desde el principio con un grupo propio
    (cada sesión del dashboard ve todo el historial publicado) y guarda la última alerta de
    cada provincia, enfermedad y semana."""

    def __init__(self, bootstrap: str, topico: str):
        self.bootstrap, self.topico = bootstrap, topico
        self.error: str | None = None
        self.topico_existe: bool | None = None  # None = aún sin comprobar
        self.revisado = threading.Event()  # se activa tras la primera comprobación de conexión
        self.total = 0
        self.invalidos = 0
        self._filas: dict[tuple, dict] = {}
        self._lock = threading.Lock()
        threading.Thread(target=self._bucle, daemon=True).start()

    def _bucle(self):
        try:
            from confluent_kafka import Consumer, KafkaError
            def al_fallar(err):  # librdkafka avisa aquí (no en poll) cuando el broker no responde
                if err.code() in (KafkaError._ALL_BROKERS_DOWN, KafkaError._TRANSPORT, KafkaError._RESOLVE):
                    self.error = f"El broker {self.bootstrap} no responde. ¿Está levantado el docker-compose?"

            c = Consumer({"bootstrap.servers": self.bootstrap, "group.id": f"dashboard-{uuid.uuid4().hex[:8]}",
                          "auto.offset.reset": "earliest", "enable.auto.commit": False, "error_cb": al_fallar})
            c.subscribe([self.topico])
        except Exception as e:  # noqa: BLE001
            self.error = str(e)
            self.revisado.set()
            return
        ultima_revision = 0.0
        while True:
            if time.monotonic() - ultima_revision > 10:  # comprobación periódica de conexión
                ultima_revision = time.monotonic()
                try:
                    md = c.list_topics(self.topico, timeout=3)
                    self.error = None
                    t = md.topics.get(self.topico)
                    self.topico_existe = t is not None and t.error is None
                except Exception:  # noqa: BLE001
                    self.error = f"El broker {self.bootstrap} no responde. ¿Está levantado el docker-compose?"
                self.revisado.set()
            m = c.poll(1.0)
            if m is None:
                continue
            if m.error():
                if m.error().code() != KafkaError._PARTITION_EOF:
                    self.error = str(m.error())
                continue
            self.error = None
            try:
                filas = mensaje_a_filas(json.loads(m.value()))
            except Exception:  # noqa: BLE001
                with self._lock:
                    self.total += 1
                    self.invalidos += 1
                continue
            ahora = pd.Timestamp.now()
            with self._lock:
                self.total += 1
                for f in filas:
                    f["recibido_en"] = ahora
                    self._filas[(f["provincia_cod"], f["enfermedad"], f["semana_key"])] = f

    def dataframe(self) -> pd.DataFrame:
        with self._lock:
            filas = list(self._filas.values())
        return pd.DataFrame(filas, columns=COLUMNAS)


def generar_demo(semanas: int = 20, anio: int = 2025, semana_final: int = 40, semilla: int = 7) -> pd.DataFrame:
    """Datos SINTÉTICOS (no provienen del MSP ni del modelo). Solo para probar la interfaz."""
    rng = np.random.default_rng(semilla)
    filas = []
    for cod, (_, _, _, region) in PROVINCIAS.items():
        base = {"costa": 0.45, "amazonia": 0.35, "sierra": 0.08, "insular": 0.05}[region]
        for k in range(semanas):
            se = semana_final - semanas + 1 + k
            lluvia = max(0.0, rng.gamma(2.0, 20.0 if region != "sierra" else 8.0))
            for enf, factor in (("dengue", 1.0), ("leptospirosis", 0.6)):
                p = float(np.clip(base * factor + 0.004 * lluvia + rng.normal(0, 0.08), 0, 1))
                alto, medio = (0.6, 0.3) if enf == "dengue" else (0.5, 0.3)  # umbrales ficticios de la demo
                nivel = "alto" if p >= alto else "medio" if p >= medio else "bajo"
                filas.append({"provincia_cod": cod, "enfermedad": enf, "anio": anio, "se": se,
                              "semana_key": anio * 100 + se, "prob_brote": round(p, 3), "nivel_riesgo": nivel,
                              "tasa_100k": round(p * 40, 1) if enf == "dengue" else None,
                              "casos": float(rng.poisson(p * 30)), "lluvia_mm": round(lluvia, 1),
                              "modelo": "demo", "horizonte": "t+2 a t+4", "origen": "simulado",
                              "generado_en": None, "recibido_en": None})
    return pd.DataFrame(filas, columns=COLUMNAS)
