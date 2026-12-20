# Carteira de Investimentos

App pessoal para acompanhar investimentos em reais e dólares, definir metas por categoria e planejar aportes. Roda no seu Mac: um atalho na Mesa sobe o servidor e abre o app numa janela própria.

Sem contas, sem telemetria e sem chaves de API. O único serviço externo é o Yahoo Finance, consultado pelo servidor para cotações, câmbio e indicadores.

> As sugestões de aporte são baseadas em regras e dados públicos e não são recomendação de investimento.

## Instalar

Requisitos: [Homebrew](https://brew.sh). No Terminal:

```bash
brew install uv node
git clone https://github.com/marcelorodriguesdev/carteira-investimentos.git ~/carteira-investimentos
cd ~/carteira-investimentos
./run.py
```

Na primeira vez, o comando instala as dependências, compila a interface, cria o banco em `data/carteira.db` e cadastra as quatro categorias. Depois abra http://localhost:8000.

> Deixe o projeto fora das pastas Mesa, Documentos e Downloads: o macOS bloqueia o atalho de acessar essas pastas.

## Atalho na Mesa

```bash
uv run --with pillow tools/make_mac_app.py
```

Cria **Carteira de Investimentos** na Mesa. Com dois cliques, ele:

1. Sobe o servidor em segundo plano, se ainda não estiver rodando.
2. Abre o app numa janela do Chrome sem abas (ou no navegador padrão, se não houver Chrome).

Arraste o ícone para o Dock, se quiser. O registro do servidor fica em `data/server.log`. Se mover a pasta do projeto, rode o comando de novo.

O servidor continua ligado depois de fechar a janela. Ele atualiza as cotações de hora em hora, para o gráfico de evolução ter um ponto por dia. Para desligar:

```bash
pkill -f "app.main"
```

## Backup

- Ao subir, o servidor salva uma cópia por dia em `data/backups/` e guarda as 30 mais recentes.
- Em Ajustes › Backup, **Baixar backup** salva uma cópia na hora.
- Pelo Terminal, na pasta `backend`:

```bash
uv run python -m scripts.backup
uv run python -m scripts.backup --restore ../data/backups/ARQUIVO.json
```

A restauração só entra num banco sem dados. Para trocar tudo, acrescente `--replace`: antes de apagar, ele salva uma cópia do que existe.

`data/` está no `.gitignore`: nem o banco nem os backups vão para o repositório. Guarde cópias em outro lugar (iCloud Drive, disco externo).

## Explorar com dados fictícios

```bash
./run.py --examples
```

Só funciona com a carteira vazia, para nunca misturar exemplos com seus dados.

## Desenvolvimento

O código está em inglês; a interface, em português. Regras e decisões do projeto estão em [CLAUDE.md](CLAUDE.md).

- Testes do backend: `cd backend && uv run pytest` (sem acesso à rede)
- Testes e build do front: `cd frontend && npm test && npm run build`
- Front com recarga automática: `cd frontend && npm run dev`, com `./run.py` rodando
- Nova migração: `cd backend && uv run alembic revision --autogenerate -m "description"`
