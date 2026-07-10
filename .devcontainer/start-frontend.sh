#!/bin/bash
cd "$(dirname "$0")/.." || exit 0

if pgrep -f "http.server 8080" > /dev/null 2>&1; then
  echo "Frontend estatico ya estaba corriendo en el puerto 8080."
else
  nohup python3 -m http.server 8080 < /dev/null > /tmp/frontend.log 2>&1 &
  disown 2>/dev/null || true
  sleep 1
  if pgrep -f "http.server 8080" > /dev/null 2>&1; then
    echo "Frontend estatico arrancado en el puerto 8080."
  else
    echo "No se pudo arrancar el frontend automaticamente. Corre a mano: python3 -m http.server 8080"
  fi
fi

echo "Backend: ejecuta uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
