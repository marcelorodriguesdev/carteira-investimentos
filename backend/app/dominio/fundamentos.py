from dataclasses import asdict, dataclass, fields
from decimal import Decimal


@dataclass(frozen=True)
class Fundamentos:
    """Métricas de uma empresa. Proporções em fração (0.22 = 22%); None = a fonte não informou."""

    financeira: bool = False  # bancos e seguradoras: dívida e caixa livre não se comparam
    prejuizo: bool = False
    roe: Decimal | None = None
    roes_anuais: tuple[Decimal, ...] = ()
    divida_patrimonio: Decimal | None = None
    margem_liquida: Decimal | None = None
    caixa_livre: Decimal | None = None
    pl: Decimal | None = None
    pl_historico: Decimal | None = None
    pvp: Decimal | None = None
    peg: Decimal | None = None
    crescimento_lucro: Decimal | None = None
    anos_em_alta: Decimal | None = None  # fração dos anos em que o lucro subiu
    maxima_52s: Decimal | None = None
    media_200d: Decimal | None = None

    def para_json(self) -> dict:
        def texto(valor):
            if isinstance(valor, tuple):
                return [str(v) for v in valor]
            return str(valor) if isinstance(valor, Decimal) else valor

        return {chave: texto(valor) for chave, valor in asdict(self).items()}

    @classmethod
    def de_json(cls, dados: dict) -> "Fundamentos":
        def valor(v):
            if isinstance(v, list):
                return tuple(Decimal(i) for i in v)
            return Decimal(v) if isinstance(v, str) else v

        conhecidos = {f.name for f in fields(cls)}
        return cls(**{k: valor(v) for k, v in dados.items() if k in conhecidos})
