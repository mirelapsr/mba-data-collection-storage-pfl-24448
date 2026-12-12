# ADR-007: PTAX em dia sem boletim

**Status:** Aceito. A decisão vem do plano aprovado (specs/plan.md §3); o registro em ADR foi feito em 2026-12-12 (T-41) e aguarda revisão da aluna.

**Data:** 2026-12-12

**Requisitos:** RF-09; plano E20; decisão P10; RF-19.

## Contexto

O TCGplayer tem preço em fins de semana e feriados, mas o Banco Central não publica PTAX nesses dias.

## Decisão

Usar o **Fechamento do último dia útil anterior** (nunca uma data futura), guardando a data do boletim usado e marcando o dia (`ptax_anterior`).

## Alternativas descartadas

- **Interpolar:** inventa um valor (AGENTS.md §4).
- **Deixar nulo sempre:** fins de semana ficariam sem preço em BRL.

## Consequências e estado na entrega

Implementado em `src/pfl/gold.py` com lógica equivalente a um `ASOF JOIN`. Na entrega, 05 e 06/12 usam a PTAX do dia útil anterior, sinalizado no dashboard ("valor da PTAX do dia útil anterior").
