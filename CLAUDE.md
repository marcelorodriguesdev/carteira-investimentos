# Carteira

App pessoal de gestão de investimentos, de uso individual. Roda em localhost; depois, PWA no iPhone via Tailscale.

## Stack (não trocar sem perguntar ao usuário)
- Backend: Python 3.12, FastAPI, SQLAlchemy 2, Alembic, SQLite (Postgres só mudando a URL). Dependências com uv.
- Mercado: yfinance, sem chaves de API, sempre atrás de `MarketDataProvider` (`backend/app/mercado/`).
- Frontend: React, Vite, TypeScript, Tailwind, Recharts. O FastAPI serve o build.

## Comandos
- Subir tudo: `./run.py` (na raiz)
- Ativos de exemplo fictícios: `./run.py --exemplos`
- Testes do backend: `cd backend && uv run pytest`
- Nova migração: `cd backend && uv run alembic revision --autogenerate -m "descricao"`
- Front: `cd frontend && npm test`, `npm run build` (inclui checagem de tipos), `npm run dev` (proxy para a porta 8000)

## Regras inegociáveis
- **Dinheiro é Decimal, nunca float.** No banco, usar os tipos de `app/tipos.py`: o SQLite os guarda como texto, então somar e ordenar valores em Python, não em SQL. Na API, trafegam como string. No front, usar `decimal.js`.
- **O front nunca chama APIs externas.** Só o backend, e só o Yahoo. Sem telemetria, fontes ou scripts de terceiros.
- **Testes nunca acessam a rede** (pytest-socket bloqueia). Usar um provedor falso.
- Código, interface e mensagens em português do Brasil. Formatos: `R$ 1.234,56` e `US$ 1,234.56`.
- Dados pessoais ficam em `dados/`, fora do git. Nunca colocar valores reais do usuário em seed, testes ou documentação.
- Mudança de esquema só por migração Alembic.

## Regras de moeda
- Stocks e Cripto: valor primário em USD, equivalente em BRL como texto secundário.
- Renda Fixa BR e Ações Brasileiras: valor primário em BRL.
- O toggle R$/US$ muda totais e gráficos; as linhas de ativos mantêm a moeda nativa em destaque.
- Aportes são digitados em BRL; o câmbio usado é gravado e pode ser editado na revisão.

## Decisões de domínio
- Ativos `.SA` são comprados em cotas inteiras (configurável); Stocks e Cripto são fracionados.
- Nota 0 = não sugerir aporte. Nota vazia = neutra (5).
- Metas somam 100%; salvar fica bloqueado enquanto não somarem.
- Rendimento desconta os `fluxos` (aportes, cadastros, ajustes de quantidade, resgates).
- Ativo com histórico é arquivado, não apagado.
- A moeda do ativo vem da categoria e não muda depois do cadastro. Tickers são completados (`petr4` → `PETR4.SA`, `btc` → `BTC-USD`).
- Valor manual só muda por `POST /api/ativos/{id}/valores`, que grava o histórico; a edição do ativo não o altera.
- `GET /api/carteira` só lê o banco; quem fala com o Yahoo é `POST /api/cotacoes/atualizar`. Assim a tela nunca espera a rede.
- `preco_manual` vale no lugar do Yahoo enquanto estiver preenchido. Ativo com posição e sem preço fica fora dos totais, com aviso.
- `fluxos`: mudança de posição gera fluxo, mudança de preço é rendimento. Sem preço ou câmbio, `registrar_pendentes` grava a entrada depois. Desfazer compensa com um fluxo contrário, nunca apaga, porque snapshots antigos já contam com ele.
- Confirmação de aporte é uma única transação, idempotente por `chave_idempotencia`.
- Toda alteração de posição termina em `concluir` (`servicos/ativos.py`): completa fluxos, refaz o snapshot de hoje e faz o commit.
- Rendimento = total − base − fluxos posteriores ao `atualizado_em` da base (o instante, não o dia). "Desde o início" parte do zero, porque toda posição entra por um fluxo.
- O dia do snapshot segue o horário de Brasília. Uma tarefa em segundo plano (`app/tarefa.py`) atualiza de hora em hora com o servidor ligado.
- Motor de aporte em `app/dominio/` (`alocacao`, `score`, `parametros`): funções puras, sem banco nem rede. `servicos/simulacao.py` junta o motor à carteira; `servicos/aportes.py` revisa, confirma e desfaz.
- Quantidades são sempre calculadas no servidor. `POST /api/aportes/revisar` mostra o que será gravado, e a confirmação envia de volta os mesmos valores e preços.
- O fluxo do aporte grava o que foi pago: a diferença entre o câmbio pago e o de mercado aparece como custo no rendimento.
- `ValorManual.data` igual a `Aporte.data` liga os dois; esse valor só sai desfazendo o aporte.
- Fundamentos valem por 24 h. O Yahoo publica alguns balanços brasileiros em dólar sem avisar (Petrobras, Vale): só usar razões dentro do mesmo balanço, salvo quando `_mesma_moeda` confirmar.
- Pesos e limites do motor são editados em Ajustes (tabela `configuracoes`, chave `aporte`).

- Backup: `servicos/backup.py` exporta todas as tabelas em JSON e restaura tudo ou nada, só na mesma versão de migração. `./run.py` salva um por dia em `dados/backups/`.
- PWA: `public/sw.js` guarda só a interface; `/api` nunca vai para cache. Ao mudar o sw, troque o nome do cache.

## Design
- Estilo Apple/iOS, mobile-first, claro e escuro. Cores só via tokens de `frontend/src/design/tokens.css`.
- Alvos de toque ≥ 44px, contraste AA, foco visível, `prefers-reduced-motion`. Cor nunca é o único sinal.

## Fases (parar ao fim de cada uma, com testes passando e resumo curto)
1. Fundação — concluída
2. CRUD de categorias, ativos, tags e valores manuais; tela de Metas — concluída
3. Yahoo, cache, câmbio; tela de Carteira — concluída
4. Visão Geral, snapshots, evolução — concluída
5. Motor de aporte, fundamentos, tela de Aporte, histórico e desfazer — concluída
6. PWA, acessibilidade, backup JSON, README, Tailscale — concluída
