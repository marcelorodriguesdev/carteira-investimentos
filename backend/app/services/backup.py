"""Full database copy in JSON, readable and independent of SQLite or Postgres."""

import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import Connection, Date, Engine, func, select, text

from app.db import Base
from app.errors import DomainError
from app.types import UTCDateTime, ExactDecimal, now

FORMAT = 1
TABLES_WITH_DATA = ("assets", "contributions", "snapshots")


def _schema_version(connection: Connection) -> str | None:
    return connection.execute(text("SELECT version_num FROM alembic_version")).scalar()


def _to_json(value):
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value


def export(engine: Engine) -> dict:
    with engine.connect() as connection:
        return {
            "formato": FORMAT,
            "esquema": _schema_version(connection),
            "exportado_em": now().isoformat(),
            "tables": {
                table.name: [
                    {coluna: _to_json(value) for coluna, value in row._mapping.items()}
                    for row in connection.execute(select(table).order_by(*table.primary_key.columns))
                ]
                for table in Base.metadata.sorted_tables
            },
        }


def _from_json(table, row: dict) -> dict:
    converted = {}
    for name, value in row.items():
        kind = table.columns[name].type
        if value is not None and isinstance(kind, ExactDecimal):
            value = Decimal(value)
        elif value is not None and isinstance(kind, UTCDateTime):
            value = datetime.fromisoformat(value)
        elif value is not None and isinstance(kind, Date):
            value = date.fromisoformat(value)
        converted[name] = value
    return converted


def restore(engine: Engine, data: dict, replace_data: bool = False) -> None:
    """All or nothing. Without `replace_data`, only accepts a database without assets, contributions or history."""
    if data.get("formato") != FORMAT:
        raise DomainError("Arquivo de backup em formato desconhecido")
    tables = Base.metadata.sorted_tables
    if set(data["tables"]) - {t.name for t in tables}:
        raise DomainError("O backup tem tabelas que este app não conhece. Atualize o app antes")
    with engine.begin() as connection:
        if data["esquema"] != _schema_version(connection):
            raise DomainError(
                "O backup é de outra versão do banco. Restaure com a versão do app que o criou, "
                "ou rode as migrações nas duas pontas"
            )
        occupied = [
            t.name for t in tables
            if t.name in TABLES_WITH_DATA and connection.scalar(select(func.count()).select_from(t))
        ]
        if occupied and not replace_data:
            raise DomainError("O banco já tem dados. Use --replace para apagar tudo e restaurar")
        for table in reversed(tables):
            connection.execute(table.delete())
        for table in tables:
            rows = [_from_json(table, l) for l in data["tables"].get(table.name, [])]
            if rows:
                connection.execute(table.insert(), rows)
        if connection.dialect.name == "postgresql":
            # The ids came from the file: the sequence must continue after them.
            for table in tables:
                key = list(table.primary_key.columns)
                if len(key) == 1 and key[0].autoincrement is not False and key[0].type.python_type is int:
                    connection.execute(
                        text(
                            f"SELECT setval(pg_get_serial_sequence('{table.name}', '{key[0].name}'), "
                            f"COALESCE(MAX({key[0].name}), 0) + 1, false) FROM {table.name}"
                        )
                    )


def save_to_file(engine: Engine, folder: Path, keep: int = 30) -> Path:
    """Saves `carteira-YYYYMMDD-HHMMSS.json` and deletes the oldest beyond `keep`."""
    folder.mkdir(parents=True, exist_ok=True)
    destination = folder / f"carteira-{now():%Y%m%d-%H%M%S}.json"
    temporary = destination.with_suffix(".tmp")
    temporary.write_text(json.dumps(export(engine), ensure_ascii=False, indent=1))
    temporary.replace(destination)  # never leaves a half-written backup under a finished name
    for old in sorted(folder.glob("carteira-*.json"))[:-keep]:
        old.unlink()
    return destination


def last(folder: Path) -> Path | None:
    return max(folder.glob("carteira-*.json"), default=None)
