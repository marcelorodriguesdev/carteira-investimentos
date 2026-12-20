# Carteira

App pessoal para acompanhar investimentos e planejar aportes.

Requisitos: [uv](https://docs.astral.sh/uv/) e Node (`brew install uv node`).

```bash
./run.py
```

Abra http://localhost:8000. Na primeira vez, o comando instala as dependências, compila a interface, cria o banco em `dados/carteira.db` e cadastra as quatro categorias.

Para explorar com ativos fictícios, use `./run.py --exemplos`. Configurações opcionais estão em `.env.example`.
