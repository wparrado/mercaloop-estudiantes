#!/usr/bin/env bash
# docker/start-all.sh
#
# Arranca TODA la solución Mercaloop dentro de un solo contenedor:
#   [1] monolito           (app.main)              -> :8000
#   [2] catalog-service    (Sesión 3)              -> :8001
#   [3] gateway            (Strangler Fig backend) -> :9000
#   [4] frontend estático  (Sesión 4)              -> :8080
#
# Así un único `docker compose up` levanta back Y front, igual en local que
# en Codespaces, sin abrir 4 terminales como en las Sesiones 3 y 4.
#
# Los cuatro procesos corren sobre localhost DENTRO del contenedor, que es
# EXACTAMENTE el supuesto que hace gateway/main.py (http://localhost:8000 y
# http://localhost:8001). Por eso ningún archivo de los servicios necesita
# cambiar: el contenedor reproduce el mismo "localhost" del arranque manual.
set -uo pipefail

# Ctrl-C / `docker stop` -> tumbamos todo el grupo de procesos.
trap 'echo "==> Deteniendo Mercaloop..."; kill 0' EXIT INT TERM

echo "==> [1/4] Monolito Mercaloop          -> http://localhost:8000"
( cd /workspace && uvicorn app.main:app --host 0.0.0.0 --port 8000 ) &

echo "==> [2/4] Catalog Service (Sesion 3)  -> http://localhost:8001"
( cd /workspace/catalog-service && uvicorn app.main:app --host 0.0.0.0 --port 8001 ) &

echo "==> [3/4] Gateway (Strangler Fig)     -> http://localhost:9000"
( cd /workspace/gateway && uvicorn main:app --host 0.0.0.0 --port 9000 ) &

echo "==> [4/4] Frontend estatico           -> http://localhost:8080"
( cd /workspace && python -m http.server 8080 ) &

echo "==> Mercaloop arriba. Ctrl-C para detener todo."
# Si CUALQUIER proceso muere, salimos (el trap tumba el resto) para que el
# fallo sea visible en la salida de `docker compose up`.
wait -n
echo "!! Un servicio de Mercaloop termino inesperadamente. Revisa los logs de arriba."
