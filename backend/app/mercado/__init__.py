from functools import lru_cache

from app.mercado.base import MarketDataProvider


@lru_cache
def obter_provedor() -> MarketDataProvider:
    from app.mercado.yahoo import ProvedorYahoo

    return ProvedorYahoo()
