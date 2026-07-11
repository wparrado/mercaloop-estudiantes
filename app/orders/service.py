# app/orders/service.py
#
# ⚠️ SÍNTOMA A DESCUBRIR (no lo reveles a los estudiantes):
# OrderService.create_order() es una "clase Dios": una sola función
# concentra validación de negocio, acceso a inventario, autorización
# de pago, envío de notificación y logging. No hay una sola
# responsabilidad aislada — están todas cosidas en el mismo método,
# en el mismo proceso, en la misma unidad de despliegue.
#
# Efecto: para tocar CUALQUIER parte del flujo (ej. cambiar la regla
# de negocio de descuentos), hay que entender y potencialmente romper
# TODO lo demás. No hay límites lógicos.

from app.catalog import service as catalog_service
from app.payments import service as payments_service
from app import event_bus, outbox
from app.shared_state import ORDERS, next_order_id


class OrderService:

    def create_order(self, sku: str, quantity: int, customer_email: str) -> dict:
        # 1. Validación de negocio
        product = catalog_service.get_product(sku)
        if product is None:
            raise ValueError("Producto no existe")
        if quantity <= 0:
            raise ValueError("Cantidad inválida")

        # 2. Cálculo de negocio (regla de precio mezclada aquí mismo)
        subtotal = product["price"] * quantity
        discount = 0.05 if quantity >= 5 else 0.0
        total = int(subtotal * (1 - discount))

        order_id = next_order_id()

        # 3. Autorización de pago (llamando a otro módulo, que a su vez
        #    vuelve a tocar inventario -> doble descuento de stock real)
        payment = payments_service.authorize_payment(
            order_id=order_id, sku=sku, quantity=quantity, amount=total
        )
        if payment["status"] != "authorized":
            raise ValueError(f"Pago rechazado: {payment.get('reason')}")

        # 4. Reserva "oficial" de catálogo (que YA fue descontado
        #    indirectamente en payments_service.authorize_payment)
        catalog_service.reserve_stock(sku, quantity)

        # 5. Persistencia + logging, todo en el mismo método
        order_record = {
            "order_id": order_id,
            "sku": sku,
            "quantity": quantity,
            "total": total,
            "customer_email": customer_email,
            "status": "confirmed",
        }
        ORDERS[order_id] = order_record
        print(f"[LOG] Orden creada: {order_record}")

        # 6. Notificación DESACOPLADA vía Outbox (Sesiones 5 y 6).
        #
        #    ANTES (acoplamiento síncrono directo): la creación del pedido
        #    llamaba a notificaciones y ESPERABA a que terminara. Si el
        #    envío era lento o fallaba, arrastraba a create_order:
        #
        #        notifications_service.send_order_confirmation(order_id, customer_email)
        #
        #    AHORA: no publicamos al bus directamente desde la lógica de
        #    negocio. Escribimos la intención en la outbox, dentro de la
        #    misma operación que acaba de persistir el pedido. El relay se
        #    encargará de publicar "OrdenCreada" cuando el bróker esté
        #    disponible. create_order retorna sin esperar a nadie.
        outbox.write(
            "OrdenCreada",
            {"order_id": order_id, "customer_email": customer_email},
        )

        return order_record

    def get_order(self, order_id: str):
        return ORDERS.get(order_id)

    def mark_requiere_revision(self, order_id: str):
        """Marca un pedido como que requiere revisión manual (compensación).

        Es el paso de COMPENSACIÓN de la saga coreografiada (Sesión 6):
        cuando la notificación falla de forma irrecuperable, no revertimos
        el pedido, sino que lo marcamos para intervención humana.

        Idempotente: aplicarlo dos veces no rompe ni loguea error.
        """
        order = ORDERS.get(order_id)
        if order is None:
            return
        if order["status"] == "requiere_revision_manual":
            return
        order["status"] = "requiere_revision_manual"
        print(f"[LOG] Orden {order_id} marcada: requiere_revision_manual")


order_service = OrderService()


def register():
    """Suscribe las reacciones de 'orders' a eventos del bus.

    'NotificacionFallida' -> compensar marcando el pedido para revisión
    manual. Así la lógica de compensación vive en orders y se dispara por
    evento, sin que notifications conozca a orders (coreografía, no
    orquestación).
    """
    event_bus.subscribe(
        "NotificacionFallida",
        lambda payload: order_service.mark_requiere_revision(payload["order_id"]),
    )
