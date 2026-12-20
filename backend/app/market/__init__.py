from functools import lru_cache

from app.market.base import MarketDataProvider


@lru_cache
def get_provider() -> MarketDataProvider:
    from app.market.yahoo import YahooProvider

    return YahooProvider()
