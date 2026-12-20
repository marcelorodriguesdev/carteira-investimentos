import mimetypes
from contextlib import asynccontextmanager

import uvicorn
from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app import tarefa
from app.autenticacao import exigir_usuario
from app.config import Config, obter_config
from app.erros import registrar_tratadores
from app.rotas import aportes, ativos, carteira, categorias, tags


mimetypes.add_type("application/manifest+json", ".webmanifest")


def criar_app(config: Config | None = None) -> FastAPI:
    config = config or obter_config()

    @asynccontextmanager
    async def ciclo_de_vida(_: FastAPI):
        parar = tarefa.iniciar() if config.registro_diario else None
        yield
        if parar:
            parar.set()

    # As páginas /docs do FastAPI carregam scripts de CDN; ficam desligadas.
    app = FastAPI(title="Carteira", docs_url=None, redoc_url=None, openapi_url="/api/openapi.json", lifespan=ciclo_de_vida)
    # Impede que um site externo alcance o app local por DNS rebinding.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=config.lista_hosts)

    registrar_tratadores(app)

    api = APIRouter(prefix="/api", dependencies=[Depends(exigir_usuario)])
    for modulo in (categorias, ativos, carteira, tags, aportes):
        api.include_router(modulo.rotas)

    @api.get("/saude")
    def saude():
        return {"status": "ok"}

    app.include_router(api)

    front = config.pasta_front.resolve()

    @app.get("/{caminho:path}", include_in_schema=False)
    def servir_front(caminho: str):
        if caminho == "api" or caminho.startswith("api/"):
            raise HTTPException(404, "Rota não encontrada")
        arquivo = (front / caminho).resolve()
        if arquivo.is_relative_to(front) and arquivo.is_file():
            # Arquivos em assets/ têm hash no nome e podem ficar em cache.
            cache = "public, max-age=31536000, immutable" if caminho.startswith("assets/") else "no-cache"
            return FileResponse(arquivo, headers={"Cache-Control": cache})
        if caminho.startswith("assets/"):
            raise HTTPException(404, "Arquivo não encontrado")
        if not (front / "index.html").is_file():
            raise HTTPException(503, "Interface não compilada. Rode ./run.py")
        return FileResponse(front / "index.html", headers={"Cache-Control": "no-cache"})

    return app


if __name__ == "__main__":
    config = obter_config()
    uvicorn.run(criar_app(config), host=config.host, port=config.porta)
