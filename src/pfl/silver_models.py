"""Modelos Pydantic da camada `silver/` (T-19; spec RF-06; plan.md E02, §4.3).

Cada modelo valida **um registro** da resposta bruta de uma fonte, usando só os campos
confirmados em docs/fontes.md (T-12). Campos desconhecidos são ignorados; campos usados
são validados. Um registro que falha vai para `rejeicoes` com o motivo (nunca é
descartado em silêncio).

Regras de valor:
- Preços e cotações são `Decimal` (o bruto é lido com `parse_float=Decimal`), com no
  máximo 6 casas; a taxa do CDI tem até 8 casas.
- Preço nulo na fonte continua `None` (NULL no Parquet), nunca zero (decisão P06).
- Preço negativo, identificador com tipo errado ou campo obrigatório ausente rejeitam
  o registro.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator

from pfl import GROUP_ID

TCGCSV_CATEGORY_POKEMON = 3  # [F] docs/fontes.md §1.2

Price = Annotated[Decimal, Field(ge=0, max_digits=18, decimal_places=6)]
Rate = Annotated[Decimal, Field(gt=0, max_digits=18, decimal_places=6)]

ProductKind = Literal["carta", "selado", "code_card", "outro"]
CODE_CARD_RARITY = "Code Card"  # [F] docs/fontes.md §1.5 (L15)


class _Model(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True)


class ExtendedDatum(_Model):
    name: str
    value: str | None = None


class TcgProduct(_Model):
    """Um item de `results` de `/tcgplayer/3/24448/products`."""

    productId: StrictInt = Field(gt=0)
    name: str = Field(min_length=1)
    cleanName: str | None = None
    imageUrl: str | None = None
    categoryId: StrictInt
    groupId: StrictInt
    url: str = Field(min_length=1)
    modifiedOn: str | None = None
    extendedData: list[ExtendedDatum] = Field(default_factory=list)

    @field_validator("groupId")
    @classmethod
    def _group_pfl(cls, v: int) -> int:
        if v != GROUP_ID:
            raise ValueError(f"groupId deve ser {GROUP_ID}")
        return v

    @field_validator("categoryId")
    @classmethod
    def _category_pokemon(cls, v: int) -> int:
        if v != TCGCSV_CATEGORY_POKEMON:
            raise ValueError(f"categoryId deve ser {TCGCSV_CATEGORY_POKEMON}")
        return v

    @field_validator("url", "imageUrl")
    @classmethod
    def _https(cls, v: str | None) -> str | None:
        if v is not None and not v.startswith("https://"):
            raise ValueError("deve começar com https://")
        return v

    def extended(self, name: str) -> str | None:
        for datum in self.extendedData:
            if datum.name == name:
                return datum.value
        return None

    @property
    def rarity(self) -> str | None:
        return self.extended("Rarity")

    @property
    def number(self) -> str | None:
        return self.extended("Number")

    @property
    def kind(self) -> ProductKind:
        """Tipo do produto (spec §0): Code Card, carta (com raridade) ou selado."""
        rarity, number = self.rarity, self.number
        if rarity == CODE_CARD_RARITY:
            return "code_card"
        if rarity:
            return "carta"
        if not number:
            return "selado"
        return "outro"


class TcgPrice(_Model):
    """Um item de `results` de `/tcgplayer/3/24448/prices` (chave: produto + subTypeName)."""

    productId: StrictInt = Field(gt=0)
    subTypeName: str = Field(min_length=1)
    lowPrice: Price | None = None
    midPrice: Price | None = None
    highPrice: Price | None = None
    marketPrice: Price | None = None  # referência (P06); nulo continua nulo
    directLowPrice: Price | None = None


class PtaxQuote(_Model):
    """Um item de `value` do recurso OData `CotacaoMoedaPeriodo` (docs/fontes.md §2.2)."""

    cotacaoCompra: Rate
    cotacaoVenda: Rate
    paridadeCompra: Rate | None = None
    paridadeVenda: Rate | None = None
    dataHoraCotacao: str = Field(min_length=10)
    tipoBoletim: str = Field(min_length=1)

    @field_validator("dataHoraCotacao")
    @classmethod
    def _timestamp(cls, v: str) -> str:
        datetime.fromisoformat(v[:19])  # "AAAA-MM-DD HH:MM:SS..." (horário de Brasília)
        return v

    @property
    def reference_date(self) -> date:
        return date.fromisoformat(self.dataHoraCotacao[:10])


class CdiRate(_Model):
    """Um item da resposta do SGS série 12 (docs/fontes.md §3.2).

    `valor` vem como texto e é % ao dia (decisão L18).
    """

    data: date
    valor: Annotated[Decimal, Field(ge=0, max_digits=18, decimal_places=8)]

    @field_validator("data", mode="before")
    @classmethod
    def _br_date(cls, v: object) -> object:
        if isinstance(v, str):
            try:
                return datetime.strptime(v, "%d/%m/%Y").date()
            except ValueError as exc:
                raise ValueError("data deve estar em DD/MM/AAAA") from exc
        return v

    @field_validator("valor", mode="before")
    @classmethod
    def _text_rate(cls, v: object) -> object:
        if isinstance(v, str):
            try:
                return Decimal(v.strip())
            except InvalidOperation as exc:
                raise ValueError("valor deve ser numérico") from exc
        return v
