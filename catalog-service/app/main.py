# catalog-service/app/main.py
#
# Este es el módulo `catalog/` del monolito original, extraído como
# servicio independiente (Strangler Fig, Sesión 3).
#
# ⚠️ OJO: este servicio tiene su PROPIA copia del inventario, separada
# de la que sigue viviendo dentro de mercaloop-monolith. Es una
# consecuencia real de haber extraído el módulo sin antes resolver el
# acoplamiento oculto que descubrieron en la Sesión 1 (payments tocando
# CATALOG_INVENTORY directamente dentro del monolito).
#
# Resultado esperado: el stock que ven aquí y el que ve el monolito
# viejo (a través de payments) van a desincronizarse en cuanto se cree
# un pedido. Esa desincronización ES el ejercicio.

from fastapi import FastAPI, HTTPException

app = FastAPI(title="Catalog Service (extraído)")

# Copia independiente del inventario - misma semilla inicial que
# app/shared_state.py del monolito, pero a partir de ahora, otra
# fuente de verdad.
CATALOG_INVENTORY = {
    "PROD-001": {"name": "Teclado Mecánico", "price": 189000, "stock": 12},
    "PROD-002": {"name": "Mouse Ergonómico", "price": 79000, "stock": 30},
    "PROD-003": {"name": "Monitor 27\" 4K", "price": 1250000, "stock": 5},
    "PROD-004": {"name": "Webcam HD", "price": 145000, "stock": 18},
}


@app.get("/catalog/products")
def list_products():
    return [{"sku": sku, **data} for sku, data in CATALOG_INVENTORY.items()]


@app.get("/catalog/products/{sku}")
def get_product(sku: str):
    product = CATALOG_INVENTORY.get(sku)
    if not product:
        raise HTTPException(status_code=404, detail="Producto no encontrado")
    return {"sku": sku, **product}


@app.get("/health")
def health():
    return {"status": "ok", "service": "catalog-service"}
