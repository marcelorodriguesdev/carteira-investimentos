import socket

import pytest
from pytest_socket import SocketBlockedError

from scripts.seed import semear_categorias


def test_rede_bloqueada_nos_testes():
    with pytest.raises(SocketBlockedError):
        socket.socket(socket.AF_INET)


def test_lista_categorias_com_decimal_em_texto(cliente, sessao):
    semear_categorias(sessao)
    sessao.commit()
    corpo = cliente.get("/api/categorias").json()
    assert [(c["slug"], c["meta_percentual"]) for c in corpo] == [
        ("stocks", "35.00"), ("renda-fixa-br", "60.00"), ("cripto", "5.00"), ("acoes-brasileiras", "0.00"),
    ]


def test_serve_o_front(cliente):
    assert "front" in cliente.get("/").text
    assert "front" in cliente.get("/metas").text
    assert "immutable" in cliente.get("/assets/a.js").headers["cache-control"]
    assert cliente.get("/assets/antigo.js").status_code == 404


def test_rota_de_api_inexistente_nao_devolve_o_front(cliente):
    assert cliente.get("/api/nada").status_code == 404


def test_nao_serve_arquivos_fora_do_build(cliente):
    resposta = cliente.get("/..%2fteste.db")
    assert "SQLite" not in resposta.text


def test_recusa_host_desconhecido(cliente):
    assert cliente.get("/api/saude", headers={"host": "malicioso.com"}).status_code == 400
