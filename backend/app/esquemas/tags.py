from enum import StrEnum

from app.esquemas.comum import Entrada, Saida, texto


class CorTag(StrEnum):
    AZUL = "azul"
    LARANJA = "laranja"
    ROXO = "roxo"
    VERDE = "verde"
    ROSA = "rosa"
    TURQUESA = "turquesa"
    VERMELHO = "vermelho"
    CINZA = "cinza"


class TagNova(Entrada):
    nome: texto(40)
    cor: CorTag | None = None  # sem cor, usa a menos repetida


class TagEdicao(Entrada):
    nome: texto(40)
    cor: CorTag


class TagSaida(Saida):
    id: int
    nome: str
    cor: str


class TagComUso(TagSaida):
    total_ativos: int
