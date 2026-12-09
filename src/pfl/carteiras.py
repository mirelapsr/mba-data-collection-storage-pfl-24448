"""Simulação das 5 carteiras de R$ 1.000,00 a partir do D0 (T-27 a T-33).

Atende spec RF-15 a RF-18 e plano §4.5. Lê só a gold montada em memória (pfl.gold); sem
rede e sem escrita remota.

- **Compra em D0** pela PTAX de **venda**, sem taxa [D] P09, P10. A sobra vai para o caixa.
- **Caixa** rende 100% do CDI, composto só nos dias com taxa publicada [D] L18.
- **Avaliação diária** de cartas e selados: `unidades × market_price × (1 − taxa_venda) ×
  PTAX_compra`; item sem preço no dia usa o último preço observado, com a marca
  `carry_forward` [D] P06. `dolar` e `cdi` são isentas da taxa [D] P09.
- **Cenários:** `taxa_venda` do parâmetro (`SALE_FEE_RATE`, oficial 0,15) e 0,0 (RF-17).
- **ADRs:** o fallback do `selado` exige o ADR-008 aprovado (CA-15.3); a `propria` exige o
  ADR-009 aprovado e, sem ele, fica "bloqueada: ADR ausente" (CA-16.1).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_DOWN, ROUND_FLOOR, Decimal
from pathlib import Path
from typing import Any

from pfl import GROUP_ID
from pfl.gold import GoldError, Market, daterange

CAPITAL = Decimal("1000.00")
CENT = Decimal("0.01")
CARTEIRAS = ("selado", "cesta_raras", "propria", "dolar", "cdi")
BOOSTER_BOX_ID = 654137  # "Phantasmal Flames Booster Box" [F] L20
CESTA_TAMANHO = 10
CESTA_VALOR = Decimal("100.00")
# Cartas prioridade da carteira `propria` (ADR-009): número impresso e nome base.
CARTAS_PRIORIDADE: tuple[tuple[str, str], ...] = (
    ("125/094", "Mega Charizard X ex"),
    ("130/094", "Mega Charizard X ex"),
    ("109/094", "Mega Charizard X ex"),
    ("103/094", "Toxtricity"),
    ("096/094", "Nymble"),
    ("100/094", "Zacian"),
)
STATUS_OK = "ok"
STATUS_BLOQUEADA = "bloqueada: ADR ausente"
_STATUS_MARK = "**Status:** Aprovado"


class CarteiraError(GoldError):
    """Regra de carteira impossível de aplicar sem decisão documentada."""


def adr_aprovado(repo_root: Path, numero: str) -> bool:
    """Há `docs/adr/<numero>-*.md` com a linha `**Status:** Aprovado`?"""
    for path in sorted((repo_root / "docs" / "adr").glob(f"{numero}-*.md")):
        lines = path.read_text(encoding="utf-8").splitlines()
        if any(line.strip().startswith(_STATUS_MARK) for line in lines):
            return True
    return False


def _floor_units(valor: Decimal, preco: Decimal) -> int:
    return int((valor / preco).to_integral_value(rounding=ROUND_FLOOR))


# Alocação em D0 ---------------


@dataclass(frozen=True)
class Posicao:
    product_id: int
    acabamento: str
    unidades: int
    preco_usd_d0: Decimal
    preco_brl_d0: Decimal

    @property
    def custo_brl(self) -> Decimal:
        return self.unidades * self.preco_brl_d0


@dataclass
class Alocacao:
    carteira: str
    regra: str
    adr: str | None
    status: str = STATUS_OK
    posicoes: list[Posicao] = field(default_factory=list)
    usd: Decimal = Decimal(0)  # só na carteira `dolar`
    caixa_inicial: Decimal = CAPITAL
    fallback_usado: bool = False
    detalhe: str = ""
    isenta_taxa: bool = False


@dataclass(frozen=True)
class ItemD0:
    """Um par produto + acabamento com preço válido em D0."""

    product_id: int
    acabamento: str
    tipo: str
    nome: str
    numero: str | None
    preco_usd: Decimal
    preco_brl: Decimal


def itens_d0(
    precos: list[dict[str, Any]], produtos: list[dict[str, Any]], d0: date
) -> list[ItemD0]:
    """Pares com `market_price` e preço BRL válidos em D0 (gold `fato_preco_diario`)."""
    prod = {p["product_id"]: p for p in produtos}
    items = []
    for r in precos:
        if r["data"] != d0 or r["market_price_brl"] is None or r["market_price_usd"] <= 0:
            continue
        p = prod.get(r["product_id"])
        if p is None:
            continue
        items.append(
            ItemD0(
                r["product_id"],
                r["acabamento"],
                p["tipo"],
                p["nome"],
                p["numero"],
                r["market_price_usd"],
                r["market_price_brl"],
            )
        )
    return sorted(items, key=lambda i: (i.product_id, i.acabamento))


def _posicao(item: ItemD0, unidades: int) -> Posicao:
    return Posicao(item.product_id, item.acabamento, unidades, item.preco_usd, item.preco_brl)


def alocar_selado(itens: list[ItemD0], adr008: bool) -> Alocacao:
    """Booster box em unidades inteiras (CA-15.2) ou fallback do ADR-008 (CA-15.3)."""
    aloc = Alocacao("selado", "booster box 654137 em unidades inteiras", "ADR-008")
    box = [i for i in itens if i.product_id == BOOSTER_BOX_ID]
    if box and box[0].preco_brl <= CAPITAL:
        alvo = box[0]
        aloc.detalhe = "booster box comprada"
    else:
        motivo = (
            "booster box sem preço válido em D0"
            if not box
            else f"booster box custa R$ {box[0].preco_brl:.2f} em D0, acima de R$ 1.000,00"
        )
        if not adr008:
            raise CarteiraError(f"fallback requer ADR-008 ({motivo})")
        elegiveis = [i for i in itens if i.tipo == "selado" and i.preco_brl <= CAPITAL]
        if not elegiveis:
            raise CarteiraError(f"ADR-008: nenhum selado elegível cabe em R$ 1.000,00 ({motivo})")
        # ADR-008: o selado elegível de maior valor em D0; desempate por productId e acabamento.
        alvo = sorted(elegiveis, key=lambda i: (-i.preco_brl, i.product_id, i.acabamento))[0]
        aloc.fallback_usado = True
        aloc.detalhe = f"fallback ADR-008: {motivo}; comprado {alvo.nome} ({alvo.product_id})"
    unidades = _floor_units(CAPITAL, alvo.preco_brl)
    aloc.posicoes = [_posicao(alvo, unidades)]
    aloc.caixa_inicial = CAPITAL - aloc.posicoes[0].custo_brl
    return aloc


def alocar_cesta_raras(itens: list[ItemD0]) -> Alocacao:
    """R$ 100,00 em cada uma das 10 cartas de maior `market_price` em D0 [D] P08."""
    aloc = Alocacao("cesta_raras", "10 cartas de maior market_price em D0, R$ 100 cada", "ADR-010")
    cartas = sorted(
        (i for i in itens if i.tipo == "carta"),
        key=lambda i: (-i.preco_usd, i.product_id, i.acabamento),
    )[:CESTA_TAMANHO]
    if len(cartas) < CESTA_TAMANHO:
        raise CarteiraError(f"cesta_raras precisa de {CESTA_TAMANHO} cartas com preço em D0")
    aloc.posicoes = [_posicao(i, _floor_units(CESTA_VALOR, i.preco_brl)) for i in cartas]
    aloc.caixa_inicial = CAPITAL - sum((p.custo_brl for p in aloc.posicoes), Decimal(0))
    aloc.detalhe = "sem rebalanceamento"
    return aloc


def mapear_prioridade(itens: list[ItemD0]) -> list[tuple[str, str, ItemD0 | None]]:
    """Cada carta prioridade → o par elegível em D0 (sem Code Card, com preço válido).

    Mapeia pelo número impresso e pelo início do nome. Com várias variações ou acabamentos,
    fica o primeiro por `productId` e `subTypeName` crescentes (ADR-009).
    """
    result = []
    for numero, nome in CARTAS_PRIORIDADE:
        candidatos = [
            i for i in itens if i.tipo == "carta" and i.numero == numero and i.nome.startswith(nome)
        ]
        result.append((numero, nome, candidatos[0] if candidatos else None))
    return result


def alocar_propria(itens: list[ItemD0], adr009: bool) -> Alocacao:
    """Cartas prioridade da PFL com cota igual, unidades inteiras e sem rebalanceamento."""
    aloc = Alocacao("propria", "cartas prioridade PFL com cota igual (ADR-009)", "ADR-009")
    if not adr009:
        aloc.status = STATUS_BLOQUEADA
        aloc.caixa_inicial = Decimal(0)
        aloc.detalhe = "ADR-009 aprovado não encontrado em docs/adr/"
        return aloc
    mapa = mapear_prioridade(itens)
    elegiveis = [item for _, _, item in mapa if item is not None]
    if not elegiveis:
        raise CarteiraError("ADR-009: nenhuma carta prioridade elegível em D0")
    cota = (CAPITAL / len(elegiveis)).quantize(CENT, rounding=ROUND_DOWN)
    aloc.posicoes = [_posicao(i, _floor_units(cota, i.preco_brl)) for i in elegiveis]
    aloc.caixa_inicial = CAPITAL - sum((p.custo_brl for p in aloc.posicoes), Decimal(0))
    fora = [f"{n} {num}" for num, n, item in mapa if item is None]
    aloc.detalhe = f"{len(elegiveis)} cartas elegíveis, cota R$ {cota}" + (
        f"; sem preço válido em D0: {', '.join(fora)}" if fora else ""
    )
    return aloc


def alocar_dolar(ptax_venda_d0: Decimal) -> Alocacao:
    """R$ 1.000 em USD pela PTAX de venda de D0, em centavos de dólar [D] P09, P10."""
    aloc = Alocacao("dolar", "USD pela PTAX de venda em D0, avaliado pela de compra", None)
    aloc.usd = (CAPITAL / ptax_venda_d0).quantize(CENT, rounding=ROUND_DOWN)
    aloc.caixa_inicial = CAPITAL - aloc.usd * ptax_venda_d0
    aloc.isenta_taxa = True
    return aloc


def alocar_cdi() -> Alocacao:
    aloc = Alocacao("cdi", "R$ 1.000 rendendo 100% do CDI em dias úteis", None)
    aloc.isenta_taxa = True
    return aloc


# Avaliação diária ---------------


class Precos:
    """Último `market_price` USD observado até a data (carry-forward, P06)."""

    def __init__(self, precos: list[dict[str, Any]]):
        self._by_key: dict[tuple[int, str], list[tuple[date, Decimal]]] = {}
        for r in sorted(precos, key=lambda r: r["data"]):
            if r["market_price_usd"] is not None:
                key = (r["product_id"], r["acabamento"])
                self._by_key.setdefault(key, []).append((r["data"], r["market_price_usd"]))

    def em(self, product_id: int, acabamento: str, d: date) -> tuple[Decimal | None, bool]:
        found = None
        for data, preco in self._by_key.get((product_id, acabamento), []):
            if data > d:
                break
            found = (data, preco)
        if found is None:
            return None, False
        return found[1], found[0] < d


def avaliar(
    aloc: Alocacao,
    market: Market,
    precos: Precos,
    d0: date,
    dn: date,
    taxa_venda: Decimal,
) -> list[dict[str, Any]]:
    """Série diária de D0 a DN de uma carteira num cenário de taxa."""
    if aloc.status != STATUS_OK:
        return []
    taxa = Decimal(0) if aloc.isenta_taxa else taxa_venda
    rows = []
    for d in daterange(d0, dn):
        ptax = market.ptax(d)
        if ptax is None:
            raise GoldError(f"sem PTAX de Fechamento em {d} nem antes")
        fator, cdi_pendente = market.fator_cdi(d0, d)
        caixa = aloc.caixa_inicial * fator
        ativos = aloc.usd * ptax.compra
        carry = False
        for pos in aloc.posicoes:
            preco, cf = precos.em(pos.product_id, pos.acabamento, d)
            if preco is None:
                raise GoldError(f"sem preço observado de {pos.product_id} até {d}")
            carry = carry or cf
            ativos += pos.unidades * preco * (1 - taxa) * ptax.compra
        total = caixa + ativos
        rows.append(
            {
                "data": d,
                "carteira": aloc.carteira,
                "taxa_venda": taxa_venda,
                "valor_ativos_brl": ativos,
                "caixa_brl": caixa,
                "valor_brl": total,
                "retorno_acumulado": total / CAPITAL - 1,
                "carry_forward": carry,
                "ptax_anterior": ptax.data_boletim < d,
                "cdi_pendente": cdi_pendente,
                "fallback_usado": aloc.fallback_usado,
            }
        )
    return rows


@dataclass
class Simulacao:
    d0: date
    dn: date
    alocacoes: list[Alocacao]
    diario: list[dict[str, Any]]

    def dim_carteira(self) -> list[dict[str, Any]]:
        return [
            {
                "carteira": a.carteira,
                "regra": a.regra,
                "adr": a.adr,
                "status": a.status,
                "fallback_usado": a.fallback_usado,
                "caixa_inicial_brl": a.caixa_inicial,
                "detalhe": a.detalhe,
            }
            for a in self.alocacoes
        ]

    def fato_alocacao(self) -> list[dict[str, Any]]:
        return [
            {
                "carteira": a.carteira,
                "d0": self.d0,
                "product_id": p.product_id,
                "acabamento": p.acabamento,
                "unidades": p.unidades,
                "preco_usd_d0": p.preco_usd_d0,
                "preco_brl_d0": p.preco_brl_d0,
                "custo_brl": p.custo_brl,
            }
            for a in self.alocacoes
            for p in a.posicoes
        ]

    def gold_turma(self, taxa_oficial: Decimal) -> list[dict[str, Any]]:
        """Contrato RF-18: 6 colunas, cenário oficial de taxa."""
        return [
            {
                "data": r["data"],
                "group_id": GROUP_ID,
                "carteira": r["carteira"],
                "valor_brl": float(r["valor_brl"]),
                "retorno_acumulado": float(r["valor_brl"]) / 1000.0 - 1,
                "taxa_venda": float(r["taxa_venda"]),
            }
            for r in self.diario
            if r["taxa_venda"] == taxa_oficial
        ]


def simular(
    precos: list[dict[str, Any]],
    produtos: list[dict[str, Any]],
    market: Market,
    *,
    taxa_venda: Decimal,
    repo_root: Path,
    d0: date | None = None,
    dn: date | None = None,
    adr_check: Callable[[Path, str], bool] = adr_aprovado,
) -> Simulacao:
    """Monta as 5 carteiras em D0 e avalia de D0 a DN nos cenários `taxa_venda` e 0,0."""
    datas = sorted({r["data"] for r in precos if r["market_price_usd"] is not None})
    if not datas:
        raise GoldError("sem preços válidos: D0 e DN não podem ser derivados")
    d0 = d0 or datas[0]  # [D] P07: primeira data de referência com preços
    dn = dn or datas[-1]
    if dn < d0:
        raise GoldError("DN anterior a D0")
    ptax0 = market.ptax(d0)
    if ptax0 is None:
        raise GoldError(f"sem PTAX de Fechamento em {d0} nem antes: compra em D0 impossível")
    itens = itens_d0(precos, produtos, d0)
    alocacoes = [
        alocar_selado(itens, adr_check(repo_root, "ADR-008")),
        alocar_cesta_raras(itens),
        alocar_propria(itens, adr_check(repo_root, "ADR-009")),
        alocar_dolar(ptax0.venda),
        alocar_cdi(),
    ]
    indice = Precos(precos)
    diario = []
    for taxa in dict.fromkeys((taxa_venda, Decimal(0))):  # sem cenário repetido
        for aloc in alocacoes:
            diario.extend(avaliar(aloc, market, indice, d0, dn, taxa))
    return Simulacao(d0, dn, alocacoes, diario)
