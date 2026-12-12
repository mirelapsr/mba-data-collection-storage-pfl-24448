"""Artefato `gold_turma/carteira/` da coleção (T-38, preparação local).

Atende spec RF-18 (CA-18.1) e plano §4.6. Lê a gold local com DuckDB, monta o arquivo do
contrato da turma e o valida **antes** de qualquer publicação. Este módulo só grava no
disco local; a publicação no RustFS (`gold_turma/carteira/group_id=24448/carteira.parquet`
no bucket `tcg`) depende de um gate com autorização explícita da aluna.

Contrato [D] L2 (spec RF-18): exatamente 6 colunas e tipos
`data DATE, group_id INTEGER, carteira VARCHAR, valor_brl DOUBLE, retorno_acumulado DOUBLE,
taxa_venda DOUBLE`; `retorno_acumulado = valor_brl / 1000 − 1`; cenário oficial
`taxa_venda = 0.15`. A sensibilidade `taxa_venda = 0.0` é gerada à parte, só para a gold
local e o dashboard.
"""

from __future__ import annotations

import io
import math
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq

from pfl import GROUP_ID
from pfl.carteiras import CARTEIRAS
from pfl.gold_io import table_path

CONTRACT_KEY = f"gold_turma/carteira/group_id={GROUP_ID}/carteira.parquet"
TAXA_OFICIAL = Decimal("0.15")
TAXA_SENSIBILIDADE = Decimal("0.0")
CONTRACT_SCHEMA = pa.schema(
    [
        ("data", pa.date32()),
        ("group_id", pa.int32()),
        ("carteira", pa.string()),
        ("valor_brl", pa.float64()),
        ("retorno_acumulado", pa.float64()),
        ("taxa_venda", pa.float64()),
    ]
)
DEFAULT_EXPORT_DIR = Path(".pfl/export")


class ContratoError(RuntimeError):
    """O arquivo não atende ao contrato da turma; nada é gravado nem publicado."""


def carteira_table(gold_dir: Path, taxa_venda: Decimal) -> pa.Table:
    """Linhas do contrato para um cenário de taxa, lidas da gold local pelo DuckDB."""
    fato = table_path(gold_dir, "fato_carteira_diaria")
    if not fato.is_file():
        raise ContratoError(f"{fato} não existe; rode build-gold antes")
    con = duckdb.connect()
    table = con.sql(
        """
        SELECT data,
               CAST(? AS INTEGER) AS group_id,
               carteira,
               CAST(valor_brl AS DOUBLE) AS valor_brl,
               CAST(valor_brl AS DOUBLE) / 1000.0 - 1 AS retorno_acumulado,
               CAST(taxa_venda AS DOUBLE) AS taxa_venda
        FROM read_parquet(?)
        WHERE taxa_venda = CAST(? AS DECIMAL(20, 10))
        ORDER BY carteira, data
        """,
        params=[GROUP_ID, fato.as_posix(), str(taxa_venda)],
    ).to_arrow_table()
    return table.cast(CONTRACT_SCHEMA)


def validar(table: pa.Table, taxa_venda: Decimal) -> list[str]:
    """Erros de contrato (lista vazia = válido). CA-18.1."""
    erros = []
    if table.schema != CONTRACT_SCHEMA:
        erros.append(f"colunas/tipos diferentes do contrato: {table.schema}")
        return erros
    if table.num_rows == 0:
        return ["arquivo vazio"]
    rows = table.to_pylist()
    if any(v is None for r in rows for v in r.values()):
        erros.append("há valores nulos")
    if {r["group_id"] for r in rows} != {GROUP_ID}:
        erros.append(f"group_id diferente de {GROUP_ID}")
    carteiras = {r["carteira"] for r in rows}
    if carteiras != set(CARTEIRAS):
        erros.append(f"carteiras esperadas {sorted(CARTEIRAS)}, encontradas {sorted(carteiras)}")
    if {r["taxa_venda"] for r in rows} != {float(taxa_venda)}:
        erros.append(f"taxa_venda diferente de {taxa_venda}")
    for r in rows:
        if r["valor_brl"] is not None and r["retorno_acumulado"] is not None:
            esperado = r["valor_brl"] / 1000.0 - 1
            if not math.isclose(r["retorno_acumulado"], esperado, rel_tol=0, abs_tol=1e-12):
                erros.append(f"retorno_acumulado incoerente em {r['carteira']} {r['data']}")
                break
    chaves = [(r["carteira"], r["data"]) for r in rows]
    if len(chaves) != len(set(chaves)):
        erros.append("(carteira, data) repetidos")
    datas = {c: sorted(d for k, d in chaves if k == c) for c in carteiras}
    if len({(v[0], v[-1], len(v)) for v in datas.values()}) > 1:
        erros.append("as carteiras não cobrem o mesmo período D0..DN")
    return erros


def to_parquet_bytes(table: pa.Table) -> bytes:
    buffer = io.BytesIO()
    pq.write_table(table, buffer, compression="snappy")
    return buffer.getvalue()


@dataclass
class Exportacao:
    oficial: Path
    sensibilidade: Path
    linhas: int
    d0: object
    dn: object


def exportar(gold_dir: Path, out_dir: Path = DEFAULT_EXPORT_DIR) -> Exportacao:
    """Gera e valida o contrato oficial (0.15) e a sensibilidade (0.0), só no disco local.

    - oficial: `<out>/gold_turma/carteira/group_id=24448/carteira.parquet` (a mesma chave
      que será publicada no RustFS depois do gate);
    - sensibilidade: `<out>/gold_local/carteira_sensibilidade/group_id=24448/
      taxa_venda=0.0/carteira.parquet` (nunca vai para `gold_turma/`).
    """
    oficial = carteira_table(gold_dir, TAXA_OFICIAL)
    sensibilidade = carteira_table(gold_dir, TAXA_SENSIBILIDADE)
    for nome, table, taxa in (
        ("oficial", oficial, TAXA_OFICIAL),
        ("sensibilidade", sensibilidade, TAXA_SENSIBILIDADE),
    ):
        erros = validar(table, taxa)
        if erros:
            raise ContratoError(f"contrato {nome} inválido: " + "; ".join(erros))
    paths = (
        out_dir / CONTRACT_KEY,
        out_dir
        / "gold_local"
        / "carteira_sensibilidade"
        / f"group_id={GROUP_ID}"
        / "taxa_venda=0.0"
        / "carteira.parquet",
    )
    for path, table in zip(paths, (oficial, sensibilidade), strict=True):
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".parquet.tmp")
        tmp.write_bytes(to_parquet_bytes(table))
        tmp.replace(path)
    datas = oficial.column("data").to_pylist()
    return Exportacao(paths[0], paths[1], oficial.num_rows, min(datas), max(datas))
