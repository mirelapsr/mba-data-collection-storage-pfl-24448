# ADR-005: coleta diária pelo Agendador de Tarefas do Windows

**Status:** Aceito. A decisão vem do plano aprovado (specs/plan.md §3); o registro em ADR foi feito em 2026-12-12 (T-41) e aguarda revisão da aluna.

**Data:** 2026-12-12

**Requisitos:** RF-01 a RF-03 ("diário"); RNF-02; RNF-06; plano E10; decisão P24; T-18.

## Contexto

A coleta precisa rodar todo dia sem expor a chave do RustFS a terceiros.

## Decisão

Tarefa `PFL-24448-coleta-diaria` no Agendador de Tarefas do Windows, às **18:00 BRT**, chamando `uv run --frozen python -m pfl daily --allow-remote-write`. O `daily` usa trava local, log em `.pfl/logs/` e auditoria em `.pfl/logs/daily_runs.jsonl`; o registro da tarefa é gerado por `python -m pfl schedule-command`.

## Alternativas descartadas

- **Airflow:** infraestrutura desproporcional ao prazo.
- **GitHub Actions:** exigiria a chave do RustFS em secrets de terceiros e acesso de rede ao RustFS a partir da nuvem.

## Consequências e estado na entrega

Em operação desde a T-18. Consequência aceita: dia com a máquina desligada vira lacuna `ausencia_coleta` (por exemplo, o preço de 05/12), documentada e não preenchida.
