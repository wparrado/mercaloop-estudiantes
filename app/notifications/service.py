# app/notifications/service.py
#
# El servicio de notificaciones ahora reacciona a eventos del bus en vez
# de ser llamado directamente por orders (Sesiones 5 y 6).

import time

from app import event_bus
from app.shared_state import NOTIFICATIONS_LOG

# --- Flags para las dinámicas de clase ---------------------------------
# Se controlan en runtime desde /admin. NO son estado de negocio real,
# son perillas para provocar los escenarios en vivo.

# Sesión 5: simula un envío LENTO (5s). Sirve para demostrar que, gracias
# al desacople por eventos, la lentitud del consumidor no frena al
# productor (create_order sigue respondiendo en milisegundos).
SIMULATE_SLOW = False

# Sesión 6: simula un FALLO irrecuperable del envío. Dispara la
# compensación de la saga (el pedido termina en requiere_revision_manual).
SIMULATE_FAILURE = False


def send_order_confirmation(order_id: str, customer_email: str):
    if SIMULATE_SLOW:
        # Consumidor lento: el desacople temporal debe absorber esto sin
        # que el productor lo note.
        time.sleep(5)

    if SIMULATE_FAILURE:
        # Fallo irrecuperable del "proveedor de correo".
        raise RuntimeError(
            f"Fallo al enviar la confirmación del pedido {order_id}"
        )

    message = f"[EMAIL a {customer_email}] Tu pedido {order_id} fue confirmado."
    NOTIFICATIONS_LOG.append(message)
    print(message)  # simula el envío
    return message


def handle_orden_creada(payload: dict):
    """Handler del evento 'OrdenCreada'.

    Intenta enviar la confirmación. Si falla, NO relanza la excepción al
    bus (eso solo la loguearía y se perdería); en su lugar publica un
    evento de compensación 'NotificacionFallida' para que orders reaccione.
    Esto es la coreografía de la saga: cada servicio reacciona a eventos y
    emite nuevos eventos, sin un orquestador central.
    """
    try:
        send_order_confirmation(payload["order_id"], payload["customer_email"])
    except Exception as exc:
        print(
            f"[notifications] Falló el envío para {payload['order_id']}: "
            f"{type(exc).__name__}: {exc} -> publicando 'NotificacionFallida'"
        )
        event_bus.publish(
            "NotificacionFallida", {"order_id": payload["order_id"]}
        )


def register():
    """Suscribe notifications al evento 'OrdenCreada'."""
    event_bus.subscribe("OrdenCreada", handle_orden_creada)
