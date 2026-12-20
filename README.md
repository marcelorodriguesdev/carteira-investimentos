# Carteira

App pessoal para acompanhar investimentos em reais e dólares, definir metas por categoria e planejar aportes. Roda no seu Mac; o iPhone acessa pela sua rede privada do Tailscale e instala o app na tela de início.

Sem contas, sem telemetria e sem chaves de API. O único serviço externo é o Yahoo Finance, consultado pelo servidor para cotações, câmbio e indicadores.

> As sugestões de aporte são baseadas em regras e dados públicos e não são recomendação de investimento.

## Instalar no Mac

Requisitos: [Homebrew](https://brew.sh), depois:

```bash
brew install uv node
git clone <endereço deste repositório> carteira
cd carteira
./run.py
```

Abra http://localhost:8000. Na primeira vez, o comando instala as dependências, compila a interface, cria o banco em `dados/carteira.db` e cadastra as quatro categorias. Para explorar com ativos fictícios antes de usar seus dados: `./run.py --exemplos`.

Configurações opcionais ficam em `.env` (copie de `.env.example`).

## Instalar no iPhone

O iPhone não acessa o Mac diretamente: o servidor escuta só em `127.0.0.1`. O [Tailscale](https://tailscale.com) cria uma rede privada entre seus aparelhos e entrega um endereço HTTPS, que o iPhone exige para instalar o app. Nada fica exposto na internet.

### 1. Tailscale no Mac

1. Instale: `brew install --cask tailscale` e abra o app Tailscale.
2. Entre com sua conta (Google, Apple, GitHub ou e-mail).
3. No [painel do Tailscale](https://login.tailscale.com/admin/dns), ative **MagicDNS** e **HTTPS Certificates**.

### 2. Publicar o app só na sua rede

Com o app rodando (`./run.py`), em outro terminal:

```bash
tailscale serve --bg 8000
tailscale serve status
```

O segundo comando mostra o endereço, algo como `https://macbook.seu-tailnet.ts.net`. Acrescente esse nome (sem `https://`) ao `.env` e reinicie o `./run.py`:

```bash
CARTEIRA_HOSTS_PERMITIDOS=localhost,127.0.0.1,macbook.seu-tailnet.ts.net
```

Sem essa linha, o servidor recusa o acesso pelo iPhone com "Invalid host header".

> Use `tailscale serve`, **nunca** `tailscale funnel`: o funnel publicaria sua carteira na internet aberta, e o app ainda não tem login.

### 3. Tailscale no iPhone

1. Instale o app **Tailscale** pela App Store.
2. Entre com **a mesma conta** usada no Mac e ative a VPN.

### 4. Adicionar à tela de início

1. No iPhone, abra o **Safari** (precisa ser o Safari) e acesse o endereço `https://….ts.net`.
2. Toque em **Compartilhar** (quadrado com seta para cima).
3. Role e toque em **Adicionar à Tela de Início**, depois em **Adicionar**.

O ícone **Carteira** abre o app em tela cheia, sem a barra do Safari. Atualizações chegam sozinhas: ao abrir, ele carrega a versão que estiver no Mac.

### Para funcionar fora de casa

- O Mac precisa estar ligado, com `./run.py` rodando e o Tailscale conectado.
- Para ele não dormir: Ajustes do Sistema › Bateria › Opções › ative "Evitar repouso automático com a tela desligada" (no carregador). Ou rode `caffeinate -s ./run.py`.
- Se o Mac estiver fora do ar, o app abre, mas avisa que não conseguiu falar com o servidor. Os dados nunca ficam guardados no iPhone.

## Backup

- Ao subir, o `./run.py` salva uma cópia por dia em `dados/backups/` e guarda as 30 mais recentes.
- Em Ajustes › Backup, **Baixar backup** salva uma cópia na hora, também pelo iPhone.
- Pelo terminal, na pasta `backend`:

```bash
uv run python -m scripts.backup
uv run python -m scripts.backup --restaurar ../dados/backups/ARQUIVO.json
```

A restauração só entra num banco sem dados. Para trocar tudo, acrescente `--substituir`: antes de apagar, ele salva uma cópia do que existe.

`dados/` está no `.gitignore`: nem o banco nem os backups vão para o repositório. Guarde cópias em outro lugar (iCloud Drive, disco externo).

## Desenvolvimento

- Testes do backend: `cd backend && uv run pytest` (sem acesso à rede)
- Testes e build do front: `cd frontend && npm test && npm run build`
- Front com recarga automática: `cd frontend && npm run dev`, com `./run.py` rodando
- Nova migração: `cd backend && uv run alembic revision --autogenerate -m "descricao"`

Regras e decisões do projeto estão em [CLAUDE.md](CLAUDE.md).
