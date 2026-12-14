"""Carga en Kafka las alertas guardadas en el repositorio, para ver el tablero sin reentrenar los modelos.

Qué son: PREDICCIONES que spark/streaming_alertas.py publicó el 14-dic-2026 (14:05 UTC) al reproducir las semanas
históricas de 2025-2026. No son datos observados ni vigilancia en vivo. Este script las copia tal cual; no calcula nada.

Solo escribe en el tópico alertas-riesgo y solo las alertas que falten o sean distintas, así que repetirlo no duplica.

    docker compose exec dashboard python cargar_alertas.py            # publicar
    docker compose exec dashboard python cargar_alertas.py --revisar  # solo comparar, sin escribir
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

from confluent_kafka import Consumer, KafkaException, Producer, TopicPartition

ARCHIVO = Path(os.getenv("METRICAS_DIR", "reports/modelos")) / "alertas_reproduccion_historica_2025_2026.jsonl"


def llave(a: dict) -> tuple:
    return str(a["codigo_provincia"]).zfill(2), int(a["anio_epi"]), int(a["semana_epi"])


def particiones(consumidor: Consumer, topico: str, espera: int) -> list[int]:
    """Espera a que Kafka responda y exista el tópico (lo crea kafka-init al levantar Docker)."""
    limite = time.monotonic() + espera
    while True:
        try:
            t = consumidor.list_topics(timeout=5).topics.get(topico)
            if t is not None and t.error is None and t.partitions:
                return sorted(t.partitions)
        except KafkaException:
            pass
        if time.monotonic() > limite:
            sys.exit(f"Kafka no responde o no existe el tópico '{topico}'. Revisa `docker compose ps -a` y vuelve a intentarlo.")
        time.sleep(2)


def publicadas(consumidor: Consumer, topico: str, partes: list[int]) -> dict[tuple, dict]:
    """Última alerta publicada de cada provincia y semana (la misma que muestra el tablero)."""
    fin = {p: consumidor.get_watermark_offsets(TopicPartition(topico, p), timeout=10) for p in partes}
    pendientes = {p for p, (ini, alto) in fin.items() if alto > ini}
    consumidor.assign([TopicPartition(topico, p, fin[p][0]) for p in pendientes])
    ultimas: dict[tuple, dict] = {}
    while pendientes:
        m = consumidor.poll(15)
        if m is None:
            sys.exit("Kafka dejó de responder mientras se leía el tópico; no se publicó nada.")
        if m.error():
            raise KafkaException(m.error())
        if m.offset() < fin[m.partition()][1]:
            try:
                a = json.loads(m.value())
                ultimas[llave(a)] = a
            except (KeyError, TypeError, ValueError):
                pass  # mensaje con otro formato: no cuenta
        if m.offset() >= fin[m.partition()][1] - 1:
            pendientes.discard(m.partition())
    return ultimas


def main() -> None:
    ap = argparse.ArgumentParser(description="Carga en Kafka las alertas guardadas en el repositorio.")
    ap.add_argument("--archivo", type=Path, default=ARCHIVO)
    ap.add_argument("--bootstrap", default=os.getenv("KAFKA_BOOTSTRAP", "localhost:29092"))
    ap.add_argument("--topico", default=os.getenv("KAFKA_TOPIC", "alertas-riesgo"))
    ap.add_argument("--espera", type=int, default=90, help="segundos máximos esperando a Kafka")
    ap.add_argument("--revisar", action="store_true", help="solo comparar, sin publicar")
    args = ap.parse_args()

    alertas = [json.loads(x) for x in args.archivo.read_text(encoding="utf-8").splitlines() if x.strip()]
    lector = Consumer({"bootstrap.servers": args.bootstrap, "group.id": "cargar-alertas", "enable.auto.commit": False})
    actuales = publicadas(lector, args.topico, particiones(lector, args.topico, args.espera))
    lector.close()
    faltan = [a for a in alertas if actuales.get(llave(a)) != a]
    print(f"{len(alertas)} alertas en el archivo; {len(alertas) - len(faltan)} ya están en '{args.topico}'; {len(faltan)} por publicar.")
    if args.revisar or not faltan:
        return

    fallos: list[str] = []
    # murmur2: mismo reparto por provincia que usa Spark, para conservar el orden de los mensajes de cada provincia.
    productor = Producer({"bootstrap.servers": args.bootstrap, "partitioner": "murmur2_random", "enable.idempotence": True})
    for a in faltan:
        productor.produce(args.topico, key=llave(a)[0], value=json.dumps(a, ensure_ascii=False, separators=(",", ":")),
                          on_delivery=lambda err, _m: fallos.append(str(err)) if err else None)
        productor.poll(0)
    if productor.flush(60) or fallos:
        sys.exit(f"No se pudieron publicar todas las alertas: {fallos[:1] or 'tiempo agotado'}. Vuelve a ejecutarlo.")
    print(f"Listo: {len(faltan)} alertas publicadas. Recarga http://localhost:8501")


if __name__ == "__main__":
    main()
