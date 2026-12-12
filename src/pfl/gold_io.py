"""Montagem e gravação local da `gold/` (T-23 a T-33), sem rede e sem escrita remota.

`build-gold` lê a silver local (`.pfl/silver/CURRENT`), monta o esquema estrela e as
carteiras e grava Parquet em `<out>/<tabela>/group_id=24448/<tabela>.parquet`, de forma
atômica (diretório temporário + troca no fim). A publicação em `gold/` e em
`gold_turma/carteira/` no RustFS fica para uma tarefa com gate próprio.
"""

from __future__ import annotations

import io
import os
import shutil
import uuid
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_EVEN, Decimal
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

from pfl import GROUP_ID
from pfl.carteiras import Simulacao, simular
from pfl.gold import (
    Market,
    SilverData,
    dim_data,
    dim_produto,
    fato_efeitos,
    fato_mercado_diario,
    fato_preco_diario,
)

DEFAULT_GOLD_DIR = Path(".pfl/gold")

_MONEY = pa.decimal128(20, 6)
_RATE = pa.decimal128(20, 10)
_DATE = pa.date32()
_ID = pa.int32()
_S = pa.string()
_B = pa.bool_()

SCHEMAS: dict[str, pa.Schema] = {
    "dim_produto": pa.schema(
        [
            ("product_id", _ID),
            ("nome", _S),
            ("tipo", _S),
            ("raridade", _S),
            ("numero", _S),
            ("image_url", _S),
            ("url", _S),
        ]
    ),
    "dim_data": pa.schema(
        [
            ("data", _DATE),
            ("dia_semana", pa.int8()),
            ("fim_de_semana", _B),
            ("tem_ptax", _B),
            ("tem_cdi", _B),
        ]
    ),
    "fato_mercado_diario": pa.schema(
        [
            ("data", _DATE),
            ("ptax_compra", _MONEY),
            ("ptax_venda", _MONEY),
            ("data_boletim", _DATE),
            ("ptax_anterior", _B),
            ("cdi_taxa_dia", _RATE),
        ]
    ),
    "fato_preco_diario": pa.schema(
        [
            ("data", _DATE),
            ("product_id", _ID),
            ("acabamento", _S),
            ("market_price_usd", _MONEY),
            ("ptax_venda", _MONEY),
            ("data_boletim", _DATE),
            ("ptax_anterior", _B),
            ("market_price_brl", _MONEY),
            ("sem_ptax", _B),
            ("chave_raw", _S),
        ]
    ),
    "fato_efeitos": pa.schema(
        [
            ("product_id", _ID),
            ("acabamento", _S),
            ("d0", _DATE),
            ("dn", _DATE),
            ("r_usd", _RATE),
            ("r_cambio", _RATE),
            ("r_cruzado", _RATE),
            ("r_brl", _RATE),
            ("efeito_carta_brl", _MONEY),
            ("efeito_cambio_brl", _MONEY),
            ("efeito_cruzado_brl", _MONEY),
            ("variacao_brl", _MONEY),
        ]
    ),
    "dim_carteira": pa.schema(
        [
            ("carteira", _S),
            ("regra", _S),
            ("adr", _S),
            ("status", _S),
            ("fallback_usado", _B),
            ("caixa_inicial_brl", _MONEY),
            ("detalhe", _S),
        ]
    ),
    "fato_alocacao": pa.schema(
        [
            ("carteira", _S),
            ("d0", _DATE),
            ("product_id", _ID),
            ("acabamento", _S),
            ("unidades", pa.int32()),
            ("preco_usd_d0", _MONEY),
            ("preco_brl_d0", _MONEY),
            ("custo_brl", _MONEY),
        ]
    ),
    "fato_carteira_diaria": pa.schema(
        [
            ("data", _DATE),
            ("carteira", _S),
            ("taxa_venda", _RATE),
            ("valor_ativos_brl", _MONEY),
            ("caixa_brl", _MONEY),
            ("valor_brl", _MONEY),
            ("retorno_acumulado", _RATE),
            ("carry_forward", _B),
            ("ptax_anterior", _B),
            ("cdi_pendente", _B),
            ("fallback_usado", _B),
        ]
    ),
    # Prévia local do contrato da turma (RF-18); a publicação tem gate próprio.
    "carteira_turma": pa.schema(
        [
            ("data", _DATE),
            ("group_id", pa.int32()),
            ("carteira", _S),
            ("valor_brl", pa.float64()),
            ("retorno_acumulado", pa.float64()),
            ("taxa_venda", pa.float64()),
        ]
    ),
}


def _fit(rows: list[dict[str, Any]], schema: pa.Schema) -> list[dict[str, Any]]:
    """Arredonda cada Decimal à escala da coluna (meio-par), para gravar sem perda oculta."""
    scales = {f.name: f.type.scale for f in schema if pa.types.is_decimal(f.type)}
    out = []
    for row in rows:
        fixed = dict(row)
        for name, scale in scales.items():
            v = fixed.get(name)
            if isinstance(v, Decimal):
                fixed[name] = v.quantize(Decimal(1).scaleb(-scale), rounding=ROUND_HALF_EVEN)
        out.append(fixed)
    return out


def to_parquet_bytes(table: str, rows: list[dict[str, Any]]) -> bytes:
    schema = SCHEMAS[table]
    data = pa.Table.from_pylist(_fit(rows, schema), schema=schema)
    buffer = io.BytesIO()
    pq.write_table(data, buffer, compression="snappy")
    return buffer.getvalue()


@dataclass
class GoldResult:
    tables: dict[str, list[dict[str, Any]]]
    simulacao: Simulacao

    def counts(self) -> dict[str, int]:
        return {name: len(rows) for name, rows in self.tables.items()}


def build_gold(
    silver: SilverData,
    *,
    taxa_venda: Decimal,
    repo_root: Path,
    d0: date | None = None,
    dn: date | None = None,
) -> GoldResult:
    market = Market(silver.cambio, silver.cdi)
    produtos = dim_produto(silver)
    precos = fato_preco_diario(silver, market)
    sim = simular(
        precos, produtos, market, taxa_venda=taxa_venda, repo_root=repo_root, d0=d0, dn=dn
    )
    tables = {
        "dim_produto": produtos,
        "dim_data": dim_data(market, sim.d0, sim.dn),
        "fato_mercado_diario": fato_mercado_diario(market, sim.d0, sim.dn),
        "fato_preco_diario": precos,
        "fato_efeitos": fato_efeitos(precos, sim.d0, sim.dn),
        "dim_carteira": sim.dim_carteira(),
        "fato_alocacao": sim.fato_alocacao(),
        "fato_carteira_diaria": sim.diario,
        "carteira_turma": sim.gold_turma(taxa_venda),
    }
    return GoldResult(tables, sim)


def table_path(out_dir: Path, table: str, group_id: int = GROUP_ID) -> Path:
    return out_dir / table / f"group_id={group_id}" / f"{table}.parquet"


def write_local(result: GoldResult, out_dir: Path) -> Path:
    """Grava todas as tabelas num temporário e troca o diretório da gold no fim."""
    out_dir.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_dir.parent / f".tmp-{out_dir.name}-{uuid.uuid4().hex[:8]}"
    old = out_dir.parent / f".old-{out_dir.name}-{uuid.uuid4().hex[:8]}"
    try:
        for table, rows in result.tables.items():
            path = table_path(tmp, table)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(to_parquet_bytes(table, rows))
        if out_dir.exists():
            os.replace(out_dir, old)
        os.replace(tmp, out_dir)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)  # só o temporário desta execução
        if old.exists() and not out_dir.exists():
            os.replace(old, out_dir)
        raise
    shutil.rmtree(old, ignore_errors=True)  # gold local anterior (derivada, reconstruível)
    return out_dir
