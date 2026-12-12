# ADR-003: DuckDB na gold e camadas no RustFS

**Status:** Aceito. A decisão vem do plano aprovado (specs/plan.md §3); o registro em ADR foi feito em 2026-12-12 (T-41) e aguarda revisão da aluna.

**Data:** 2026-12-12

**Requisitos:** RF-06; RF-08; RF-18; R4; RNF-05; plano E04 e E18; T-19 a T-26, T-38.

## Contexto

A gold é um esquema estrela consultado com DuckDB (obrigatório no enunciado). As camadas precisam ficar acessíveis à turma e ao professor.

## Decisão

- **DuckDB** para as consultas da gold e do dashboard (E04).
- **Silver e gold no RustFS**, bucket `tcg`, sob `silver/<tabela>/group_id=24448/` e `gold/<tabela>/group_id=24448/`, com cópia local para desenvolvimento (E18, confirmado pela aluna em 2026-12-05). A silver segue o padrão comum da turma (2026-12-08).

## Alternativas descartadas

- **pandas:** memória e tipagem menos previsíveis; duplicaria a stack.
- **Polars:** mais uma biblioteca sem ganho para o volume de uma coleção.
- **Só local:** a turma e o professor ficariam sem acesso.
- **Arquivo `.duckdb` versionado:** bloqueado pelo `.gitignore` e traria dados ao Git.

## Consequências e estado na entrega

- A silver é publicada no RustFS (`rebuild-silver --read-remote --allow-remote-write`).
- A `gold_turma/carteira/group_id=24448/carteira.parquet` foi publicada em 2026-12-12 (T-38).
- **Desvio registrado (LACUNA):** a gold completa é gravada só localmente em Parquet (`.pfl/gold/`, `src/pfl/gold_io.py`) e lida com DuckDB pelo dashboard e pelo export. A publicação de `gold/<tabela>/` no RustFS não foi implementada até a entrega.
- A montagem da gold é feita em Python (`src/pfl/gold.py`); a PTAX "ASOF" é aplicada com lógica equivalente a um `ASOF JOIN` (ver ADR-007).
