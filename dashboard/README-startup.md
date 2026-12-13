Desde CMD o la terminal de VS Code, ejecuta estos pasos desde la carpeta del repositorio.

**1. Abrir Docker Desktop**

Espera a que Docker muestre que el engine está ejecutándose.

**2. Entrar al proyecto**

Si ya descargaste el proyecto:

```cmd
cd C:\Users\user\Documents\GitHub\proyecto-bigdata
```

Si necesitas clonarlo:

```cmd
git clone --branch dashboard --single-branch https://github.com/Fergaku/proyecto-bigdata.git
cd proyecto-bigdata
```

**3. Actualizar la rama**

```cmd
git switch dashboard
git pull origin dashboard
```

**4. Validar el Compose**

```cmd
docker compose config --quiet
docker compose config --services
```

Debe terminar sin errores de configuración.

**5. Levantar el dashboard con el clúster**

```cmd
docker compose up -d --build
```

Si solo quieres iniciar los servicios existentes sin reconstruir:

```cmd
docker compose up -d
```

**6. Verificar los contenedores**

```cmd
docker compose ps -a
```

Espera a que `dashboard` diga `Up` y `kafka` diga `healthy`.

**7. Abrir el dashboard**

Abre en el navegador:

```text
http://localhost:8501
```

Otras interfaces:

```text
http://localhost:8080  Spark
http://localhost:9870  HDFS
http://localhost:8085  Kafka UI
```

**8. Revisar errores**

```cmd
docker compose logs --tail 100 dashboard
docker compose logs --tail 100 kafka
```

Para reiniciar solamente el dashboard:

```cmd
docker compose restart dashboard
```

Para detener todo sin borrar los datos:

```cmd
docker compose down --remove-orphans
docker compose up -d --build
```

No uses `docker compose down -v`, porque puede eliminar los datos almacenados en HDFS.

**Nota:** si abre el dashboard pero muestra “Esperando alertas”, primero deben existir datos procesados y ejecutarse el productor y Spark Streaming. La vista demo requiere que `DASHBOARD_FUENTE` esté configurado como `demo` en el Compose.