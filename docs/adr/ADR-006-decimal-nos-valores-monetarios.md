# ADR-006: Decimal nos valores monetários

**Status:** Aceito. A decisão vem do plano aprovado (specs/plan.md §3); o registro em ADR foi feito em 2026-12-12 (T-41) e aguarda revisão da aluna.

**Data:** 2026-12-12

**Requisitos:** RF-10; RF-15; RF-17; plano E13; hipótese H14; T-27 a T-33.

## Contexto

A simulação das carteiras e a decomposição dos efeitos precisam reconciliar ao centavo (CA-15.4, CA-10.2).

## Decisão

Usar **`Decimal`** em Python (e `DECIMAL` no DuckDB) nos valores monetários. Tolerância de reconciliação proposta: 0,01 (R$ ou US$), H14.

## Alternativas descartadas

- **float:** acumula erro de arredondamento.
- **Inteiros em centavos:** complicam multiplicações por câmbio e CDI.

## Consequências e estado na entrega

Implementado em `src/pfl/carteiras.py` (`CAPITAL = Decimal("1000.00")`, `CENT = Decimal("0.01")`). A tolerância 0,01 continua `hipótese, validação pendente` (H14).
