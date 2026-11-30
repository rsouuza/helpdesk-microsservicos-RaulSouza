from starlette.responses import JSONResponse

from comum.config import TAMANHO_MAXIMO_REQUISICAO

CSP_TELA = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
    "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
)
CSP_DOCS = (
    "default-src 'self'; script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; img-src 'self' data: https://fastapi.tiangolo.com; "
    "frame-ancestors 'none'; base-uri 'none'"
)


class CabecalhosDeSeguranca:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        cabecalhos = dict(scope["headers"])
        tamanho = cabecalhos.get(b"content-length", b"0")
        if not tamanho.isdigit() or int(tamanho) > TAMANHO_MAXIMO_REQUISICAO:
            return await JSONResponse({"detail": "Requisição grande demais."}, status_code=413)(scope, receive, send)
        corpo = bytearray()
        while True:
            mensagem = await receive()
            if mensagem["type"] == "http.disconnect":
                return
            corpo.extend(mensagem.get("body", b""))
            if len(corpo) > TAMANHO_MAXIMO_REQUISICAO:
                return await JSONResponse({"detail": "Requisição grande demais."}, status_code=413)(scope, receive, send)
            if not mensagem.get("more_body", False):
                break

        entregue = False

        async def receber():
            nonlocal entregue
            if not entregue:
                entregue = True
                return {"type": "http.request", "body": bytes(corpo), "more_body": False}
            return await receive()

        async def responder(mensagem):
            if mensagem["type"] == "http.response.start":
                headers = dict(mensagem.get("headers", []))
                docs = scope["path"] in ("/docs", "/redoc", "/openapi.json")
                headers.update({
                    b"content-security-policy": (CSP_DOCS if docs else CSP_TELA).encode(),
                    b"x-content-type-options": b"nosniff", b"x-frame-options": b"DENY",
                    b"referrer-policy": b"no-referrer",
                    b"permissions-policy": b"camera=(), microphone=(), geolocation=()",
                    b"cross-origin-opener-policy": b"same-origin",
                })
                if b"authorization" in cabecalhos or scope["path"] == "/auth/login":
                    headers[b"cache-control"] = b"no-store"
                mensagem["headers"] = list(headers.items())
            await send(mensagem)

        await self.app(scope, receber, responder)
