# app/event_bus.py
#
# Bus de eventos en memoria (pub/sub mínimo) para las dinámicas de las
# Sesiones 5 y 6. A PROPÓSITO no es Kafka ni RabbitMQ: es un juguete
# didáctico que ilustra la idea de "publicar y olvidar" (fire-and-forget).
#
# La clave pedagógica: publish() retorna INMEDIATAMENTE. El publicador
# nunca espera a que los handlers terminen. Un hilo de fondo consume la
# cola y despacha a los suscriptores. Así el productor queda desacoplado
# temporalmente del consumidor: si el consumidor es lento o falla, el
# productor no se entera ni se bloquea.

import queue
import threading

# Suscripciones: nombre de evento -> lista de handlers.
_subscribers: dict[str, list] = {}

# Cola de eventos pendientes de despachar. Cada item: (event_name, payload).
_event_queue: "queue.Queue" = queue.Queue()

# El hilo de fondo y su candado de arranque idempotente.
_worker_thread = None
_worker_lock = threading.Lock()


def subscribe(event_name: str, handler):
    """Registra un handler para un evento. Puede haber varios por evento."""
    _subscribers.setdefault(event_name, []).append(handler)
    print(f"[event_bus] Suscrito handler a '{event_name}'")


def publish(event_name: str, payload: dict):
    """Encola el evento y retorna INMEDIATAMENTE (fire-and-forget).

    No espera a los handlers. No sabe si tuvieron éxito. Ese es justamente
    el punto: el publicador queda desacoplado del consumidor.
    """
    _event_queue.put((event_name, payload))


def _dispatch(event_name: str, payload: dict):
    """Entrega un evento a todos sus handlers, aislando fallos."""
    for handler in _subscribers.get(event_name, []):
        try:
            handler(payload)
        except Exception as exc:
            # Un handler que revienta NO debe tumbar el hilo ni afectar a
            # los demás handlers ni al publicador. Se captura y se loguea.
            print(
                f"[event_bus] ERROR en handler de '{event_name}': "
                f"{type(exc).__name__}: {exc}"
            )


def _worker_loop():
    """Consume la cola indefinidamente y despacha cada evento."""
    while True:
        event_name, payload = _event_queue.get()
        _dispatch(event_name, payload)
        _event_queue.task_done()


def start_worker():
    """Arranca el hilo consumidor una sola vez (idempotente)."""
    global _worker_thread
    with _worker_lock:
        if _worker_thread is not None:
            return
        _worker_thread = threading.Thread(
            target=_worker_loop, name="event-bus-worker", daemon=True
        )
        _worker_thread.start()
        print("[event_bus] Worker arrancado")
