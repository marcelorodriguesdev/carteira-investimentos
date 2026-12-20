"""Creates or restores JSON backups.

  uv run python -m scripts.backup                   # saves to data/backups/
  uv run python -m scripts.backup --daily           # only if the last one is over a day old
  uv run python -m scripts.backup --restore FILE    # into an empty database
  uv run python -m scripts.backup --restore FILE --replace
"""

import argparse
import json
import sys
import time
from pathlib import Path

from app.config import ROOT
from app.db import session_factory
from app.errors import DomainError
from app.services import backup

FOLDER = ROOT / "data" / "backups"


def main() -> None:
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("--restore", type=Path, metavar="FILE")
    options.add_argument("--replace", dest="replace_data", action="store_true", help="erases the current data before restoring")
    options.add_argument("--daily", action="store_true")
    args = options.parse_args()
    engine = session_factory().kw["bind"]

    try:
        if args.restore:
            if args.replace_data:
                # One last picture of what is about to be erased, just in case.
                print(f"Cópia dos dados atuais: {backup.save_to_file(engine, FOLDER)}")
            backup.restore(engine, json.loads(args.restore.read_text()), args.replace_data)
            print("Backup restaurado.")
            return
        last = backup.last(FOLDER)
        if args.daily and last and time.time() - last.stat().st_mtime < 24 * 3600:
            return
        print(f"Backup salvo em {backup.save_to_file(engine, FOLDER)}")
    except DomainError as error:
        sys.exit(error.message)


if __name__ == "__main__":
    main()
