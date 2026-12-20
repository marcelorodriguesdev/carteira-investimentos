def exigir_usuario() -> None:
    """Ponto único de autenticação, aplicado a toda a API.

    Sem efeito enquanto o app roda só em localhost. O login de usuário único entra aqui
    antes de publicar o app na nuvem.
    """
