#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# ///
"""Starts the whole app: dependencies, frontend build, migrations, categories and server."""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"


def run(*command: str, in_dir: Path) -> None:
    ambiente = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    subprocess.run(command, cwd=in_dir, check=True, env=ambiente)


def newest_mtime(*paths: Path) -> float:
    files = [a for c in paths for a in (c.rglob("*") if c.is_dir() else [c]) if a.is_file()]
    return max((a.stat().st_mtime for a in files), default=0)


def prepare_frontend() -> None:
    lock = FRONTEND / "package-lock.json"
    instalado = FRONTEND / "node_modules" / ".package-lock.json"
    if not instalado.exists() or instalado.stat().st_mtime < lock.stat().st_mtime:
        run("npm", "ci", in_dir=FRONTEND)
    index_file = FRONTEND / "dist" / "index.html"
    sources = [FRONTEND / n for n in ("src", "public", "index.html", "vite.config.ts", "package-lock.json")]
    if not index_file.exists() or index_file.stat().st_mtime < newest_mtime(*(f for f in sources if f.exists())):
        run("npm", "run", "build", in_dir=FRONTEND)


def main() -> None:
    options = argparse.ArgumentParser(description=__doc__)
    options.add_argument("--examples", action="store_true", help="adds fictitious assets")
    args = options.parse_args()

    for program in ("uv", "npm"):
        if not shutil.which(program):
            sys.exit(f"Não encontrei '{program}'. Instale com: brew install uv node")

    prepare_frontend()
    run("uv", "run", "alembic", "upgrade", "head", in_dir=BACKEND)
    run("uv", "run", "python", "-m", "scripts.seed", *(["--examples"] if args.examples else []), in_dir=BACKEND)
    # One copy per day, keeping the 30 most recent in data/backups/.
    run("uv", "run", "python", "-m", "scripts.backup", "--daily", in_dir=BACKEND)
    run("uv", "run", "python", "-m", "app.main", in_dir=BACKEND)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
    except subprocess.CalledProcessError as error:
        sys.exit(f"Falhou: {' '.join(error.cmd)}")
