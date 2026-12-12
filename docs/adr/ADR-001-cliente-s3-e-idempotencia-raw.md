# ADR-001: boto3 e PUT condicional para a idempotência de `raw/`

**Status:** Aceito. A decisão vem do plano aprovado (specs/plan.md §3); o registro em ADR foi feito em 2026-12-12 (T-41) e aguarda revisão da aluna.

**Data:** 2026-12-12

**Requisitos:** RF-04; RNF-01; RNF-03; plano E05 e E06; T-11, T-17.

## Contexto

O `raw/` é append-only e idempotente: rodar a coleta de novo no mesmo dia não pode duplicar nem sobrescrever a série (AGENTS.md §1.3, RF-04).

## Decisão

- Cliente S3 do RustFS: **boto3** (E05).
- Chave determinística por fonte e data D (`raw/<fonte>/group_id=24448/dt=AAAA-MM-DD/…`) e **PUT condicional** com `If-None-Match: *`, precedido de `HEAD` (E06). O modo `conditional` foi confirmado no RustFS na T-17 (H22).

## Alternativas descartadas

- **minio-py:** menos documentação de escrita condicional e de testes com moto.
- **s3fs/fsspec:** a abstração de arquivo esconde a semântica de "PUT se ausente".
- **Sobrescrever a chave do dia:** viola RF-04.
- **Chave com timestamp e dedup só na silver:** cria várias séries do mesmo dia em `raw/` (CA-04.1).
- **Lock externo:** infraestrutura extra para um único executor.

## Consequências e estado na entrega

Implementado em `src/pfl/raw_writer.py` e `src/pfl/storage.py`. Uma segunda coleta no mesmo dia termina com código 3 ("já coletado"), como na execução das 18:00 de 2026-12-12. Os mesmos PUTs condicionais (`If-None-Match` para criar, `If-Match` para substituir) são usados na publicação da silver e da `gold_turma`.
