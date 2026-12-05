"""Gravação da `silver/` em Parquet e reconstrução com um comando (T-22).

Atende spec RF-07, RNF-04 e RNF-05.

- **Leitura de `raw/`:** `S3RawSource` só lista e lê (`list_objects_v2`, `get_object`)
  os três prefixos da coleção. Nenhum caminho deste módulo grava, copia ou apaga em `raw/`.
- **Build identificado pelo conteúdo:** o `build_id` é o hash das chaves e dos SHA-256 dos
  objetos brutos mais a versão das regras (`SILVER_RULES_VERSION`). O mesmo `raw/` gera o
  mesmo build, byte a byte (RNF-05); um `raw/` novo gera um build novo.
- **Layout (decisão confirmada em 2026-12-05):** `silver/<tabela>/group_id=24448/build=<id>/
  <tabela>.parquet`, mais o manifesto `silver/_builds/group_id=24448/build=<id>.json`, que é
  gravado **por último** e marca o build como completo.
- **Local, atômico:** o build é montado num diretório temporário e só então renomeado para
  `<out>/build=<id>/`; o ponteiro `<out>/CURRENT` é trocado no fim. Uma falha no meio deixa
  a silver anterior intacta.
- **Publicação no RustFS (opcional):** PUT condicional (`If-None-Match: *`, H22 confirmada)
  só em chaves sob `silver/`. Chave já existente não é sobrescrita: como a chave contém o
  `build_id`, o conteúdo esperado é o mesmo, e o SHA-256 é conferido.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import uuid
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq
from botocore.exceptions import ClientError

from pfl import GROUP_ID
from pfl.raw_layout import RawLayout, Source
from pfl.raw_writer import metadata_value
from pfl.silver_build import (
    SILVER_RULES_VERSION,
    TABLES,
    RawObject,
    SilverResult,
    build_silver,
)

SILVER_PREFIX = "silver/"
DEFAULT_OUT_DIR = Path(".pfl/silver")

_PRICE = pa.decimal128(18, 6)
SCHEMAS: dict[str, pa.Schema] = {
    "produtos": pa.schema(
        [
            ("data_referencia", pa.date32()),
            ("data_coleta", pa.date32()),
            ("product_id", pa.int64()),
            ("nome", pa.string()),
            ("nome_limpo", pa.string()),
            ("tipo", pa.string()),
            ("raridade", pa.string()),
            ("numero", pa.string()),
            ("image_url", pa.string()),
            ("url", pa.string()),
            ("category_id", pa.int64()),
            ("group_id", pa.int64()),
            ("modified_on", pa.string()),
            ("raw_key", pa.string()),
        ]
    ),
    "precos": pa.schema(
        [
            ("data_referencia", pa.date32()),
            ("data_coleta", pa.date32()),
            ("product_id", pa.int64()),
            ("sub_type_name", pa.string()),
            ("low_price", _PRICE),
            ("mid_price", _PRICE),
            ("high_price", _PRICE),
            ("market_price", _PRICE),
            ("direct_low_price", _PRICE),
            ("raw_key", pa.string()),
        ]
    ),
    "ptax": pa.schema(
        [
            ("data_referencia", pa.date32()),
            ("tipo_boletim", pa.string()),
            ("data_hora_cotacao", pa.string()),
            ("cotacao_compra", _PRICE),
            ("cotacao_venda", _PRICE),
            ("paridade_compra", _PRICE),
            ("paridade_venda", _PRICE),
            ("raw_key", pa.string()),
        ]
    ),
    "cdi": pa.schema(
        [
            ("data_referencia", pa.date32()),
            ("taxa_dia_pct", pa.decimal128(18, 8)),
            ("raw_key", pa.string()),
        ]
    ),
    "rejeicoes": pa.schema(
        [
            ("fonte", pa.string()),
            ("dataset", pa.string()),
            ("raw_key", pa.string()),
            ("indice", pa.int64()),
            ("motivo", pa.string()),
            ("registro", pa.string()),
        ]
    ),
    "lacunas": pa.schema(
        [
            ("fonte", pa.string()),
            ("data", pa.date32()),
            ("tipo", pa.string()),
            ("product_id", pa.int64()),
            ("detalhe", pa.string()),
            ("raw_key", pa.string()),
        ]
    ),
    "datas_referencia": pa.schema(
        [
            ("raw_key", pa.string()),
            ("fonte", pa.string()),
            ("dataset", pa.string()),
            ("data_coleta", pa.date32()),
            ("collected_at_utc", pa.string()),
            ("data_referencia", pa.date32()),
            ("regra", pa.string()),
            ("incerta", pa.bool_()),
            ("selecionado", pa.bool_()),
            ("motivo", pa.string()),
        ]
    ),
}
if set(SCHEMAS) != set(TABLES):  # guarda de desenvolvimento
    raise RuntimeError("SCHEMAS e TABLES da silver divergem")


class SilverWriteError(RuntimeError):
    """Falha ao gravar ou publicar a silver. A mensagem não contém credenciais."""


def table_key(table: str, build_id: str, group_id: int = GROUP_ID) -> str:
    return f"{SILVER_PREFIX}{table}/group_id={group_id}/build={build_id}/{table}.parquet"


def manifest_key(build_id: str, group_id: int = GROUP_ID) -> str:
    return f"{SILVER_PREFIX}_builds/group_id={group_id}/build={build_id}.json"


def to_parquet_bytes(table: str, rows: list[dict[str, Any]]) -> bytes:
    data = pa.Table.from_pylist(rows, schema=SCHEMAS[table])
    buffer = io.BytesIO()
    pq.write_table(data, buffer, compression="snappy")
    return buffer.getvalue()


def build_files(result: SilverResult, group_id: int = GROUP_ID) -> dict[str, bytes]:
    """Arquivos do build (chave → bytes), com o manifesto por último. Sem timestamps."""
    files: dict[str, bytes] = {}
    tables = {}
    for table in TABLES:
        body = to_parquet_bytes(table, result.tables[table])
        key = table_key(table, result.build_id, group_id)
        files[key] = body
        tables[table] = {
            "key": key,
            "rows": len(result.tables[table]),
            "sha256": hashlib.sha256(body).hexdigest(),
        }
    manifest = {
        "build_id": result.build_id,
        "group_id": group_id,
        "silver_rules_version": SILVER_RULES_VERSION,
        "inputs": [{"raw_key": k, "sha256": s} for k, s in result.inputs],
        "tables": tables,
        "lacunas_por_tipo": result.lacunas_por_tipo(),
    }
    files[manifest_key(result.build_id, group_id)] = (
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")
    return files


# Leitura de raw/ (somente leitura) -------------------------------------------------------


class S3RawSource:
    """Lê os objetos brutos da coleção. Só usa `list_objects_v2` e `get_object`."""

    def __init__(self, client: Any, bucket: str, layout: RawLayout):
        self._client = client
        self._bucket = bucket
        self._layout = layout

    def prefixes(self) -> list[str]:
        return [self._layout.source_prefix(source) for source in Source]

    def objects(self) -> list[RawObject]:
        result = []
        paginator = self._client.get_paginator("list_objects_v2")
        for prefix in self.prefixes():
            for page in paginator.paginate(Bucket=self._bucket, Prefix=prefix):
                for item in page.get("Contents", []):
                    obj = self._client.get_object(Bucket=self._bucket, Key=item["Key"])
                    meta = {k.lower(): v for k, v in (obj.get("Metadata") or {}).items()}
                    result.append(RawObject(item["Key"], obj["Body"].read(), meta))
        return result


# Gravação local atômica ------------------------------------------------------------------


@dataclass
class LocalWriteResult:
    path: Path
    status: str  # created | already_exists


def write_local(files: dict[str, bytes], build_id: str, out_dir: Path) -> LocalWriteResult:
    """Grava o build em `<out>/build=<id>/` de forma atômica e aponta `CURRENT` para ele."""
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / f"build={build_id}"
    if target.exists():
        for key, body in files.items():
            existing = target / key
            if not existing.is_file() or existing.read_bytes() != body:
                raise SilverWriteError(
                    f"build={build_id} já existe localmente com conteúdo diferente; "
                    "nada foi sobrescrito"
                )
        status = "already_exists"
    else:
        tmp = out_dir / f".tmp-build={build_id}-{uuid.uuid4().hex[:8]}"
        try:
            for key, body in files.items():
                path = tmp / key
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(body)
            os.replace(tmp, target)
        except BaseException:
            shutil.rmtree(tmp, ignore_errors=True)  # só o temporário desta execução
            raise
        status = "created"
    pointer_tmp = out_dir / f".CURRENT-{uuid.uuid4().hex[:8]}"
    pointer_tmp.write_text(build_id + "\n", encoding="utf-8")
    os.replace(pointer_tmp, out_dir / "CURRENT")
    return LocalWriteResult(target, status)


def current_build(out_dir: Path) -> str | None:
    pointer = out_dir / "CURRENT"
    return pointer.read_text(encoding="utf-8").strip() if pointer.exists() else None


# Publicação no RustFS --------------------------------------------------------------------


@dataclass
class PublishResult:
    created: list[str] = field(default_factory=list)
    already_exists: list[str] = field(default_factory=list)


class SilverPublisher:
    """Publica arquivos sob `silver/` com PUT condicional. Nunca sobrescreve nem apaga."""

    def __init__(self, client: Any, bucket: str):
        self._client = client
        self._bucket = bucket

    @staticmethod
    def validate_key(key: str) -> None:
        parts = key.split("/")
        if not key.startswith(SILVER_PREFIX) or "" in parts or "." in parts or ".." in parts:
            raise SilverWriteError(f"chave fora de {SILVER_PREFIX!r} ou inválida: {key!r}")

    def put_if_absent(self, key: str, body: bytes) -> str:
        self.validate_key(key)
        digest = hashlib.sha256(body).hexdigest()
        try:
            self._client.put_object(
                Bucket=self._bucket,
                Key=key,
                Body=body,
                Metadata={"sha256": digest},
                IfNoneMatch="*",
            )
            return "created"
        except ClientError as exc:
            code = str(exc.response.get("Error", {}).get("Code", ""))
            status = str(exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode", ""))
            if code not in {"PreconditionFailed", "412"} and status != "412":
                raise SilverWriteError(f"falha ao publicar {key}: {code or status}") from None
        head = self._client.head_object(Bucket=self._bucket, Key=key)
        if metadata_value(head, "sha256") != digest:
            raise SilverWriteError(
                f"{key} já existe no RustFS com conteúdo diferente; nada foi sobrescrito"
            )
        return "already_exists"

    def publish(self, files: dict[str, bytes], build_id: str) -> PublishResult:
        result = PublishResult()
        manifest = manifest_key(build_id)
        ordered = [k for k in files if k != manifest] + [manifest]  # manifesto por último
        for key in ordered:
            getattr(result, self.put_if_absent(key, files[key])).append(key)
        return result


# Reconstrução ----------------------------------------------------------------------------


@dataclass
class RebuildReport:
    result: SilverResult
    local: LocalWriteResult
    published: PublishResult | None


def rebuild_silver(
    objects: Iterable[RawObject],
    *,
    layout: RawLayout,
    out_dir: Path = DEFAULT_OUT_DIR,
    publisher: SilverPublisher | None = None,
) -> RebuildReport:
    """Reconstrói toda a silver a partir dos objetos de `raw/`, sem rede às fontes."""
    result = build_silver(objects, layout)
    files = build_files(result, layout.group_id)
    local = write_local(files, result.build_id, out_dir)
    published = publisher.publish(files, result.build_id) if publisher else None
    return RebuildReport(result, local, published)
