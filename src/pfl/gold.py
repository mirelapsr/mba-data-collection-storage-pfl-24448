"""Base da camada `gold/` em esquema estrela (T-23 a T-26).

Atende spec RF-08 a RF-11 e plano §4.4. Lê só a `silver/` no padrão da turma (cópia local
de `rebuild-silver`) e não acessa rede nem RustFS.

- **Dimensões:** `dim_produto` (tipo `carta`, `selado` ou `code_card`, P12/F16) e
  `dim_data` (calendário de D0 a DN, com fim de semana e publicação de PTAX/CDI).
- **Fatos:** `fato_mercado_diario` (PTAX de compra e de venda do Fechamento e CDI do dia)
  e `fato_preco_diario` (`market_price` USD e BRL).
- **PTAX em dia sem boletim [D] P10, ADR-007:** usa o Fechamento do último dia anterior
  (equivalente a um `ASOF JOIN` no DuckDB), nunca uma data futura, com a data do boletim e
  a marca `ptax_anterior`. Sem boletim anterior, o BRL fica nulo (CA-09.3).
- **Valores monetários em `Decimal`** (plano E13). `market_price` nulo continua nulo.
- **Efeitos [D] P11:** `r_brl = r_usd + r_cambio + r_usd · r_cambio` (RF-10).
- **Filtros [D] P12:** corte estrito `> limite` em USD na data pedida, sem Code Card (RF-11).
  Ficam nas consultas, não na gravação da gold.

As tabelas são gravadas em Parquet e lidas pelo DuckDB (plano E04, instalado em 2026-12-08
com autorização da aluna); o teste do CA-08.1 consulta a gold pelo DuckDB.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

import pyarrow.parquet as pq

from pfl import GROUP_ID

CODE_CARD = "Code Card"
ONE = Decimal(1)


class GoldError(RuntimeError):
    """Falha ao montar a gold. A mensagem é explícita e não contém credenciais."""


def to_decimal(value: float | Decimal | None) -> Decimal | None:
    """Converte o double da silver para Decimal sem ruído binário (`repr` é exato)."""
    if value is None:
        return None
    if isinstance(value, Decimal):
        return value
    return Decimal(repr(float(value)))


def daterange(start: date, end: date) -> Iterable[date]:
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


# Leitura da silver local ---------------


@dataclass
class SilverData:
    """Tabelas da silver (padrão da turma) com valores monetários em Decimal."""

    produto: list[dict[str, Any]]
    preco: list[dict[str, Any]]
    cambio: list[dict[str, Any]]
    cdi: list[dict[str, Any]]
    lacunas: list[dict[str, Any]] = field(default_factory=list)

    def datas_preco(self) -> list[date]:
        return sorted({r["data"] for r in self.preco})


def _rows(path: Path) -> list[dict[str, Any]]:
    return pq.read_table(path).to_pylist() if path.is_file() else []


def load_silver(root: Path, group_id: int = GROUP_ID) -> SilverData:
    """Lê `<root>/silver/<tabela>/group_id=<id>/…` gravado pelo `rebuild-silver`."""
    base = root / "silver"
    g = f"group_id={group_id}"
    preco = []
    for path in sorted((base / "preco_diario" / g).glob("data=*/preco.parquet")):
        preco.extend(_rows(path))
    if not preco:
        raise GoldError(f"nenhum preço em {base / 'preco_diario' / g}; rode rebuild-silver")
    for r in preco:
        for k in ("market_price", "low_price", "mid_price", "high_price"):
            r[k] = to_decimal(r[k])
    cambio = _rows(base / "cambio_diario" / g / "cambio.parquet")
    for r in cambio:
        r["cotacao_compra"] = to_decimal(r["cotacao_compra"])
        r["cotacao_venda"] = to_decimal(r["cotacao_venda"])
    cdi = _rows(base / "cdi_diario" / g / "cdi.parquet")
    for r in cdi:
        r["taxa_dia"] = to_decimal(r["taxa_dia"])
    return SilverData(
        produto=_rows(base / "produto" / g / "produto.parquet"),
        preco=preco,
        cambio=cambio,
        cdi=cdi,
        lacunas=_rows(base / "lacunas" / g / "lacunas.parquet"),
    )


def current_silver_dir(out_dir: Path) -> Path:
    pointer = out_dir / "CURRENT"
    if not pointer.is_file():
        raise GoldError(f"{pointer} não existe; rode rebuild-silver antes")
    return out_dir / f"build={pointer.read_text(encoding='utf-8').strip()}"


# Mercado: PTAX (ASOF) e CDI ---------------


@dataclass(frozen=True)
class Ptax:
    data_boletim: date
    compra: Decimal
    venda: Decimal


class Market:
    """PTAX de Fechamento por data (ASOF, nunca futura) e CDI publicado por data."""

    def __init__(self, cambio: list[dict[str, Any]], cdi: list[dict[str, Any]]):
        closing = [r for r in cambio if r.get("boletim", "Fechamento") == "Fechamento"]
        self._ptax = sorted(
            (Ptax(r["data"], r["cotacao_compra"], r["cotacao_venda"]) for r in closing),
            key=lambda p: p.data_boletim,
        )
        self.cdi: dict[date, Decimal] = {r["data"]: r["taxa_dia"] for r in cdi}

    def ptax(self, d: date) -> Ptax | None:
        found = None
        for p in self._ptax:
            if p.data_boletim > d:
                break
            found = p
        return found

    def tem_ptax(self, d: date) -> bool:
        return any(p.data_boletim == d for p in self._ptax)

    def fator_cdi(self, inicio: date, fim: date) -> tuple[Decimal, bool]:
        """∏(1 + taxa/100) das taxas publicadas em [inicio, fim) [D] L18.

        A taxa do dia d remunera de d ao dia seguinte; fins de semana não têm taxa. Devolve
        também se algum dia útil (seg–sex) do intervalo ficou sem taxa publicada (pendente).
        """
        fator, pendente = ONE, False
        for d in daterange(inicio, fim - timedelta(days=1)):
            taxa = self.cdi.get(d)
            if taxa is not None:
                fator *= ONE + taxa / 100
            elif d.weekday() < 5:
                pendente = True
        return fator, pendente


# Tabelas da gold ---------------


def tipo_produto(produto: dict[str, Any]) -> str:
    if produto.get("raridade") == CODE_CARD:
        return "code_card"
    return "carta" if produto.get("raridade") else "selado"


def dim_produto(silver: SilverData) -> list[dict[str, Any]]:
    return [
        {
            "product_id": p["product_id"],
            "nome": p["nome"],
            "tipo": tipo_produto(p),
            "raridade": p["raridade"],
            "numero": p["numero"],
            "image_url": p["image_url"],
            "url": p["url"],
        }
        for p in sorted(silver.produto, key=lambda p: p["product_id"])
    ]


def dim_data(market: Market, inicio: date, fim: date) -> list[dict[str, Any]]:
    return [
        {
            "data": d,
            "dia_semana": d.isoweekday(),
            "fim_de_semana": d.weekday() >= 5,
            "tem_ptax": market.tem_ptax(d),
            "tem_cdi": d in market.cdi,
        }
        for d in daterange(inicio, fim)
    ]


def fato_mercado_diario(market: Market, inicio: date, fim: date) -> list[dict[str, Any]]:
    rows = []
    for d in daterange(inicio, fim):
        p = market.ptax(d)
        rows.append(
            {
                "data": d,
                "ptax_compra": p.compra if p else None,
                "ptax_venda": p.venda if p else None,
                "data_boletim": p.data_boletim if p else None,
                "ptax_anterior": bool(p and p.data_boletim < d),
                "cdi_taxa_dia": market.cdi.get(d),
            }
        )
    return rows


def fato_preco_diario(silver: SilverData, market: Market) -> list[dict[str, Any]]:
    """Preço USD e BRL (`market_price × PTAX_venda`, P10) por produto, acabamento e data."""
    rows = []
    for r in sorted(silver.preco, key=lambda r: (r["data"], r["product_id"], r["acabamento"])):
        p = market.ptax(r["data"])
        usd = r["market_price"]
        rows.append(
            {
                "data": r["data"],
                "product_id": r["product_id"],
                "acabamento": r["acabamento"],
                "market_price_usd": usd,
                "ptax_venda": p.venda if p else None,
                "data_boletim": p.data_boletim if p else None,
                "ptax_anterior": bool(p and p.data_boletim < r["data"]),
                "market_price_brl": usd * p.venda if (p and usd is not None) else None,
                "sem_ptax": p is None,  # CA-09.3: BRL nulo marcado como lacuna, nunca estimado
                "chave_raw": r["chave_raw"],
            }
        )
    return rows


# Efeitos (RF-10) ---------------


@dataclass(frozen=True)
class Efeitos:
    r_usd: Decimal
    r_cambio: Decimal
    cruzado: Decimal
    r_brl: Decimal
    base_brl: Decimal

    @property
    def em_brl(self) -> tuple[Decimal, Decimal, Decimal, Decimal]:
        """Efeitos carta, câmbio, cruzado e total em R$ sobre o valor BRL inicial."""
        b = self.base_brl
        return b * self.r_usd, b * self.r_cambio, b * self.cruzado, b * self.r_brl


def efeitos(p0: Decimal, pn: Decimal, fx0: Decimal, fxn: Decimal) -> Efeitos:
    """Decomposição [D] P11: `r_brl = r_usd + r_cambio + r_usd · r_cambio`."""
    if p0 <= 0 or fx0 <= 0:
        raise GoldError("preço e câmbio iniciais precisam ser positivos")
    r_usd = pn / p0 - 1
    r_cambio = fxn / fx0 - 1
    cruzado = r_usd * r_cambio
    return Efeitos(r_usd, r_cambio, cruzado, r_usd + r_cambio + cruzado, p0 * fx0)


def fato_efeitos(precos: list[dict[str, Any]], d0: date, dn: date) -> list[dict[str, Any]]:
    """Efeitos por produto e acabamento entre D0 e DN, onde os dois preços BRL existem."""
    at = {
        (r["data"], r["product_id"], r["acabamento"]): r
        for r in precos
        if r["market_price_brl"] is not None
    }
    rows = []
    for (d, pid, acab), r0 in sorted(at.items()):
        rn = at.get((dn, pid, acab))
        if d != d0 or rn is None or r0["market_price_usd"] <= 0:
            continue
        e = efeitos(
            r0["market_price_usd"], rn["market_price_usd"], r0["ptax_venda"], rn["ptax_venda"]
        )
        carta, cambio, cruz, total = e.em_brl
        rows.append(
            {
                "product_id": pid,
                "acabamento": acab,
                "d0": d0,
                "dn": dn,
                "r_usd": e.r_usd,
                "r_cambio": e.r_cambio,
                "r_cruzado": e.cruzado,
                "r_brl": e.r_brl,
                "efeito_carta_brl": carta,
                "efeito_cambio_brl": cambio,
                "efeito_cruzado_brl": cruz,
                "variacao_brl": total,
            }
        )
    return rows


# Filtros das perguntas (RF-11) ---------------


def acima_do_corte(
    precos: list[dict[str, Any]], tipos: dict[int, str], data: date, limite_usd: Decimal
) -> list[dict[str, Any]]:
    """Linhas da data com `market_price_usd > limite` (estrito, P12), sem Code Card."""
    return [
        r
        for r in precos
        if r["data"] == data
        and tipos.get(r["product_id"]) != "code_card"
        and r["market_price_usd"] is not None
        and r["market_price_usd"] > limite_usd
    ]
