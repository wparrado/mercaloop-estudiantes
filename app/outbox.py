# app/outbox.py
#
# Transactional Outbox (Sesión 6).
#
# Problema que resuelve: si la lógica de negocio publicara el evento
# DIRECTAMENTE al bróker (event_bus.publish) dentro de la operación que
# persiste el pedido, y el bróker estuviera caído justo en ese instante,
# el pedido quedaría guardado PERO el evento se perdería para siempre ->
# inconsistencia.
#
# La solución del patrón Outbox: la operación de negocio NO publica al
# bróker. En su lugar escribe la intención de publicar en una "tabla
# outbox" (aquí, una lista en memoria) DENTRO de la misma transacción que
# persiste el pedido. Un proceso aparte (el "relay") lee esa tabla y
# publica los eventos pendientes al bróker cuando puede. Si el bróker
# está caído, los eventos simplemente esperan en estado "pending" hasta
# que vuelva. Nada se pierde.

import threading
import time

from app import event_bus

# Simula la tabla outbox de una base de datos real.
# Cada entrada: {id, event_name, payload, status}  status in {"pending","sent"}.
OUTBOX: list[dict] = []

# Simula que el bróker de mensajería está caído. Se controla EN RUNTIME
# (desde /admin/broker-down), no solo al arrancar. Cuando es True, el
# relay no publica nada y los eventos se acumulan en "pending".
BROKER_DOWN = False

# Contador de ids y candados.
_next_id = [1]
_outbox_lock = threading.Lock()

_relay_thread = None
_relay_lock = threading.Lock()


def write(event_name: str, payload: dict) -> str:
    """Agrega una entrada 'pending' a la outbox y retorna su id.

    Esto es lo que la lógica de negocio llama DENTRO de la misma operación
    que persiste el pedido. La lógica de negocio NUNCA llama a
    event_bus.publish() directamente: solo deja la intención aquí.
    """
    with _outbox_lock:
        entry_id = f"OBX-{_next_id[0]:04d}"
        _next_id[0] += 1
        OUTBOX.append(
            {
                "id": entry_id,
                "event_name": event_name,
                "payload": payload,
                "status": "pending",
            }
        )
    print(f"[outbox] Escrito {entry_id} -> '{event_name}' (pending)")
    return entry_id


def pending_count() -> int:
    """Cuántos eventos siguen sin publicarse (consulta rápida de estado)."""
    return sum(1 for entry in OUTBOX if entry["status"] == "pending")


def _relay_loop():
    """Publica los eventos pendientes al bróker, salvo que esté caído.

    Corre en un hilo de fondo. Cada ciclo, si BROKER_DOWN es False,
    recorre las entradas 'pending', las publica vía event_bus.publish()
    y las marca 'sent'. Si BROKER_DOWN es True, no hace nada: los eventos
    quedan 'pending' indefinidamente hasta que se reactive el bróker.
    """
    while True:
        if not BROKER_DOWN:
            for entry in OUTBOX:
                if entry["status"] == "pending":
                    event_bus.publish(entry["event_name"], entry["payload"])
                    entry["status"] = "sent"
                    print(
                        f"[outbox] Relay publicó {entry['id']} "
                        f"-> '{entry['event_name']}' (sent)"
                    )
        time.sleep(0.5)


def start_relay():
    """Arranca el hilo del relay una sola vez (idempotente)."""
    global _relay_thread
    with _relay_lock:
        if _relay_thread is not None:
            return
        _relay_thread = threading.Thread(
            target=_relay_loop, name="outbox-relay", daemon=True
        )
        _relay_thread.start()
        print("[outbox] Relay arrancado")
