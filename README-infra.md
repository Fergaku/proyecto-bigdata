# Infraestructura local (HDFS + Kafka + Spark)

## Requisitos
- Docker Desktop (WSL2) con al menos 6-8 GB de RAM asignada
- Git

## Levantar
```powershell
docker compose up -d
docker compose ps
```
Los contenedores `hdfs-init` y `kafka-init` corren una vez y terminan (estado `Exited (0)`): crean `/raw`, `/processed`, `/models` y los topicos.

## Interfaces
| Servicio | URL |
|---|---|
| HDFS NameNode | http://localhost:9870 |
| Spark Master | http://localhost:8080 |
| Spark Worker 1 / 2 | http://localhost:8081 / http://localhost:8082 |
| Kafka UI | http://localhost:8085 |

## Conexiones (para el resto del equipo)
| Desde | HDFS | Kafka | Spark |
|---|---|---|---|
| Contenedores | `hdfs://namenode:9000` | `kafka:9092` | `spark://spark-master:7077` |
| Tu maquina (Windows) | http://localhost:9870 (UI) | `localhost:29092` | http://localhost:8080 (UI) |

## Verificacion
```powershell
# HDFS: debe mostrar 2 DataNodes vivos
docker compose exec namenode hdfs dfsadmin -report
docker compose exec namenode hdfs dfs -ls /

# Kafka: listar topicos
docker compose exec kafka /opt/kafka/bin/kafka-topics.sh --bootstrap-server kafka:9092 --list

# Kafka: productor y consumidor de consola (dos terminales)
docker compose exec -it kafka /opt/kafka/bin/kafka-console-producer.sh --bootstrap-server kafka:9092 --topic clima
docker compose exec -it kafka /opt/kafka/bin/kafka-console-consumer.sh --bootstrap-server kafka:9092 --topic clima --from-beginning

# Spark: prueba de integracion Spark <-> HDFS <-> Kafka
docker compose exec spark-master /opt/spark/bin/spark-submit --master spark://spark-master:7077 --conf spark.jars.ivy=/tmp/ivy --packages org.apache.spark:spark-sql-kafka-0-10_2.13:4.0.2 /opt/app/test_stack.py
```
Si cambias la version de Spark en `.env`, cambia tambien la version del paquete del conector en el comando.

## Reiniciar de cero
```powershell
docker compose down -v
docker compose up -d
```
