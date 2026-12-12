"""Artefato `gold_turma/carteira/` da coleção (T-38, preparação local).

Atende spec RF-18 (CA-18.1) e plano §4.6. Lê a gold local com DuckDB, monta o arquivo do
contrato da turma e o valida **antes** de qualquer publicação. `exportar` só grava no disco
local; `publicar` (subcomando `publish-gold-turma`, autorizado pela aluna em 2026-12-12)
envia o arquivo oficial já exportado para `gold_turma/carteira/group_id=24448/carteira.parquet`
no bucket configurado:

- revalida o arquivo contra o contrato antes de qualquer acesso à rede;
- grava só essa chave; nunca apaga, nunca toca `raw/` nem a sensibilidade 0,0;
- `PUT` com `If-None-Match: *` (criar); se já existe com o mesmo sha256, `unchanged`; se o
  conteúdo mudou (novo DN), substitui com `If-Match` no ETag lido, sem sobrescrever às cegas.

Contrato [D] L2 (spec RF-18): exatamente 6 colunas e tipos
`data DATE, group_id INTEGER, carteira VARCHAR, valor_brl DOUBLE, retorno_acumulado DOUBLE,
taxa_venda DOUBLE`; `retorno_acumulado = valor_brl / 1000 − 1`; cenário oficial
`taxa_venda = 0.15`. A sensibilidade `taxa_venda = 0.0` é gerada à parte, só para a gold
local e o dashboard.
"""

from __future__ import annotations

import hashlib
import io
import math
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
from botocore.exceptions import ClientError

from pfl import GROUP_ID
from pfl.carteiras import CARTEIRAS
from pfl.gold_io import table_path
from pfl.raw_writer import metadata_value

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


# Publicação no RustFS (T-38) ------------------------------------------------------------


class PublicacaoError(RuntimeError):
    """Falha ao publicar; nada foi sobrescrito sem condição."""


@dataclass
class Publicacao:
    status: str  # created | unchanged | replaced
    key: str
    linhas: int
    d0: object
    dn: object
    sha256: str


def _codigo(exc: ClientError) -> tuple[str, str]:
    code = str(exc.response.get("Error", {}).get("Code", ""))
    status = str(exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode", ""))
    return code, status


def _precondicao_falhou(exc: ClientError) -> bool:
    code, status = _codigo(exc)
    return code in {"PreconditionFailed", "412"} or status == "412"


def arquivo_oficial(export_dir: Path = DEFAULT_EXPORT_DIR) -> Path:
    return export_dir / CONTRACT_KEY


def validar_arquivo(path: Path) -> pa.Table:
    """Lê o Parquet exportado e exige o contrato oficial (0.15); senão `ContratoError`."""
    if not path.is_file():
        raise ContratoError(f"{path} não existe; rode export-gold-turma antes")
    table = pq.read_table(path)
    erros = validar(table, TAXA_OFICIAL)
    if erros:
        raise ContratoError("arquivo fora do contrato: " + "; ".join(erros))
    return table


def publicar(client, bucket: str, export_dir: Path = DEFAULT_EXPORT_DIR) -> Publicacao:
    """Publica o arquivo oficial exportado na chave do contrato (só ela)."""
    path = arquivo_oficial(export_dir)
    table = validar_arquivo(path)  # antes de qualquer rede
    body = path.read_bytes()
    digest = hashlib.sha256(body).hexdigest()
    datas = table.column("data").to_pylist()

    def resultado(status: str) -> Publicacao:
        return Publicacao(status, CONTRACT_KEY, table.num_rows, min(datas), max(datas), digest)

    def put(**condicao: str) -> None:
        client.put_object(
            Bucket=bucket,
            Key=CONTRACT_KEY,
            Body=body,
            Metadata={"sha256": digest},
            **condicao,
        )

    try:
        put(IfNoneMatch="*")
        return resultado("created")
    except ClientError as exc:
        if not _precondicao_falhou(exc):
            code, status = _codigo(exc)
            raise PublicacaoError(f"falha ao publicar {CONTRACT_KEY}: {code or status}") from None
    head = client.head_object(Bucket=bucket, Key=CONTRACT_KEY)
    if metadata_value(head, "sha256") == digest:
        return resultado("unchanged")
    etag = head.get("ETag")
    if not etag:
        raise PublicacaoError(f"{CONTRACT_KEY}: ETag ausente; nada foi sobrescrito")
    try:
        put(IfMatch=etag)
    except ClientError as exc:
        code, status = _codigo(exc)
        if _precondicao_falhou(exc):
            raise PublicacaoError(
                f"{CONTRACT_KEY} mudou durante a publicação (If-Match falhou); nada foi sobrescrito"
            ) from None
        if code == "NotImplemented" or status == "501":
            raise PublicacaoError(
                f"{CONTRACT_KEY}: o servidor não suporta If-Match; nada foi sobrescrito"
            ) from None
        raise PublicacaoError(f"falha ao substituir {CONTRACT_KEY}: {code or status}") from None
    return resultado("replaced")
