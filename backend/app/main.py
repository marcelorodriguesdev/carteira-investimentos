import mimetypes
from contextlib import asynccontextmanager

import uvicorn
from fastapi import APIRouter, Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app import scheduler
from app.auth import require_user
from app.config import Config, get_config
from app.errors import register_handlers
from app.routes import contributions, assets, portfolio, categories, tags


mimetypes.add_type("application/manifest+json", ".webmanifest")


def create_app(config: Config | None = None) -> FastAPI:
    config = config or get_config()

    @asynccontextmanager
    async def lifespan_handler(_: FastAPI):
        stop = scheduler.start() if config.daily_snapshot else None
        yield
        if stop:
            stop.set()

    # FastAPI's /docs pages load scripts from a CDN; they stay off.
    app = FastAPI(title="Carteira", docs_url=None, redoc_url=None, openapi_url="/api/openapi.json", lifespan=lifespan_handler)
    # Keeps an external site from reaching the local app through DNS rebinding.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=config.host_list)

    register_handlers(app)

    api = APIRouter(prefix="/api", dependencies=[Depends(require_user)])
    for module in (categories, assets, portfolio, tags, contributions):
        api.include_router(module.routes)

    @api.get("/health")
    def health():
        return {"status": "ok"}

    app.include_router(api)

    frontend = config.frontend_dir.resolve()

    @app.get("/{path:path}", include_in_schema=False)
    def serve_frontend(path: str):
        if path == "api" or path.startswith("api/"):
            raise HTTPException(404, "Rota não encontrada")
        file = (frontend / path).resolve()
        if file.is_relative_to(frontend) and file.is_file():
            # Files in assets/ have a hash in their name and can be cached.
            cache = "public, max-age=31536000, immutable" if path.startswith("assets/") else "no-cache"
            return FileResponse(file, headers={"Cache-Control": cache})
        if path.startswith("assets/"):
            raise HTTPException(404, "Arquivo não encontrado")
        if not (frontend / "index.html").is_file():
            raise HTTPException(503, "Interface não compilada. Rode ./run.py")
        return FileResponse(frontend / "index.html", headers={"Cache-Control": "no-cache"})

    return app


if __name__ == "__main__":
    config = get_config()
    uvicorn.run(create_app(config), host=config.host, port=config.port)
