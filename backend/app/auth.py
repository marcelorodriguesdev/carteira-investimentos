def require_user() -> None:
    """Single authentication point, applied to the whole API.

    No effect while the app runs only on localhost. A single-user login goes here
    before the app is ever published.
    """
