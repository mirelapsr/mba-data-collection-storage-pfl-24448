# ADR-002: bruto gravado byte a byte, com metadados e manifesto

**Status:** Aceito. A decisão vem do plano aprovado (specs/plan.md §3); o registro em ADR foi feito em 2026-12-12 (T-41) e aguarda revisão da aluna.

**Data:** 2026-12-12

**Requisitos:** RF-01; RF-06 (linhagem); RNF-11; plano E07; T-11 a T-16.

## Contexto

O enunciado pede as respostas das fontes "como recebidas" em `raw/`, e a silver precisa da linhagem até o objeto bruto.

## Decisão

Gravar o corpo da resposta **byte a byte**, sem envelope. Os metadados de coleta vão em S3 user-metadata (inclusive sha256) e num **manifesto por execução** em `.pfl/manifests/`.

## Alternativas descartadas

- **Envelopar a resposta num JSON próprio:** altera o bruto (RF-01).
- **Metadados só em log local:** perdem-se e quebram a linhagem (RNF-11).

## Consequências e estado na entrega

Implementado em `src/pfl/raw_writer.py`. O `rebuild-silver` reconstrói a silver só a partir de `raw/`; o build id vem do conteúdo bruto (build `083a7d0d31eb6fca` reproduzido num clone limpo em 2026-12-12, T-40).
