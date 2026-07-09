# Mercaloop — Monolito de Diagnóstico

API de marketplace construida como monolito clásico: un único proceso,
una única base de datos en memoria, un único artefacto de despliegue.
Módulos: `catalog`, `orders`, `payments`, `notifications`.

## Arranque rápido (ya viene listo en Codespaces)

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Abre la pestaña **Ports** y entra al puerto `8000`. Documentación interactiva en `/docs`.

Pedidos de prueba:

```bash
curl -X POST http://localhost:8000/orders \
  -H "Content-Type: application/json" \
  -d '{"sku": "PROD-001", "quantity": 2, "customer_email": "test@correo.com"}'
```

---

## Dinámica: La Autopsia del Código

Trabajan en equipo como "médicos forenses de software". Su objetivo NO es
arreglar nada todavía — solo diagnosticar.

### Instrucciones

1. Exploren el código en `app/`. Prueben la API desde `/docs` o con `curl`.
2. Para cada síntoma que encuentren, complétenlo en la matriz de abajo.
3. Preguntas guía (no son las únicas a buscar):
   - ¿Dónde falla el límite lógico entre módulos? ¿Algún módulo conoce
     detalles internos de otro que no debería?
   - ¿Alguna función/clase concentra demasiadas responsabilidades?
   - Si tuvieran que cambiar una sola línea de texto sin relación con
     la lógica de negocio, ¿qué tendrían que reconstruir y redesplegar?
   - Prueben crear el mismo pedido dos veces seguidas rápidamente.
     ¿El stock se descuenta como esperan?

### Entregable: Matriz de impactos

| Componente | Síntoma detectado | Tipo de acoplamiento | Lead Time estimado (cambio mínimo) | Riesgo de fallo total |
|---|---|---|---|---|
| | | | | |
| | | | | |
| | | | | |

---

## Bloque 2: De la autopsia a la cirugía

Elijan **un solo síntoma** de su matriz. Háganle el cambio mínimo necesario
para corregirlo. Luego desplieguen el monolito completo:

```bash
docker compose up --build
```

Midan cuánto tarda ese ciclo completo (build + deploy) para un cambio que,
en teoría, era pequeño. Comparen contra el Lead Time que estimaron en la
matriz.

---

## Sesión 3: Strangler Fig — extrayendo Catálogo del monolito

Este repo ahora incluye dos carpetas nuevas:

- `catalog-service/` — el módulo `catalog/` extraído como servicio independiente.
- `gateway/` — un proxy que decide si cada petición va al monolito viejo o al catalog-service nuevo.

### Arrancar los 3 procesos (usa 3 terminales en tu Codespace)

**Terminal 1 — monolito viejo:**
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 — catalog-service nuevo:**
```bash
cd catalog-service
uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
```

**Terminal 3 — gateway:**
```bash
cd gateway
uvicorn main:app --reload --host 0.0.0.0 --port 9000
```

Prueba todo a través del gateway (puerto 9000, no 8000 ni 8001 directamente):

```bash
curl http://localhost:9000/catalog/products/PROD-001
curl -X POST http://localhost:9000/orders \
  -H "Content-Type: application/json" \
  -d '{"sku": "PROD-001", "quantity": 2, "customer_email": "test@correo.com"}'
curl http://localhost:9000/catalog/products/PROD-001
```

### Lo que deben observar
Comparen el stock de `PROD-001` **antes y después** de crear el pedido, visto
desde dos lugares distintos:
- A través del gateway → catalog-service (puerto 9000 o 8001 directo)
- Directo del monolito viejo (puerto 8000)

¿Coinciden? ¿Por qué no? Relacionen esto con el síntoma que ya diagnosticaron
en la Sesión 1 (acoplamiento oculto entre `payments` y `catalog`), y con la
tabla de "Resolución de Retos Críticos" de hoy — ¿qué patrón resolvería esta
inconsistencia de datos entre dos servicios?

---

## Sesión 4: Strangler Fig del Frontend — fragmentando la UI

Este repo ahora también incluye:

- `frontend-monolith/` — la SPA vieja: Catálogo, Carrito y Perfil en un solo `app.js`, compartiendo el mismo estado en memoria.
- `frontend-shell/` — el host nuevo: Carrito y Perfil quedaron como código "legacy" (`legacy.js`), y Catálogo se carga en runtime desde otro lugar.
- `catalog-remote/` — el micro-frontend de Catálogo, extraído, independiente, que solo se comunica por eventos del DOM.

### Arrancar

En Codespaces el servidor estático (puerto 8080) ya arranca solo al crear/abrir
el Codespace. Si necesitas reiniciarlo o estás en local, corre:

```bash
python3 -m http.server 8080
```

Abre en el navegador (usa la pestaña **Ports** de Codespaces):
- `http://localhost:8080/frontend-monolith/index.html` — la versión vieja completa
- `http://localhost:8080/frontend-shell/index.html` — la versión ya fragmentada

### Lo que deben hacer
1. Abran `frontend-monolith/index.html` y agreguen un producto al carrito. Miren `app.js`: noten que `addToCart()` (Catálogo) llama directo a `renderCart()` (Carrito) — mismo archivo, mismo estado, cero frontera.
2. Abran `frontend-shell/index.html` y hagan lo mismo. Abran las DevTools (`F12`) → pestaña Console, y observen el mensaje `catalog-remote: montado de forma independiente`.
3. En `legacy.js`, busquen el único punto de contacto entre Catálogo y Carrito: un `addEventListener("catalog:add-to-cart", ...)`. Ese es el equivalente, en la UI, del `gateway` que armaron para el backend en la Sesión 3.
4. Reto: agreguen un cuarto producto **solo** en `catalog-remote.js`, sin tocar `legacy.js` ni `frontend-monolith/`. Confirmen que aparece en el shell sin haber cambiado una sola línea del código "viejo".
