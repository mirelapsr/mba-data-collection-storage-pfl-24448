"""Gráficos temporais do dashboard: índices base 100 (Perguntas 2 e 3) e carteiras.

Só muda a apresentação: os valores vêm prontos de `pfl.dashboard_data` e não são
recalculados, arredondados nem preenchidos.

- **Eixo X diário:** campo ordinal com o rótulo `DD/MM` (ou `DD/MM/AA` se o período cruza
  anos) de cada data de `dim_data`, na ordem cronológica e com título `Data`. Por não ser um
  eixo temporal contínuo, não há marcas de hora (`06 AM`, `12 PM`) nem nomes em inglês.
- **Lacunas:** a data sem medição continua no eixo, com valor nulo. A linha é interrompida
  ali (`invalid="break-paths-show-domains"`), sem ligar os vizinhos e sem ponto inventado;
  os marcadores só aparecem nos dias com medição.
- **Eixo Y:** domínio calculado com margem ao redor dos valores observados e sempre
  incluindo a referência (base 100, ou R$ 1.000 nas carteiras), sem forçar o zero.
- **Cores:** tons escuros da paleta categórica de referência (validados contra fundo
  escuro) em ordem fixa, mais um marcador de formato diferente por série, para que a
  identidade não dependa só da cor.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any

import altair as alt

from pfl import SET_CODE
from pfl.dashboard_data import _pct_sinalizado, formatar_moeda

BASE_100 = 100.0
CAPITAL_INICIAL = 1000.0
# Paleta categórica (tons para fundo escuro), em ordem fixa: azul, laranja, verde-água,
# amarelo, magenta. Validada com o validador do skill de dataviz (modo escuro).
CORES = ("#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b")
MARCADORES = ("circle", "square", "triangle-up", "diamond", "cross")
COR_REFERENCIA = "#9c9c9c"
LINHA_INVALIDA = "break-paths-show-domains"


@dataclass(frozen=True)
class Serie:
    coluna: str
    rotulo: str
    cor: str
    marcador: str
    # Coluna booleana que marca valor repetido do dia útil anterior (ex.: `ptax_anterior`):
    # o ponto aparece vazado e o tooltip avisa. O valor em si não muda.
    coluna_repetido: str | None = None
    aviso_repetido: str = ""


def _series(*pares: tuple[str, str]) -> tuple[Serie, ...]:
    return tuple(Serie(col, rot, CORES[i], MARCADORES[i]) for i, (col, rot) in enumerate(pares))


SERIES_P2 = _series(
    ("indice_selados", "Selados"),
    ("indice_cartas", "Cartas avulsas (Double Rare+)"),
)
SERIES_P3 = (
    Serie("indice", f"Coleção {SET_CODE} (ME02: Phantasmal Flames)", CORES[0], MARCADORES[0]),
    Serie(
        "indice_ptax",
        "PTAX de venda (USD/BRL)",
        CORES[1],
        MARCADORES[1],
        coluna_repetido="ptax_anterior",
        aviso_repetido="valor da PTAX do dia útil anterior",
    ),
)
SERIES_CARTEIRAS = _series(
    ("selado", "Selado"),
    ("cesta_raras", "Cesta de raras"),
    ("propria", "Própria"),
    ("dolar", "Dólar (PTAX)"),
    ("cdi", "CDI"),
)


@dataclass(frozen=True)
class Grafico:
    chart: alt.LayerChart
    dominio_y: tuple[float, float]
    datas: list[str]  # rótulos do eixo X, em ordem
    datas_sem_medicao: list[str]  # nenhuma série com valor no dia
    series_sem_ponto: list[str]  # série sem valor em nenhum dia
    lacunas_por_serie: dict[str, list[str]]  # série com valor em parte dos dias
    repetidos_por_serie: dict[str, list[str]]  # dias com valor repetido (ponto vazado)
    nota: str | None  # texto para baixo do gráfico


def rotulos_de_data(datas: Sequence[date]) -> list[str]:
    um_ano = len({d.year for d in datas}) <= 1
    return [f"{d:%d/%m}" if um_ano else f"{d:%d/%m/%y}" for d in datas]


def _numero(v: Any) -> float | None:
    if v is None:
        return None
    f = float(v)
    return f if math.isfinite(f) else None


def dominio_y(
    valores: Iterable[float | None], referencia: float, margem_minima: float
) -> tuple[float, float]:
    """`[mín, máx]` dos valores observados mais a referência, com 15% de folga (≥ mínima)."""
    vs = [v for v in valores if v is not None] + [referencia]
    lo, hi = min(vs), max(vs)
    margem = max((hi - lo) * 0.15, margem_minima)
    return (float(max(0, math.floor(lo - margem))), float(math.ceil(hi + margem)))


def _fmt_indice(v: float) -> str:
    return f"{v:.2f}".replace(".", ",")


def _fmt_brl(v: float) -> str:
    return formatar_moeda(v, "BRL")


def grafico_temporal(
    rows: Sequence[dict[str, Any]],
    series: Sequence[Serie],
    *,
    titulo_y: str,
    referencia: float,
    rotulo_referencia: str,
    margem_minima: float,
    formatar: Callable[[float], str],
) -> Grafico:
    """Linhas diárias interrompidas nas lacunas, com marcadores e a linha de referência."""
    rows = sorted(rows, key=lambda r: r["data"])
    rotulos = rotulos_de_data([r["data"] for r in rows])
    dados = []
    for r, rotulo in zip(rows, rotulos, strict=True):
        for s in series:
            v = _numero(r.get(s.coluna))
            repetido = bool(s.coluna_repetido and r.get(s.coluna_repetido)) and v is not None
            dados.append(
                {
                    "data": rotulo,
                    "data_completa": f"{r['data']:%d/%m/%Y}",
                    "serie": s.rotulo,
                    "valor": v,
                    "valor_txt": "sem medição" if v is None else formatar(v),
                    "repetido": repetido,
                    "obs": s.aviso_repetido if repetido else "medido no dia",
                }
            )
    sem_medicao = [
        rot
        for r, rot in zip(rows, rotulos, strict=True)
        if all(_numero(r.get(s.coluna)) is None for s in series)
    ]
    sem_ponto = [s.rotulo for s in series if all(_numero(r.get(s.coluna)) is None for r in rows)]
    lacunas = {
        s.rotulo: faltam
        for s in series
        if s.rotulo not in sem_ponto
        and (
            faltam := [
                d["data"]
                for d in dados
                if d["serie"] == s.rotulo and d["valor"] is None and d["data"] not in sem_medicao
            ]
        )
    }
    repetidos = {
        s.rotulo: dias
        for s in series
        if (dias := [d["data"] for d in dados if d["serie"] == s.rotulo and d["repetido"]])
    }
    dom = dominio_y((d["valor"] for d in dados), referencia, margem_minima)

    nomes = [s.rotulo for s in series]
    legenda = alt.Legend(title=None, orient="top", symbolStrokeWidth=2)
    x = alt.X(
        "data:O",
        title="Data",
        sort=rotulos,
        scale=alt.Scale(domain=rotulos),
        axis=alt.Axis(labelAngle=0, labelOverlap="greedy"),
    )
    y = alt.Y(
        "valor:Q",
        title=titulo_y,
        scale=alt.Scale(domain=list(dom), zero=False, nice=False),
        axis=alt.Axis(tickMinStep=1, labelExpr="replace(format(datum.value, ',.0f'), ',', '.')"),
    )
    cor = alt.Color(
        "serie:N", scale=alt.Scale(domain=nomes, range=[s.cor for s in series]), legend=legenda
    )
    forma = alt.Shape(
        "serie:N",
        scale=alt.Scale(domain=nomes, range=[s.marcador for s in series]),
        legend=legenda,
    )
    tooltip = [
        alt.Tooltip("data_completa:N", title="Data"),
        alt.Tooltip("serie:N", title="Série"),
        alt.Tooltip("valor_txt:N", title="Valor"),
        alt.Tooltip("obs:N", title="Observação"),
    ]
    base = alt.Chart(alt.Data(values=dados))
    linhas = base.mark_line(strokeWidth=2, invalid=LINHA_INVALIDA).encode(x=x, y=y, color=cor)
    pontos = (
        base.transform_filter("isValid(datum.valor)")
        .mark_point(filled=True, size=80, opacity=1, strokeWidth=2)
        .encode(
            x=x,
            y=y,
            color=cor,
            shape=forma,
            fillOpacity=alt.condition("datum.repetido", alt.value(0), alt.value(1)),
            tooltip=tooltip,
        )
    )
    ref = alt.Chart(alt.Data(values=[{"valor": referencia, "rotulo": rotulo_referencia}]))
    regra = ref.mark_rule(strokeDash=[4, 4], color=COR_REFERENCIA).encode(y=y)
    texto = ref.mark_text(align="left", dx=4, dy=-7, color=COR_REFERENCIA).encode(
        y=y, x=alt.value(0), text="rotulo:N"
    )
    chart = alt.layer(regra, texto, linhas, pontos).properties(height=340)
    avisos = {s.rotulo: s.aviso_repetido for s in series}
    partes = []
    if sem_medicao:
        partes.append(
            f"Sem medição em {', '.join(sem_medicao)}: a linha é interrompida e nenhum valor "
            "é preenchido."
        )
    for serie, dias in lacunas.items():
        partes.append(f"{serie}: sem valor em {', '.join(dias)} (linha interrompida).")
    for serie, dias in repetidos.items():
        partes.append(f"{serie}: em {', '.join(dias)}, {avisos[serie]} (marcador vazado).")
    if sem_ponto:
        partes.append(f"Sem pontos no período: {', '.join(sem_ponto)}.")
    nota = " ".join(partes) or None
    return Grafico(chart, dom, rotulos, sem_medicao, sem_ponto, lacunas, repetidos, nota)


def grafico_pergunta2(rows: Sequence[dict[str, Any]]) -> Grafico:
    return grafico_temporal(
        rows,
        SERIES_P2,
        titulo_y="Índice (base 100 = D0)",
        referencia=BASE_100,
        rotulo_referencia="base 100",
        margem_minima=1.0,
        formatar=_fmt_indice,
    )


def grafico_pergunta3(serie: Sequence[dict[str, Any]]) -> Grafico:
    return grafico_temporal(
        serie,
        SERIES_P3,
        titulo_y="Índice (base 100 = D0)",
        referencia=BASE_100,
        rotulo_referencia="base 100",
        margem_minima=1.0,
        formatar=_fmt_indice,
    )


def grafico_carteiras(rows: Sequence[dict[str, Any]]) -> Grafico:
    """Carteiras chegam em formato longo (`data`, `carteira`, `valor_brl`)."""
    por_data: dict[date, dict[str, Any]] = {}
    for r in rows:
        por_data.setdefault(r["data"], {"data": r["data"]})[r["carteira"]] = r["valor_brl"]
    return grafico_temporal(
        list(por_data.values()),
        SERIES_CARTEIRAS,
        titulo_y="Valor da carteira (R$)",
        referencia=CAPITAL_INICIAL,
        rotulo_referencia="capital inicial R$ 1.000",
        margem_minima=10.0,
        formatar=_fmt_brl,
    )


def _fmt_variacao(v: float) -> str:
    return _pct_sinalizado(v - BASE_100)


def resumo_indice_base100(rows: Sequence[dict[str, Any]]) -> str:
    """Markdown curto que explica o índice da Pergunta 2 e lê os valores em DN.

    A leitura usa só o último dia do período (DN). Se a série não tem valor em DN, o texto
    diz isso: não busca o dia anterior nem preenche lacunas.
    """
    rows = sorted(rows, key=lambda r: r["data"])
    rotulos = rotulos_de_data([r["data"] for r in rows])
    d0 = f" ({rotulos[0]})" if rotulos else ""
    linhas = [
        "**Como ler o Índice Base 100**",
        "",
        f"- **{SERIES_P2[0].rotulo}:** média dos preços dos produtos selados.",
        f"- **{SERIES_P2[1].rotulo}:** soma dos preços das cartas de raridade Double Rare "
        "em diante.",
        f"- **100** é o ponto de partida em D0{d0}. Acima de 100 é ganho acumulado desde D0 "
        "(103 = +3%); abaixo de 100 é queda acumulada (97 = −3%).",
    ]
    sem_dado = [
        rot
        for r, rot in zip(rows, rotulos, strict=True)
        if all(_numero(r.get(s.coluna)) is None for s in SERIES_P2)
    ]
    lacunas = f" ({', '.join(sem_dado)})" if sem_dado else ""
    linhas.append(f"- Dias sem dado{lacunas} ficam em branco no gráfico: nenhum valor é inventado.")
    if not rows:
        linhas.append("- Leitura em DN: sem dados no período.")
        return "\n".join(linhas)
    dn, ultimo = rotulos[-1], rows[-1]
    linhas.append(f"- **Leitura em DN ({dn}):**")
    for s in SERIES_P2:
        v = _numero(ultimo.get(s.coluna))
        valor = (
            f"{_fmt_indice(v)} ({_fmt_variacao(v)} desde D0)"
            if v is not None
            else f"sem dado em {dn}, nenhum valor preenchido"
        )
        linhas.append(f"    - {s.rotulo}: {valor}")
    return "\n".join(linhas)
