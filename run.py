#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# ///
"""Sobe o app inteiro: dependências, build do front, migrações, categorias e servidor."""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
BACKEND = RAIZ / "backend"
FRONTEND = RAIZ / "frontend"


def rodar(*comando: str, em: Path) -> None:
    ambiente = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    subprocess.run(comando, cwd=em, check=True, env=ambiente)


def mais_recente(*caminhos: Path) -> float:
    arquivos = [a for c in caminhos for a in (c.rglob("*") if c.is_dir() else [c]) if a.is_file()]
    return max((a.stat().st_mtime for a in arquivos), default=0)


def preparar_front() -> None:
    trava = FRONTEND / "package-lock.json"
    instalado = FRONTEND / "node_modules" / ".package-lock.json"
    if not instalado.exists() or instalado.stat().st_mtime < trava.stat().st_mtime:
        rodar("npm", "ci", em=FRONTEND)
    indice = FRONTEND / "dist" / "index.html"
    fontes = [FRONTEND / n for n in ("src", "public", "index.html", "vite.config.ts", "package-lock.json")]
    if not indice.exists() or indice.stat().st_mtime < mais_recente(*(f for f in fontes if f.exists())):
        rodar("npm", "run", "build", em=FRONTEND)


def main() -> None:
    opcoes = argparse.ArgumentParser(description=__doc__)
    opcoes.add_argument("--exemplos", action="store_true", help="cadastra ativos fictícios")
    args = opcoes.parse_args()

    for programa in ("uv", "npm"):
        if not shutil.which(programa):
            sys.exit(f"Não encontrei '{programa}'. Instale com: brew install uv node")

    preparar_front()
    rodar("uv", "run", "alembic", "upgrade", "head", em=BACKEND)
    rodar("uv", "run", "python", "-m", "scripts.seed", *(["--exemplos"] if args.exemplos else []), em=BACKEND)
    # Uma cópia por dia, guardando as 30 mais recentes em dados/backups/.
    rodar("uv", "run", "python", "-m", "scripts.backup", "--diario", em=BACKEND)
    rodar("uv", "run", "python", "-m", "app.main", em=BACKEND)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except subprocess.CalledProcessError as erro:
        sys.exit(f"Falhou: {' '.join(erro.cmd)}")
