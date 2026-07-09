# gateway/main.py
#
# Punto único de entrada. El cliente solo habla con el gateway y nunca
# se entera de que "por debajo" el catálogo ya vive en un servicio
# aparte mientras orders/payments/notifications siguen en el monolito
# viejo. Esto ES el patrón Strangler Fig hecho código: interceptar
# tráfico y desviarlo gradualmente sin apagar nada.

from fastapi import FastAPI, Request, Response
import httpx

app = FastAPI(title="Mercaloop Gateway")

CATALOG_SERVICE_URL = "http://localhost:8001"
MONOLITH_URL = "http://localhost:8000"


def resolve_target(path: str) -> str:
    if path.startswith("catalog"):
        return CATALOG_SERVICE_URL
    return MONOLITH_URL


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def route(path: str, request: Request):
    target = resolve_target(path)
    url = f"{target}/{path}"

    async with httpx.AsyncClient() as client:
        upstream_response = await client.request(
            method=request.method,
            url=url,
            content=await request.body(),
            headers={
                k: v for k, v in request.headers.items()
                if k.lower() not in ("host", "content-length")
            },
            params=request.query_params,
        )

    return Response(
        content=upstream_response.content,
        status_code=upstream_response.status_code,
        headers={
            k: v for k, v in upstream_response.headers.items()
            if k.lower() not in ("content-length", "transfer-encoding")
        },
    )


@app.get("/health")
def health():
    return {"status": "ok", "service": "gateway"}
