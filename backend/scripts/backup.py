"""Cria ou restaura backups em JSON.

  uv run python -m scripts.backup                      # salva em dados/backups/
  uv run python -m scripts.backup --diario             # só se o último tiver mais de um dia
  uv run python -m scripts.backup --restaurar ARQUIVO  # num banco vazio
  uv run python -m scripts.backup --restaurar ARQUIVO --substituir
"""

import argparse
import json
import sys
import time
from pathlib import Path

from app.config import RAIZ
from app.db import fabrica_sessoes
from app.erros import ErroDominio
from app.servicos import backup

PASTA = RAIZ / "dados" / "backups"


def main() -> None:
    opcoes = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    opcoes.add_argument("--restaurar", type=Path, metavar="ARQUIVO")
    opcoes.add_argument("--substituir", action="store_true", help="apaga os dados atuais antes de restaurar")
    opcoes.add_argument("--diario", action="store_true")
    args = opcoes.parse_args()
    engine = fabrica_sessoes().kw["bind"]

    try:
        if args.restaurar:
            if args.substituir:
                # Um último retrato do que vai ser apagado, por garantia.
                print(f"Cópia dos dados atuais: {backup.salvar_em_arquivo(engine, PASTA)}")
            backup.restaurar(engine, json.loads(args.restaurar.read_text()), args.substituir)
            print("Backup restaurado.")
            return
        ultimo = backup.ultimo(PASTA)
        if args.diario and ultimo and time.time() - ultimo.stat().st_mtime < 24 * 3600:
            return
        print(f"Backup salvo em {backup.salvar_em_arquivo(engine, PASTA)}")
    except ErroDominio as erro:
        sys.exit(erro.mensagem)


if __name__ == "__main__":
    main()
