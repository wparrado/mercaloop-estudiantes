# app/admin/router.py
#
# Panel de control para las dinámicas de clase (Sesiones 5 y 6).
# Estos endpoints NO son parte del negocio: son las "perillas" que el
# facilitador acciona en vivo para provocar los escenarios (consumidor
# lento, bróker caído, fallo de notificación) y para inspeccionar el
# estado interno (outbox, log de notificaciones).

from fastapi import APIRouter

from app import outbox
from app.notifications import service as notifications_service
from app.shared_state import NOTIFICATIONS_LOG

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/simulate-slow-notifications")
def simulate_slow_notifications(enabled: bool = True):
    """Sesión 5: enciende/apaga el envío lento (5s) de notificaciones."""
    notifications_service.SIMULATE_SLOW = enabled
    return {"SIMULATE_SLOW": notifications_service.SIMULATE_SLOW}


@router.post("/simulate-notification-failure")
def simulate_notification_failure(enabled: bool = True):
    """Sesión 6: enciende/apaga el fallo irrecuperable de notificaciones."""
    notifications_service.SIMULATE_FAILURE = enabled
    return {"SIMULATE_FAILURE": notifications_service.SIMULATE_FAILURE}


@router.post("/broker-down")
def broker_down(enabled: bool = True):
    """Sesión 6: simula que el bróker está caído (o lo reactiva)."""
    outbox.BROKER_DOWN = enabled
    return {
        "BROKER_DOWN": outbox.BROKER_DOWN,
        "pending_count": outbox.pending_count(),
    }


@router.get("/outbox")
def get_outbox():
    """Devuelve la tabla outbox completa para inspección."""
    return outbox.OUTBOX


@router.get("/notifications-log")
def get_notifications_log():
    """Devuelve el log de notificaciones 'enviadas'."""
    return NOTIFICATIONS_LOG
