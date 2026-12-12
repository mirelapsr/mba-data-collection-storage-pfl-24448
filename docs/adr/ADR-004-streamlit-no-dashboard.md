# ADR-004: Streamlit no dashboard

**Status:** Aceito. A decisão vem do plano aprovado (specs/plan.md §3); o registro em ADR foi feito em 2026-12-12 (T-41) e aguarda revisão da aluna.

**Data:** 2026-12-12

**Requisitos:** RF-12 a RF-14; RNF-08 a RNF-10; plano E09; T-34 a T-36.

## Contexto

O dashboard precisa ser em Python, responder às 5 perguntas em BRL/USD e mostrar a imagem e o link do TCGplayer de cada produto.

## Decisão

Usar **Streamlit**, lendo a gold com DuckDB.

## Alternativas descartadas

- **Dash (Plotly):** mais código para o mesmo resultado, com menos tempo disponível.
- **Panel/Gradio:** menos exemplos de tabela com imagem e link.
- **Notebook:** não é um dashboard de uso para a persona P1.

## Consequências e estado na entrega

Implementado em `src/pfl/dashboard_app.py`, `dashboard_data.py`, `dashboard_graficos.py` (Altair) e `dashboard_resumos.py`, com testes headless (`streamlit.testing`). Comando: `uv run streamlit run src/pfl/dashboard_app.py`.
