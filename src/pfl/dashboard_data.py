"""Camada de dados do dashboard PFL (T-34 a T-36, estrutura inicial).

Atende spec RF-12 a RF-14 e plano §4.7. Só leitura: consulta a gold local com DuckDB
(`read_parquet`), sem rede e sem RustFS. O app Streamlit (`pfl.dashboard_app`) só desenha o
que estas funções devolvem, e assim a lógica fica testável sem o Streamlit.

- **Moeda:** `BRL` (padrão) ou `USD`. Os valores em USD vêm direto de `market_price_usd` da
  gold, sem conversão de volta (CA-12.2); os em BRL vêm de `market_price_brl`.
- **Lacunas (RF-14):** datas sem preço não geram ponto (o valor fica ausente); o cabeçalho
  informa período, última data com preço, datas sem preço e uso de PTAX anterior.
- **Perguntas 3 a 5** citam a turma: nesta estrutura inicial só a PFL é lida. As coleções dos
  colegas entram depois, em leitura somente leitura e tolerante à ausência (RT-12).
"""

from __future__ import annotations

import base64
import math
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import duckdb

from pfl import GROUP_ID, SET_CODE
from pfl.gold_io import table_path
from pfl.pokebolas import ARQUIVOS, DIR_POKEBOLAS

MOEDAS = ("BRL", "USD")
SIMBOLO = {"BRL": "R$", "USD": "US$"}

# Texto literal das 5 perguntas (spec RF-12); 3 e 5 redefinidas pela aluna em 2026-12-12.
PERGUNTAS: tuple[str, ...] = (
    "Quais cartas da minha coleção mais valorizaram e quais mais desvalorizaram desde o "
    "início da coleta?",
    "Na minha coleção, o produto selado guardou valor melhor que as cartas avulsas?",
    "Qual coleção valorizou mais no período?",
    "Onde está concentrado o valor de cada coleção?",
    "Quais cartas deram mais retorno para o risco assumido?",
)
# Pergunta 2: raridades de Double Rare em diante (spec RF-12, docs/fontes.md §1.4).
RARIDADES_ALTAS = (
    "Double Rare",
    "Ultra Rare",
    "Illustration Rare",
    "Special Illustration Rare",
    "Mega Hyper Rare",
)
AVISO_TURMA = (
    "Dados das outras coleções da turma ainda não carregados: a visão mostra só a PFL "
    f"(group_id {GROUP_ID})."
)
TABELAS = (
    "dim_produto",
    "dim_data",
    "fato_mercado_diario",
    "fato_preco_diario",
    "fato_efeitos",
    "dim_carteira",
    "fato_carteira_diaria",
)


class PainelError(RuntimeError):
    """Gold ausente ou incompleta para o dashboard."""


def validar_moeda(moeda: str) -> str:
    if moeda not in MOEDAS:
        raise ValueError(f"moeda deve ser uma de {MOEDAS}")
    return moeda


def formatar_moeda(valor: Decimal | float | None, moeda: str) -> str:
    """`R$ 1.234,56` ou `US$ 1.234,56`; valor ausente vira "—" (nunca zero)."""
    if valor is None:
        return "—"
    texto = f"{float(valor):,.2f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return f"{SIMBOLO[validar_moeda(moeda)]} {texto}"


def formatar_pct(valor: Decimal | float | None) -> str:
    if valor is None:
        return "—"
    return _pct_sinalizado(float(valor) * 100)


def formatar_pct_sem_sinal(valor: Decimal | float | None) -> str:
    """Magnitude em %, sem sinal (volatilidade, participação): `2,98%`; ausente vira "—"."""
    if valor is None:
        return "—"
    return f"{abs(float(valor)) * 100:.2f}%".replace(".", ",")


def _pct_sinalizado(pontos: float) -> str:
    """`+1,23%`/`-1,23%`; o que arredonda para zero vira `0,00%` (sem `-0,00%`)."""
    arredondado = round(pontos, 2)
    if arredondado == 0:
        return "0,00%"
    return f"{arredondado:+.2f}%".replace(".", ",")


def _desvio_padrao(xs: list[float]) -> float | None:
    if len(xs) < 2:
        return None
    media = sum(xs) / len(xs)
    return math.sqrt(sum((x - media) ** 2 for x in xs) / (len(xs) - 1))


@dataclass(frozen=True)
class Cabecalho:
    d0: date
    dn: date
    ultima_data_com_preco: date
    datas_sem_preco: list[date]
    usa_ptax_anterior: bool

    @property
    def n_lacunas(self) -> int:
        return len(self.datas_sem_preco)


class Painel:
    """Consultas do dashboard sobre a gold local (DuckDB, somente leitura)."""

    def __init__(self, gold_dir: Path):
        self.con = duckdb.connect()
        for tabela in TABELAS:
            path = table_path(gold_dir, tabela)
            if not path.is_file():
                raise PainelError(f"{path} não existe; rode build-gold antes")
            self.con.execute(
                f"CREATE VIEW {tabela} AS SELECT * FROM read_parquet('{path.as_posix()}')"
            )

    def _rows(self, sql: str, params: list[Any] | None = None) -> list[dict[str, Any]]:
        cur = self.con.execute(sql, params or [])
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, row, strict=True)) for row in cur.fetchall()]

    def _col(self, moeda: str) -> str:
        return "market_price_brl" if validar_moeda(moeda) == "BRL" else "market_price_usd"

    # Cabeçalho (RF-14) -------------------------------------------------------------

    def cabecalho(self) -> Cabecalho:
        datas = [r["data"] for r in self._rows("SELECT data FROM dim_data ORDER BY data")]
        com_preco = {
            r["data"]
            for r in self._rows(
                "SELECT DISTINCT data FROM fato_preco_diario WHERE market_price_usd IS NOT NULL"
            )
        }
        anterior = self._rows(
            "SELECT count(*) AS n FROM fato_preco_diario "
            "WHERE ptax_anterior AND market_price_usd IS NOT NULL"
        )[0]["n"]
        return Cabecalho(
            d0=datas[0],
            dn=datas[-1],
            ultima_data_com_preco=max(com_preco),
            datas_sem_preco=[d for d in datas if d not in com_preco],
            usa_ptax_anterior=anterior > 0,
        )

    # Pergunta 1 -------------------------------------------------------------------------

    def pergunta1(
        self, moeda: str = "BRL", limite_usd: Decimal = Decimal(1), n: int = 10
    ) -> dict[str, list[dict[str, Any]]]:
        """Maiores altas e baixas D0→DN por carta/acabamento, com `> US$ 1` em D0 (P12)."""
        brl = validar_moeda(moeda) == "BRL"
        rows = self._rows(
            f"""
            SELECT p.product_id, p.nome, p.raridade, p.numero, p.image_url, p.url,
                   e.acabamento,
                   p0.{self._col(moeda)} AS preco_d0,
                   pn.{self._col(moeda)} AS preco_dn,
                   {"e.r_brl" if brl else "e.r_usd"} AS variacao_pct,
                   {"e.efeito_carta_brl" if brl else "NULL"} AS efeito_carta,
                   {"e.efeito_cambio_brl" if brl else "NULL"} AS efeito_cambio,
                   {"e.efeito_cruzado_brl" if brl else "NULL"} AS efeito_cruzado
            FROM fato_efeitos e
            JOIN dim_produto p USING (product_id)
            JOIN fato_preco_diario p0
              ON p0.product_id = e.product_id AND p0.acabamento = e.acabamento AND p0.data = e.d0
            JOIN fato_preco_diario pn
              ON pn.product_id = e.product_id AND pn.acabamento = e.acabamento AND pn.data = e.dn
            WHERE p.tipo = 'carta' AND p0.market_price_usd > ?
            ORDER BY variacao_pct DESC, p.product_id, e.acabamento
            """,
            [limite_usd],
        )
        baixas = sorted(rows, key=lambda r: (r["variacao_pct"], r["product_id"], r["acabamento"]))
        return {"valorizaram": rows[:n], "desvalorizaram": baixas[:n]}

    # Cesta fixa de D0 (perguntas 2 a 4) ------------------------------------------------

    def _serie_cesta(self, moeda: str, filtro: str, agregacao: str) -> dict[date, float | None]:
        """Agregação diária de uma cesta fixa (pares com preço em D0).

        Data em que falta preço de algum par da cesta fica sem valor (nenhum ponto
        inventado, RF-14).
        """
        col = self._col(moeda)
        rows = self._rows(
            f"""
            WITH d0 AS (SELECT min(data) AS d FROM dim_data),
            cesta AS (
              SELECT f.product_id, f.acabamento FROM fato_preco_diario f
              JOIN dim_produto p USING (product_id), d0
              WHERE f.data = d0.d AND f.{col} IS NOT NULL AND ({filtro})
            )
            SELECT dd.data,
                   count(f.{col}) AS n,
                   (SELECT count(*) FROM cesta) AS total,
                   {agregacao}(f.{col}) AS valor
            FROM dim_data dd
            LEFT JOIN cesta c ON TRUE  -- cesta vazia ainda devolve todas as datas
            LEFT JOIN fato_preco_diario f
              ON f.data = dd.data AND f.product_id = c.product_id AND f.acabamento = c.acabamento
            GROUP BY dd.data ORDER BY dd.data
            """
        )
        return {
            r["data"]: (float(r["valor"]) if r["n"] == r["total"] and r["total"] else None)
            for r in rows
        }

    @staticmethod
    def _base100(serie: dict[date, float | None]) -> dict[date, float | None]:
        base = next(iter(serie.values()), None)
        return {d: (None if v is None or not base else v / base * 100) for d, v in serie.items()}

    def pergunta2(self, moeda: str = "BRL") -> list[dict[str, Any]]:
        """Índice base 100: média dos selados × soma das cartas Double Rare em diante."""
        raridades = ", ".join(f"'{r}'" for r in RARIDADES_ALTAS)
        selados = self._base100(self._serie_cesta(moeda, "p.tipo = 'selado'", "avg"))
        cartas = self._base100(
            self._serie_cesta(moeda, f"p.tipo = 'carta' AND p.raridade IN ({raridades})", "sum")
        )
        return [
            {"data": d, "indice_selados": selados[d], "indice_cartas": cartas[d]} for d in selados
        ]

    def pergunta3(self, moeda: str = "BRL") -> dict[str, Any]:
        """Valor da coleção (1 exemplar de cada carta) e PTAX, em base 100."""
        valor = self._serie_cesta(moeda, "p.tipo = 'carta'", "sum")
        mercado = self._rows(
            "SELECT data, ptax_venda, ptax_anterior FROM fato_mercado_diario ORDER BY data"
        )
        ptax = {
            r["data"]: float(r["ptax_venda"]) if r["ptax_venda"] is not None else None
            for r in mercado
        }
        # Só sinaliza (gráfico): o valor repetido do dia útil anterior já vem assim da gold.
        anterior = {r["data"]: bool(r["ptax_anterior"]) for r in mercado}
        idx, idx_ptax = self._base100(valor), self._base100(ptax)
        return {
            "colecoes": [{"group_id": GROUP_ID, "sigla": SET_CODE}],
            "aviso": AVISO_TURMA,
            "serie": [
                {
                    "data": d,
                    "colecao": SET_CODE,
                    "valor": valor[d],
                    "indice": idx[d],
                    "indice_ptax": idx_ptax.get(d),
                    "ptax_anterior": anterior.get(d, False),
                }
                for d in valor
            ],
        }

    def pergunta4(self, moeda: str = "BRL") -> dict[str, Any]:
        """Participação % por raridade no valor das cartas em DN e cartas para somar 80%."""
        col = self._col(moeda)
        rows = self._rows(
            f"""
            SELECT p.raridade, f.product_id, f.acabamento, f.{col} AS valor
            FROM fato_preco_diario f JOIN dim_produto p USING (product_id)
            WHERE f.data = (SELECT max(data) FROM fato_preco_diario
                            WHERE market_price_usd IS NOT NULL)
              AND p.tipo = 'carta' AND f.{col} IS NOT NULL
            ORDER BY valor DESC, f.product_id, f.acabamento
            """
        )
        total = sum(float(r["valor"]) for r in rows)
        por_raridade: dict[str, float] = {}
        for r in rows:
            por_raridade[r["raridade"]] = por_raridade.get(r["raridade"], 0.0) + float(r["valor"])
        acumulado, n80 = 0.0, 0
        for r in rows:
            if total and acumulado >= 0.8 * total:
                break
            acumulado += float(r["valor"])
            n80 += 1
        participacao = sorted(
            (
                {"raridade": k, "valor": v, "participacao": v / total if total else None}
                for k, v in por_raridade.items()
            ),
            key=lambda r: -r["valor"],
        )
        return {
            "colecao": SET_CODE,
            "aviso": AVISO_TURMA,
            "total": total,
            "participacao": participacao,
            "cartas_para_80pct": n80,
            "total_cartas": len(rows),
        }

    def pergunta5(self, moeda: str = "BRL", limite_usd: Decimal = Decimal(5)) -> dict[str, Any]:
        """Retorno acumulado × volatilidade das cartas com `> US$ 5` em D0 (P12)."""
        col = self._col(moeda)
        rows = self._rows(
            f"""
            WITH d0 AS (SELECT min(data) AS d FROM dim_data),
            sel AS (
              SELECT f.product_id, f.acabamento FROM fato_preco_diario f
              JOIN dim_produto p USING (product_id), d0
              WHERE f.data = d0.d AND p.tipo = 'carta' AND f.market_price_usd > ?
            )
            SELECT f.product_id, f.acabamento, p.nome, p.raridade, p.image_url, p.url,
                   f.data, f.{col} AS preco
            FROM fato_preco_diario f JOIN sel USING (product_id, acabamento)
            JOIN dim_produto p USING (product_id)
            WHERE f.{col} IS NOT NULL
            ORDER BY f.product_id, f.acabamento, f.data
            """,
            [limite_usd],
        )
        series: dict[tuple[int, str], list[dict[str, Any]]] = {}
        for r in rows:
            series.setdefault((r["product_id"], r["acabamento"]), []).append(r)
        result = []
        for (pid, acab), pts in sorted(series.items()):
            precos = [float(p["preco"]) for p in pts]
            retornos = [b / a - 1 for a, b in zip(precos, precos[1:], strict=False) if a]
            result.append(
                {
                    "product_id": pid,
                    "acabamento": acab,
                    "nome": pts[0]["nome"],
                    "raridade": pts[0]["raridade"],
                    "image_url": pts[0]["image_url"],
                    "url": pts[0]["url"],
                    "retorno_acumulado": precos[-1] / precos[0] - 1 if precos[0] else None,
                    "volatilidade": _desvio_padrao(retornos),
                    "observacoes": len(precos),
                }
            )
        result.sort(key=lambda r: -(r["retorno_acumulado"] or 0))
        return {"colecao": SET_CODE, "aviso": AVISO_TURMA, "cartas": result}

    # Carteiras (sensibilidade da taxa) ----------------------------------------------

    def carteiras(self, taxa_venda: Decimal) -> list[dict[str, Any]]:
        """Série das carteiras no cenário pedido (0,15 ou 0,0), em R$ como no contrato."""
        return self._rows(
            """
            SELECT data, carteira, valor_brl, retorno_acumulado, carry_forward, fallback_usado,
                   ptax_anterior, cdi_pendente
            FROM fato_carteira_diaria
            WHERE taxa_venda = CAST(? AS DECIMAL(20, 10))
            ORDER BY carteira, data
            """,
            [str(taxa_venda)],
        )

    def regras_carteiras(self) -> list[dict[str, Any]]:
        """Regra, ADR, caixa inicial e detalhe de cada carteira, como gravados na gold."""
        return self._rows(
            """
            SELECT carteira, regra, adr, fallback_usado, caixa_inicial_brl, detalhe
            FROM dim_carteira ORDER BY carteira
            """
        )


IMAGEM_INDISPONIVEL = "imagem indisponível"


def com_imagem_e_link(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """RF-13: cada produto leva imagem (ou o aviso) e o link do TCGplayer da gold."""
    return [
        {
            **r,
            "imagem": url_segura(r.get("image_url")),
            "aviso_imagem": None if url_segura(r.get("image_url")) else IMAGEM_INDISPONIVEL,
            "link_tcgplayer": url_segura(r.get("url")),
        }
        for r in rows
    ]


# Visual: pokébolas das abas e cartões das cartas -----------------------------------

ABAS: tuple[str, ...] = tuple(f"Pergunta {i}" for i in range(1, 6)) + ("Carteiras",)
# Pergunta i -> q{i}.png; a 6ª pokébola da grade (cruz vermelha) marca a aba Carteiras.
ICONES_ABAS: dict[str, Path] = {
    aba: DIR_POKEBOLAS / arquivo for aba, arquivo in zip(ABAS, ARQUIVOS, strict=True)
}

_CSS_ICONE_BASE = (
    '[data-testid="stTabs"] [data-testid="stTab"]::before{content:"";display:inline-block;'
    "width:1.4em;height:1.4em;margin-right:.45em;vertical-align:middle;"
    "background-size:contain;background-repeat:no-repeat;background-position:center;"
    "image-rendering:pixelated;}"
)


def css_icones_abas() -> str:
    """`<style>` que põe a pokébola antes do rótulo de cada aba (ordem de `ABAS`).

    Só entram seletores fixos e o base64 dos PNGs versionados (nenhum dado da gold). O
    ícone é um pseudo-elemento decorativo: o rótulo e a navegação por teclado das abas
    continuam os do Streamlit.
    """
    regras = [_CSS_ICONE_BASE]
    for i, caminho in enumerate(ICONES_ABAS.values(), start=1):
        b64 = base64.b64encode(caminho.read_bytes()).decode("ascii")
        regras.append(
            f'[data-testid="stTabs"] [data-testid="stTab"]:nth-of-type({i})::before'
            f'{{background-image:url("data:image/png;base64,{b64}");}}'
        )
    return "<style>" + "".join(regras) + "</style>"


_MD_ESPECIAIS = frozenset("\\`*_{}[]()<>#+-.!|~$:")


def escapar_markdown(texto: Any) -> str:
    """Texto vindo da gold exibido literalmente no `st.markdown`/`st.caption`.

    Escapa a pontuação do Markdown, `$` (LaTeX), `:` (cores e emojis do Streamlit) e
    `<`/`>`; quebras de linha viram espaço. `None` vira "".
    """
    if texto is None:
        return ""
    limpo = " ".join(str(texto).split())
    return "".join(f"\\{c}" if c in _MD_ESPECIAIS else c for c in limpo)


def url_segura(url: Any) -> str | None:
    """Só `http(s)://host/...` sem espaço, aspas ou `<>`; o resto vira `None` (fallback)."""
    if not isinstance(url, str):
        return None
    u = url.strip()
    partes = urlsplit(u)
    if partes.scheme not in ("http", "https") or not partes.netloc:
        return None
    if any(c.isspace() or c in "\"'<>" for c in u):
        return None
    return u


@dataclass(frozen=True)
class Cartao:
    """Cartão de uma carta na galeria. Textos já escapados para Markdown."""

    titulo: str
    detalhes: str
    imagem: str | None
    alt: str
    link: str | None
    variacao: str
    precos: str


def _pct_colorido(valor: Any) -> str:
    texto = escapar_markdown(formatar_pct(valor))
    if valor is None:
        return texto
    return f":green[{texto}]" if float(valor) >= 0 else f":red[{texto}]"


def cartao_carta(r: dict[str, Any], moeda: str) -> Cartao:
    """Pergunta 1 (preço D0→DN e variação) ou 5 (retorno e volatilidade)."""
    nome = r.get("nome") or f"Produto {r.get('product_id')}"
    partes = [r.get("raridade"), f"nº {r['numero']}" if r.get("numero") else None]
    partes.append(r.get("acabamento"))
    if "variacao_pct" in r:
        variacao = f"Variação D0→DN: {_pct_colorido(r['variacao_pct'])}"
        precos = f"{formatar_moeda(r.get('preco_d0'), moeda)} → "
        precos += formatar_moeda(r.get("preco_dn"), moeda)
    else:
        variacao = f"Retorno acumulado: {_pct_colorido(r.get('retorno_acumulado'))}"
        vol = r.get("volatilidade")
        precos = "Volatilidade diária: " + formatar_pct_sem_sinal(vol)
    return Cartao(
        titulo=f"**{escapar_markdown(nome)}**",
        detalhes=escapar_markdown(" · ".join(str(p) for p in partes if p)),
        imagem=url_segura(r.get("image_url")),
        alt=f"Foto da carta {' '.join(str(nome).split())}",
        link=url_segura(r.get("url")),
        variacao=variacao,
        precos=escapar_markdown(precos),
    )
