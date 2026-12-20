from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class DomainError(Exception):
    """A broken business rule. The message is shown to the user."""

    def __init__(self, message: str, status: int = 422):
        super().__init__(message)
        self.message = message
        self.status = status


def not_found(what: str) -> DomainError:
    return DomainError(f"{what}: registro não encontrado", 404)


def register_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    def domain(_: Request, error: DomainError):
        return JSONResponse({"detail": error.message}, error.status)

    @app.exception_handler(RequestValidationError)
    def validation(_: Request, error: RequestValidationError):
        """Summarizes Pydantic's English response in Portuguese for the user."""
        first = error.errors()[0]
        own = first.get("ctx", {}).get("error")
        if isinstance(own, ValueError):
            message = str(own)
        else:
            fields = [str(p) for p in first["loc"] if p != "body"]
            message = f"Valor inválido em: {'.'.join(fields) or 'dados enviados'}"
        return JSONResponse({"detail": message}, 422)
