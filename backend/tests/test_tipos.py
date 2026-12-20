from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import text
from sqlalchemy.dialects import postgresql, sqlite

from app.modelos import Cotacao
from app.modelos.enums import Moeda
from app.tipos import DataHoraUTC, DecimalExato, tipo_dinheiro


@pytest.mark.parametrize("valor", ["0.1", "12345678901234.1234567891", "-0.0000000001", "0"])
def test_decimal_ida_e_volta_sem_perda(sessao, valor):
    sessao.add(Cotacao(ticker="X", preco=Decimal(valor), moeda=Moeda.USD))
    sessao.commit()
    sessao.expire_all()
    assert sessao.get(Cotacao, "X").preco == Decimal(valor)
    assert sessao.scalar(text("SELECT typeof(preco) FROM cotacoes")) == "text"


@pytest.mark.parametrize("dialeto", [sqlite.dialect(), postgresql.dialect()])
def test_arredonda_meio_centavo_para_cima(dialeto):
    assert Decimal(tipo_dinheiro().process_bind_param(Decimal("1.005"), dialeto)) == Decimal("1.01")


@pytest.mark.parametrize("valor", [0.1, True, "1"])
def test_recusa_o_que_nao_e_decimal(valor):
    with pytest.raises(TypeError):
        tipo_dinheiro().process_bind_param(valor, sqlite.dialect())


@pytest.mark.parametrize("valor", ["NaN", "Infinity", "1000"])
def test_recusa_valor_invalido_ou_grande_demais(valor):
    with pytest.raises(ValueError):
        DecimalExato(5, 2).process_bind_param(Decimal(valor), sqlite.dialect())


def test_data_hora_em_utc():
    tipo, dialeto = DataHoraUTC(), sqlite.dialect()
    brasilia = datetime(2026, 1, 1, 22, tzinfo=timezone(timedelta(hours=-3)))
    assert tipo.process_bind_param(brasilia, dialeto) == datetime(2026, 1, 2, 1, tzinfo=UTC)
    assert tipo.process_result_value(datetime(2026, 1, 2, 1), dialeto) == brasilia
    with pytest.raises(ValueError):
        tipo.process_bind_param(datetime(2026, 1, 1), dialeto)
