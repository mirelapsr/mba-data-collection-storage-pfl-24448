# Projeto Final — Data Collection and Storage (MBA Engenharia de Dados — Mackenzie)

## Coleção escolhida
- **Coleção:** ME02: Phantasmal Flames
- **groupId:** `24448`
- **Sigla:** `PFL`
- **Prefixo bruto no object storage (`raw`):** bucket `tcg`, chaves `raw/tcgplayer/group_id=24448/`, `raw/bcb_ptax/group_id=24448/` e `raw/bcb_cdi/group_id=24448/`

## Status e cronograma
- Repositório individual do projeto final da disciplina (Professor Afonso).
- Mentoria: **05/12/2026**
- Entrega final: **12/12/2026 às 23h59** (formulário com nome do aluno e link deste repositório público).

## Segurança e configuração
- Copie `.env.example` para `.env` e preencha as credenciais do RustFS localmente.
- O arquivo `.env` nunca é versionado no Git.
- Lacunas reais de coleta ou dados ausentes serão documentadas sem preenchimento inventado.

## Instalação
Pré-requisitos: [uv](https://docs.astral.sh/uv/) e Python 3.11 ou mais recente (versão mínima: hipótese, validação pendente).

```bash
uv sync                          # cria .venv/ local e instala o pacote e as ferramentas de dev (versões do uv.lock)
uv run pytest                    # testes
uv run ruff check .              # lint
uv run ruff format --check .     # formatação
```

## Como executar

### Coleta em `raw/` (T-11 a T-16)
```bash
uv run python -m pfl collect --date 2026-12-05             # só mostra o plano: sem rede, sem gravar
uv run python -m pfl collect --source all --allow-remote-write   # coleta real (exige autorização)
uv run python -m pfl storage-check --test-prefix <prefixo-de-teste-autorizado>/ --allow-remote-write
```
- Sem `--allow-remote-write`, nenhum comando acessa as fontes nem o RustFS.
- `collect` nunca sobrescreve nem apaga: se a chave da data D já existe, a fonte nem é chamada.
- Saída de `collect`: `0` gravou, `3` já coletado, `1` falha (lacuna candidata), `2` configuração.
- O manifesto de cada execução fica em `.pfl/manifests/` (ignorado pelo Git).
- As URLs das fontes foram confirmadas na T-12 e estão documentadas em [docs/fontes.md](docs/fontes.md); `*_URL_TEMPLATE` vazio usa esses padrões.

### Coleta diária agendada (T-18)
```bash
uv run python -m pfl daily                        # registra só o plano no log, sem rede
uv run python -m pfl daily --allow-remote-write   # coleta do dia (o que a tarefa agendada roda)
uv run python -m pfl schedule-command             # imprime, sem executar, o registro da tarefa das 18:00
```
- O `daily` roda o `collect` de todas as fontes com uma trava local (`.pfl/daily.lock`), grava o log em `.pfl/logs/daily_AAAA-MM-DD.log` e uma linha por execução em `.pfl/logs/daily_runs.jsonl`.
- Saídas: as mesmas do `collect`, mais `4` = outra execução diária em andamento. No Agendador de Tarefas, `LastTaskResult` 3 significa "já coletado", não falha.
- Para agendar: rode `schedule-command`, revise o texto e execute-o no PowerShell. A tarefa `PFL-24448-coleta-diaria` roda todo dia às 18:00 (America/Sao_Paulo, UTC−3) e, se a máquina estiver desligada, assim que ela voltar (`StartWhenAvailable`).

### Reconstrução da `silver/` (T-19 a T-22)
```bash
uv run python -m pfl rebuild-silver --read-remote          # lê raw/ (só leitura) e grava em .pfl/silver/
uv run python -m pfl rebuild-silver --read-remote --allow-remote-write   # também publica em silver/ no RustFS
```
- Lê só `raw/`, sem rede às fontes; nunca grava, copia ou apaga em `raw/`.
- Padrão da turma, sob `silver/<tabela>/group_id=24448/`: `produto`, `preco_diario` (particionado por `data=AAAA-MM-DD`, a data de referência do build TCGCSV), `cambio_diario` (PTAX de Fechamento), `cdi_diario`, `colecao` e `quarentena`. Auditoria da PFL no mesmo layout: `lacunas` e `datas_referencia`.
- Local: `.pfl/silver/build=<id>/` (o id vem do conteúdo de `raw/`), com o manifesto `_manifest.json` e o ponteiro `CURRENT`.
- RustFS: chave nova com `If-None-Match: *`; sem mudança, nada é gravado; com mudança, substituição com `If-Match`. Nunca apaga, nunca grava fora de `silver/…/group_id=24448/`.
- `marketPrice` nulo continua NULL; registros inválidos vão para `quarentena` com o motivo, e as lacunas da série para `lacunas`.

### Gold e carteiras (base, T-23 a T-33)
```bash
uv run python -m pfl build-gold        # lê .pfl/silver/CURRENT e grava .pfl/gold/ (só local)
```
- Sem rede e sem escrita no RustFS. D0 e DN vêm dos dados (`--d0`/`--dn` para testes).
- Tabelas: `dim_produto`, `dim_data`, `fato_mercado_diario`, `fato_preco_diario` (USD e BRL pela PTAX de venda, com o Fechamento anterior em dia sem boletim), `fato_efeitos`, `dim_carteira`, `fato_alocacao`, `fato_carteira_diaria` (cenários `SALE_FEE_RATE` e 0,0) e `carteira_turma` (prévia do contrato RF-18).
- Decisões de arquitetura: [docs/adr/](docs/adr/) (ADR-001 a ADR-007 vêm do plano, §3).
- Regras das carteiras: [ADR-008](docs/adr/ADR-008-fallback-carteira-selado.md) (`selado`), [ADR-009](docs/adr/ADR-009-carteira-propria.md) (`propria`) e [ADR-010](docs/adr/ADR-010-carteira-cesta-raras.md) (`cesta_raras`).

### Contrato da turma e dashboard
```bash
uv run python -m pfl export-gold-turma            # valida e grava .pfl/export/ (não publica)
uv run python -m pfl publish-gold-turma --allow-remote-write  # publica só gold_turma/carteira/group_id=24448/
uv run streamlit run src/pfl/dashboard_app.py     # dashboard local (lê .pfl/gold)
```
- `export-gold-turma` lê `.pfl/gold` com DuckDB e valida o contrato RF-18 (6 colunas, `retorno_acumulado = valor_brl/1000 − 1`, 5 carteiras). Grava o oficial (`taxa_venda` 0,15) em `.pfl/export/gold_turma/carteira/group_id=24448/carteira.parquet`, na mesma chave que será publicada, e a sensibilidade 0,0 em `.pfl/export/gold_local/…`, que nunca vai para a turma.
- O dashboard lê a gold com DuckDB (`pfl.dashboard_data`), tem moeda BRL/USD, imagem e link do TCGplayer, as 5 perguntas e a sensibilidade da taxa nas carteiras.

### Reprodução do zero (T-40)
Num clone limpo, com um `.env` local preenchido a partir do `.env.example`:
```bash
uv sync --frozen
uv run pytest
uv run python -m pfl rebuild-silver --read-remote   # silver a partir de raw/ (só leitura)
uv run python -m pfl build-gold
uv run python -m pfl export-gold-turma
uv run streamlit run src/pfl/dashboard_app.py
```
Verificado em 2026-12-12 num clone do commit `0943fe5`: 279 testes passaram; a silver saiu com o mesmo build `083a7d0d31eb6fca` e as mesmas contagens; a gold tem D0 04/12 e DN 11/12; o `carteira.parquet` exportado é idêntico, byte a byte, ao publicado (sha256 `12dd46e2cb59…`). Sem `.env`, os comandos param com código 2 e listam só os nomes das variáveis que faltam.

## Período coberto e lacunas da entrega
- **Preços:** de 04/12 a 11/12/2026 (D0 = 04/12, DN = 11/12). O TCGCSV publica às 20h UTC, então a coleta feita antes desse horário traz o preço do dia anterior (a coleta de 12/12, às 00:19, é o preço de 11/12). O preço de 12/12 não foi coletado.
- **Lacunas da série** (registradas em `silver/lacunas`, nunca preenchidas): sem preço em 05/12 (máquina desligada, `ausencia_coleta`); PTAX de 05 e 06/12 igual à do dia útil anterior (ADR-007); CDI de 11/12 ainda não publicado (`cdi_pendente`).
- **Gold no RustFS:** a gold completa é só local (`.pfl/gold/`); apenas a `gold_turma/carteira/` foi publicada (ADR-003).
- **Visões entre coleções (T-37):** não implementadas; as perguntas 3 a 5 usam só a PFL.
- **Etapa 7 (T-41):** ADR-001 a ADR-010 escritos; a análise ATAM e a matriz final RF/RNF → tarefa → teste não foram feitas. A matriz RF × objetivos × personas está na spec (§3), e as tarefas listam os requisitos que atendem ([specs/tasks.md](specs/tasks.md)).