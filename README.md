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
> Comandos de coleta, reconstrução (`silver`/`gold`), testes (`pytest`) e dashboard serão atualizados à medida que cada etapa do projeto for implementada e validada.