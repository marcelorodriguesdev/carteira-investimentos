from sqlalchemy.orm import Session

from app.dominio.parametros import Parametros
from app.modelos import Configuracao

CHAVE = "aporte"


def obter(sessao: Session) -> Parametros:
    salva = sessao.get(Configuracao, CHAVE)
    return Parametros.model_validate(salva.valor) if salva else Parametros()


def salvar(sessao: Session, parametros: Parametros) -> None:
    sessao.merge(Configuracao(chave=CHAVE, valor=parametros.model_dump(mode="json")))
    sessao.commit()
