from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import Field, StringConstraints

from app.dominio.parametros import Parametros
from app.esquemas.carteira import CambioSaida
from app.esquemas.comum import DecimalTexto, Entrada, Preco, Saida
from app.modelos.enums import Moeda, StatusAporte

ValorAporte = Annotated[DecimalTexto, Field(gt=0, le=10**10, max_digits=20, decimal_places=2)]
Cambio = Annotated[DecimalTexto, Field(gt=0, le=1000, max_digits=12, decimal_places=8)]


class SimulacaoEntrada(Entrada):
    valor_brl: ValorAporte


class ItemValor(Entrada):
    ativo_id: int
    valor_brl: ValorAporte


class RevisaoEntrada(Entrada):
    cambio: Cambio | None = None
    itens: Annotated[list[ItemValor], Field(min_length=1, max_length=500)]


class ItemNovo(ItemValor):
    preco: Preco | None  # o que apareceu na revisão
    score: Annotated[DecimalTexto, Field(ge=0, le=100, decimal_places=2)] | None = None
    motivo: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] = ""


class AporteNovo(Entrada):
    chave: Annotated[str, StringConstraints(min_length=16, max_length=64)]
    cambio: Cambio
    itens: Annotated[list[ItemNovo], Field(min_length=1, max_length=500)]


class DetalheSaida(Saida):
    nome: str
    texto: str
    pontos: Decimal | None


class ComponenteSaida(Saida):
    chave: str
    nome: str
    peso: Decimal
    pontos: Decimal
    detalhes: list[DetalheSaida]
    aviso: str | None


class ItemBase(Saida):
    ativo_id: int
    nome: str
    ticker: str | None
    moeda: Moeda
    preco: Decimal | None
    valor_brl: Decimal
    valor_nativo: Decimal
    quantidade: Decimal | None


class ItemSimulado(ItemBase):
    categoria_id: int
    cotas_inteiras: bool
    motivo: str
    score: Decimal | None
    componentes: list[ComponenteSaida]
    sem_fundamentos: bool
    dados_incompletos: bool


class CategoriaSimulada(Saida):
    categoria_id: int
    meta: Decimal
    percentual_atual: Decimal
    percentual_depois: Decimal
    valor: Decimal


class SimulacaoSaida(Saida):
    valor_brl: Decimal
    cambio: CambioSaida
    nao_alocado: Decimal
    categorias: list[CategoriaSimulada]
    itens: list[ItemSimulado]
    avisos: list[str]


class ItemRevisado(ItemBase):
    valor_informado: Decimal


class RevisaoSaida(Saida):
    cambio: Decimal
    total_brl: Decimal
    itens: list[ItemRevisado]
    avisos: list[str]


class ItemGravado(ItemBase):
    motivo: str


class AporteSaida(Saida):
    id: int
    data: datetime
    valor_total_brl: Decimal
    cambio_usado: Decimal
    status: StatusAporte
    pode_desfazer: bool
    itens: list[ItemGravado]


class ConfiguracaoSaida(Saida):
    atual: Parametros
    padrao: Parametros
