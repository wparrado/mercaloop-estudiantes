# Mercaloop — Monolito de Diagnóstico

API de marketplace construida como monolito clásico: un único proceso,
una única base de datos en memoria, un único artefacto de despliegue.
Módulos: `catalog`, `orders`, `payments`, `notifications`.

## 🚀 Levantar TODA la solución con un solo comando (Docker)

Un único comando levanta **back y front completos** (monolito + catalog-service
+ gateway + frontend estático), igual en local que en Codespaces:

```bash
docker compose up --build
```

Esto arranca los cuatro servicios dentro de un mismo contenedor (ver
`docker/start-all.sh`) y los publica en estos puertos del host:

| Puerto | Servicio | Prueba rápida |
|---|---|---|
| `8000` | Monolito (viejo) | `http://localhost:8000/docs` |
| `8001` | Catalog Service (Sesión 3) | `http://localhost:8001/catalog/products` |
| `9000` | Gateway (Strangler Fig backend) | `http://localhost:9000/catalog/products/PROD-001` |
| `8080` | Frontend estático (Sesión 4) | `http://localhost:8080/frontend-shell/index.html` |

> **Codespaces:** el devcontainer trae Docker (feature *docker-in-docker*), así
> que el mismo `docker compose up --build` funciona dentro del Codespace. Abre la
> pestaña **Ports** para entrar a cada puerto. Para detener todo: `Ctrl-C` (o
> `docker compose down`).

---

## Arranque rápido manual (un solo módulo, sin Docker)

Si solo quieres el monolito y trabajar con recarga en caliente:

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

La forma recomendada es levantar todo con Docker (incluye el frontend en el
puerto 8080):

```bash
docker compose up --build
```

Si prefieres servir solo el frontend a mano (sin Docker), desde la raíz del repo:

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

---

## Sesión 5: Comunicación asíncrona basada en eventos

Hasta ahora, cuando `orders` creaba un pedido, llamaba a `notifications`
**directamente y esperaba** a que terminara (acoplamiento temporal). Si el
envío del correo era lento, el cliente esperaba igual de lento.

Ahora `orders` ya no llama a `notifications`. Al crear un pedido solo escribe
la intención en la **outbox** (`app/outbox.py`); un *relay* de fondo publica el
evento `OrdenCreada` en un **bus de eventos en memoria** (`app/event_bus.py`),
y `notifications` reacciona a ese evento de forma asíncrona.

> Mira `app/orders/service.py`: el comentario del paso 6 conserva **cómo era la
> línea antes** (la llamada síncrona directa) para que compares el antes/después.

### Arrancar el monolito

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

### Prueba A — Pedido normal (baseline)

El pedido responde en milisegundos y la notificación aparece poco después,
publicada por el relay + bus (no por la llamada directa).

```bash
# Crear pedido (fíjate en time_total: milisegundos)
curl -s -w "\n[HTTP %{http_code}] time_total=%{time_total}s\n" \
  -X POST http://localhost:8000/orders \
  -H "Content-Type: application/json" \
  -d '{"sku": "PROD-001", "quantity": 2, "customer_email": "normal@correo.com"}'

# Justo después: el log aún puede estar vacío…
curl -s http://localhost:8000/admin/notifications-log

# …espera ~1s y vuelve a consultar: ya aparece el mensaje
sleep 1
curl -s http://localhost:8000/admin/notifications-log
```

### Prueba B — Desacople temporal (consumidor lento)

Activamos un envío lento (5 s). La clave: **el pedido sigue respondiendo en
milisegundos** porque el productor no espera al consumidor. La notificación
aparece 5–6 s más tarde.

```bash
# 1) Activar notificaciones lentas (Sesión 5)
curl -s -X POST "http://localhost:8000/admin/simulate-slow-notifications?enabled=true"

# 2) Crear pedido: time_total sigue en milisegundos, no en 5s
curl -s -w "\n[HTTP %{http_code}] time_total=%{time_total}s\n" \
  -X POST http://localhost:8000/orders \
  -H "Content-Type: application/json" \
  -d '{"sku": "PROD-002", "quantity": 1, "customer_email": "lento@correo.com"}'

# 3) Inmediatamente: el nuevo mensaje AÚN NO está en el log
curl -s http://localhost:8000/admin/notifications-log

# 4) Espera ~6s: ahora sí aparece
sleep 6
curl -s http://localhost:8000/admin/notifications-log

# 5) Apagar la simulación
curl -s -X POST "http://localhost:8000/admin/simulate-slow-notifications?enabled=false"
```

**Pregunta guía:** ¿Qué habría pasado con el tiempo de respuesta del cliente si
`orders` siguiera llamando a `notifications` de forma síncrona y directa?

---

## Sesión 6: Outbox + Saga Coreografiada con compensación

Dos garantías nuevas sobre el mismo mecanismo de eventos:

- **Transactional Outbox** (`app/outbox.py`): el evento `OrdenCreada` se escribe
  en la misma operación que persiste el pedido. Si el bróker está caído, el
  evento espera en estado `pending` y **no se pierde**; el relay lo publica solo
  cuando el bróker vuelve.
- **Saga coreografiada con compensación**: si la notificación falla de forma
  irrecuperable, `notifications` publica `NotificacionFallida`; `orders` reacciona
  marcando el pedido como `requiere_revision_manual`. No hay orquestador central:
  cada servicio reacciona a eventos y emite otros eventos.

### Prueba C — La outbox sobrevive a un bróker caído

```bash
# 1) Simular bróker caído
curl -s -X POST "http://localhost:8000/admin/broker-down?enabled=true"

# 2) Crear pedido: responde OK igual (el pedido se persiste)
curl -s -X POST http://localhost:8000/orders \
  -H "Content-Type: application/json" \
  -d '{"sku": "PROD-003", "quantity": 1, "customer_email": "broker@correo.com"}'

# 3) El evento queda "pending" en la outbox…
sleep 1
curl -s http://localhost:8000/admin/outbox

# 4) …y el log de notificaciones NO tiene a broker@correo.com
curl -s http://localhost:8000/admin/notifications-log

# 5) Reactivar el bróker (sin ninguna otra llamada manual)
curl -s -X POST "http://localhost:8000/admin/broker-down?enabled=false"

# 6) El relay drena solo: el evento pasa a "sent"…
sleep 1
curl -s http://localhost:8000/admin/outbox

# 7) …y ahora sí aparece la notificación
curl -s http://localhost:8000/admin/notifications-log
```

### Prueba D — Saga con compensación

```bash
# 1) Simular fallo irrecuperable de la notificación
curl -s -X POST "http://localhost:8000/admin/simulate-notification-failure?enabled=true"

# 2) Crear pedido (guarda el order_id que devuelve, p. ej. ORD-0004)
curl -s -X POST http://localhost:8000/orders \
  -H "Content-Type: application/json" \
  -d '{"sku": "PROD-004", "quantity": 1, "customer_email": "falla@correo.com"}'

# 3) Espera ~1.5s a que se dispare la compensación por evento
sleep 2

# 4) El pedido terminó en "requiere_revision_manual" (ajusta el ID)
curl -s http://localhost:8000/orders/ORD-0004

# 5) Apagar la simulación
curl -s -X POST "http://localhost:8000/admin/simulate-notification-failure?enabled=false"
```

### Endpoints de administración (perillas de la dinámica)

| Método y ruta | Efecto |
|---|---|
| `POST /admin/simulate-slow-notifications?enabled=true\|false` | Envío lento de 5 s (Sesión 5) |
| `POST /admin/simulate-notification-failure?enabled=true\|false` | Fallo irrecuperable del envío (Sesión 6) |
| `POST /admin/broker-down?enabled=true\|false` | Simula bróker caído; devuelve `pending_count` |
| `GET /admin/outbox` | Muestra la tabla outbox completa |
| `GET /admin/notifications-log` | Muestra las notificaciones "enviadas" |

### Pregunta de cierre

En la **Sesión 3** encontraron una inconsistencia de inventario: al crear un
pedido, el stock que reporta `catalog-service` (puerto 8001) y el que reporta el
monolito viejo (puerto 8000) **dejan de coincidir**, porque el descuento de stock
ocurre en un servicio pero no se propaga al otro.

Sin escribir código todavía, **describan** cómo usarían el patrón **Outbox +
evento** que acaban de practicar para resolver esa inconsistencia:

- ¿Qué evento publicaría el servicio que confirma el pedido, y en qué momento
  respecto a la persistencia? (Pista: `write()` dentro de la misma transacción.)
- ¿Quién sería el *consumidor* de ese evento y qué haría al recibirlo para que
  ambos lados converjan al mismo stock?
- Si el `catalog-service` estuviera caído justo cuando se confirma el pedido,
  ¿por qué el evento **no se perdería**, y cómo se recuperaría la consistencia
  cuando vuelva? (consistencia eventual)
- ¿Necesitarían una **compensación** al estilo de la Prueba D? ¿En qué caso?
