"""Mantém o registro diário do patrimônio enquanto o servidor está ligado."""

import logging
from threading import Event, Thread

from app.db import fabrica_sessoes
from app.mercado import obter_provedor
from app.servicos import cotacoes

log = logging.getLogger(__name__)

# De hora em hora, o último registro do dia fica perto do fechamento.
INTERVALO = 60 * 60
ESPERA_INICIAL = 2 * 60


def _executar() -> None:
    try:
        with fabrica_sessoes()() as sessao:
            cotacoes.atualizar(sessao, obter_provedor(), forcar=False)
    except Exception:
        log.exception("Falha no registro periódico; nova tentativa no próximo ciclo")


def iniciar() -> Event:
    """Devolve o evento que encerra a tarefa."""
    parar = Event()

    def ciclo() -> None:
        espera = ESPERA_INICIAL
        while not parar.wait(espera):
            _executar()
            espera = INTERVALO

    Thread(target=ciclo, name="registro-diario", daemon=True).start()
    return parar
