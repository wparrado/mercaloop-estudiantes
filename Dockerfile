# Dockerfile
#
# Imagen ÚNICA que empaqueta TODA la solución Mercaloop:
#   monolito + catalog-service + gateway + frontend estático.
#
# Un solo `docker compose up --build` levanta back y front, igual en local
# que en Codespaces. Los 4 procesos se lanzan desde docker/start-all.sh y
# corren sobre localhost dentro del contenedor (así el gateway encuentra al
# monolito y al catalog-service tal como en el arranque manual).
FROM python:3.11-slim

WORKDIR /workspace

# Dependencias de los tres backends (unión de los requirements de cada uno).
COPY requirements.txt ./requirements.txt
COPY gateway/requirements.txt ./gateway/requirements.txt
COPY catalog-service/requirements.txt ./catalog-service/requirements.txt
RUN pip install --no-cache-dir \
      -r requirements.txt \
      -r gateway/requirements.txt \
      -r catalog-service/requirements.txt

# Código de los servicios backend...
COPY app/ ./app/
COPY catalog-service/ ./catalog-service/
COPY gateway/ ./gateway/

# ...y los frontends estáticos (Sesión 4), que se sirven en el puerto 8080.
COPY frontend-monolith/ ./frontend-monolith/
COPY frontend-shell/ ./frontend-shell/
COPY frontend-shared/ ./frontend-shared/
COPY catalog-remote/ ./catalog-remote/

# Lanzador de los 4 procesos.
COPY docker/start-all.sh ./docker/start-all.sh
RUN chmod +x ./docker/start-all.sh

# 8000 monolito · 8001 catalog-service · 9000 gateway · 8080 frontend
EXPOSE 8000 8001 9000 8080

CMD ["./docker/start-all.sh"]
