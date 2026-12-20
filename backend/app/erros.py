from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class ErroDominio(Exception):
    """Regra de negócio violada. A mensagem aparece para o usuário."""

    def __init__(self, mensagem: str, status: int = 422):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.status = status


def nao_encontrado(oque: str) -> ErroDominio:
    return ErroDominio(f"{oque}: registro não encontrado", 404)


def registrar_tratadores(app: FastAPI) -> None:
    @app.exception_handler(ErroDominio)
    def dominio(_: Request, erro: ErroDominio):
        return JSONResponse({"detail": erro.mensagem}, erro.status)

    @app.exception_handler(RequestValidationError)
    def validacao(_: Request, erro: RequestValidationError):
        """Resume em português a resposta do Pydantic, que vem em inglês."""
        primeiro = erro.errors()[0]
        proprio = primeiro.get("ctx", {}).get("error")
        if isinstance(proprio, ValueError):
            mensagem = str(proprio)
        else:
            campos = [str(p) for p in primeiro["loc"] if p != "body"]
            mensagem = f"Valor inválido em: {'.'.join(campos) or 'dados enviados'}"
        return JSONResponse({"detail": mensagem}, 422)
