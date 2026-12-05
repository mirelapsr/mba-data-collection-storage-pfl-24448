# Projeto Final — Data Collection and Storage (MBA Engenharia de Dados — Mackenzie)

## Coleção escolhida
- **Coleção:** ME02: Phantasmal Flames
- **groupId:** `24448`
- **Sigla:** `PFL`
- **Prefixo bruto no object storage (`raw`):** `tcg/raw/tcgplayer/group_id=24448/` (além das partições de PTAX e CDI da coleção)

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

> Comandos de coleta, reconstrução (`silver`/`gold`), testes (`pytest`) e dashboard serão atualizados à medida que cada etapa do projeto for implementada e validada.