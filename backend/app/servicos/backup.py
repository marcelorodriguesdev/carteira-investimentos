"""Cópia completa do banco em JSON, legível e independente de SQLite ou Postgres."""

import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from sqlalchemy import Connection, Date, Engine, func, select, text

from app.db import Base
from app.erros import ErroDominio
from app.tipos import DataHoraUTC, DecimalExato, agora

FORMATO = 1
TABELAS_COM_DADOS = ("ativos", "aportes", "snapshots")


def _versao_esquema(conexao: Connection) -> str | None:
    return conexao.execute(text("SELECT version_num FROM alembic_version")).scalar()


def _para_json(valor):
    if isinstance(valor, Decimal):
        return format(valor, "f")
    if isinstance(valor, (datetime, date)):
        return valor.isoformat()
    return valor


def exportar(engine: Engine) -> dict:
    with engine.connect() as conexao:
        return {
            "formato": FORMATO,
            "esquema": _versao_esquema(conexao),
            "exportado_em": agora().isoformat(),
            "tabelas": {
                tabela.name: [
                    {coluna: _para_json(valor) for coluna, valor in linha._mapping.items()}
                    for linha in conexao.execute(select(tabela).order_by(*tabela.primary_key.columns))
                ]
                for tabela in Base.metadata.sorted_tables
            },
        }


def _de_json(tabela, linha: dict) -> dict:
    convertida = {}
    for nome, valor in linha.items():
        tipo = tabela.columns[nome].type
        if valor is not None and isinstance(tipo, DecimalExato):
            valor = Decimal(valor)
        elif valor is not None and isinstance(tipo, DataHoraUTC):
            valor = datetime.fromisoformat(valor)
        elif valor is not None and isinstance(tipo, Date):
            valor = date.fromisoformat(valor)
        convertida[nome] = valor
    return convertida


def restaurar(engine: Engine, dados: dict, substituir: bool = False) -> None:
    """Tudo ou nada. Sem `substituir`, só aceita um banco sem ativos, aportes nem histórico."""
    if dados.get("formato") != FORMATO:
        raise ErroDominio("Arquivo de backup em formato desconhecido")
    tabelas = Base.metadata.sorted_tables
    if set(dados["tabelas"]) - {t.name for t in tabelas}:
        raise ErroDominio("O backup tem tabelas que este app não conhece. Atualize o app antes")
    with engine.begin() as conexao:
        if dados["esquema"] != _versao_esquema(conexao):
            raise ErroDominio(
                "O backup é de outra versão do banco. Restaure com a versão do app que o criou, "
                "ou rode as migrações nas duas pontas"
            )
        ocupado = [
            t.name for t in tabelas
            if t.name in TABELAS_COM_DADOS and conexao.scalar(select(func.count()).select_from(t))
        ]
        if ocupado and not substituir:
            raise ErroDominio("O banco já tem dados. Use --substituir para apagar tudo e restaurar")
        for tabela in reversed(tabelas):
            conexao.execute(tabela.delete())
        for tabela in tabelas:
            linhas = [_de_json(tabela, l) for l in dados["tabelas"].get(tabela.name, [])]
            if linhas:
                conexao.execute(tabela.insert(), linhas)
        if conexao.dialect.name == "postgresql":
            # Ids vieram do arquivo: a sequência precisa continuar depois deles.
            for tabela in tabelas:
                chave = list(tabela.primary_key.columns)
                if len(chave) == 1 and chave[0].autoincrement is not False and chave[0].type.python_type is int:
                    conexao.execute(
                        text(
                            f"SELECT setval(pg_get_serial_sequence('{tabela.name}', '{chave[0].name}'), "
                            f"COALESCE(MAX({chave[0].name}), 0) + 1, false) FROM {tabela.name}"
                        )
                    )


def salvar_em_arquivo(engine: Engine, pasta: Path, manter: int = 30) -> Path:
    """Grava `carteira-AAAAMMDD-HHMMSS.json` e apaga os mais antigos além de `manter`."""
    pasta.mkdir(parents=True, exist_ok=True)
    destino = pasta / f"carteira-{agora():%Y%m%d-%H%M%S}.json"
    temporario = destino.with_suffix(".tmp")
    temporario.write_text(json.dumps(exportar(engine), ensure_ascii=False, indent=1))
    temporario.replace(destino)  # nunca deixa um backup pela metade com nome de pronto
    for antigo in sorted(pasta.glob("carteira-*.json"))[:-manter]:
        antigo.unlink()
    return destino


def ultimo(pasta: Path) -> Path | None:
    return max(pasta.glob("carteira-*.json"), default=None)
