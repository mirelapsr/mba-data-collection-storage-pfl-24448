"""Gravação da `silver/` em Parquet e reconstrução com um comando (T-22).

Atende spec RF-07, RNF-04 e RNF-05.

- **Leitura de `raw/`:** `S3RawSource` só lista e lê (`list_objects_v2`, `get_object`)
  os três prefixos da coleção. Nenhum caminho deste módulo grava, copia ou apaga em `raw/`.
- **Padrão da turma (decisão de 2026-12-08):** tabelas `produto`, `preco_diario`
  (particionada por `data=AAAA-MM-DD`), `cambio_diario`, `cdi_diario`, `colecao` e
  `quarentena` sob `silver/<tabela>/group_id=24448/`, com os tipos observados na silver
  dos colegas (ids int32, preços double, `data_hora_cotacao` timestamp[us]). As tabelas de
  auditoria `lacunas` e `datas_referencia` seguem o mesmo layout.
- **Build identificado pelo conteúdo:** o `build_id` é o hash das chaves e dos SHA-256 dos
  objetos brutos mais a versão das regras. O mesmo `raw/` gera os mesmos bytes (RNF-05).
  O manifesto do build (entradas, contagens, SHA-256) fica **só no diretório local**.
- **Local, atômico:** o build é montado num diretório temporário e renomeado para
  `<out>/build=<id>/`; o ponteiro `<out>/CURRENT` é trocado no fim.
- **Publicação no RustFS (opcional), só em `silver/<tabela>/group_id=24448/`:**
  1. `PUT` com `If-None-Match: *` cria a chave nova;
  2. se a chave existe com o mesmo SHA-256, nada é gravado (`unchanged`);
  3. se existe com outro conteúdo, é substituída com `If-Match: <ETag lido>` (decisão da
     aluna, 2026-12-08). Uma mudança concorrente (412) ou um servidor sem suporte a
     `If-Match` interrompe a publicação **sem sobrescrever**. Nada é apagado.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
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
    CLASS_TABLES,
    SILVER_RULES_VERSION,
    RawObject,
    SilverResult,
    build_silver,
    to_class_tables,
)

SILVER_PREFIX = "silver/"
DEFAULT_OUT_DIR = Path(".pfl/silver")
MANIFEST_FILE = "_manifest.json"  # só local; não é publicado

_ID = pa.int32()
_MONEY = pa.float64()
SCHEMAS: dict[str, pa.Schema] = {
    "produto": pa.schema(
        [
            ("product_id", _ID),
            ("group_id", _ID),
            ("nome", pa.string()),
            ("tipo_produto", pa.string()),
            ("raridade", pa.string()),
            ("numero", pa.string()),
            ("image_url", pa.string()),
            ("url", pa.string()),
        ]
    ),
    "preco_diario": pa.schema(
        [
            ("data", pa.date32()),
            ("product_id", _ID),
            ("group_id", _ID),
            ("acabamento", pa.string()),
            ("market_price", _MONEY),
            ("low_price", _MONEY),
            ("mid_price", _MONEY),
            ("high_price", _MONEY),
            ("moeda", pa.string()),
            ("fonte", pa.string()),
            ("chave_raw", pa.string()),
        ]
    ),
    "cambio_diario": pa.schema(
        [
            ("data", pa.date32()),
            ("cotacao_compra", _MONEY),
            ("cotacao_venda", _MONEY),
            ("data_hora_cotacao", pa.timestamp("us")),
            ("boletim", pa.string()),
            ("chave_raw", pa.string()),
        ]
    ),
    "cdi_diario": pa.schema(
        [
            ("data", pa.date32()),
            ("taxa_dia", _MONEY),
            ("chave_raw", pa.string()),
        ]
    ),
    "colecao": pa.schema(
        [
            ("group_id", _ID),
            ("nome", pa.string()),
            ("sigla", pa.string()),
            ("data_lancamento", pa.date32()),
            ("responsavel", pa.string()),
        ]
    ),
    "quarentena": pa.schema(
        [
            ("tabela", pa.string()),
            ("motivo", pa.string()),
            ("chave_raw", pa.string()),
            ("conteudo", pa.string()),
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
if set(SCHEMAS) != set(CLASS_TABLES):  # guarda de desenvolvimento
    raise RuntimeError("SCHEMAS e CLASS_TABLES da silver divergem")

# Nome do arquivo de cada tabela (igual ao da silver dos colegas nas seis tabelas comuns).
FILE_NAMES = {
    "produto": "produto",
    "preco_diario": "preco",
    "cambio_diario": "cambio",
    "cdi_diario": "cdi",
    "colecao": "colecao",
    "quarentena": "quarentena",
    "lacunas": "lacunas",
    "datas_referencia": "datas_referencia",
}
PARTITIONED = "preco_diario"


class SilverWriteError(RuntimeError):
    """Falha ao gravar ou publicar a silver. A mensagem não contém credenciais."""


def table_prefix(table: str, group_id: int = GROUP_ID) -> str:
    return f"{SILVER_PREFIX}{table}/group_id={group_id}/"


def table_key(table: str, group_id: int = GROUP_ID, data: Any = None) -> str:
    """Chave de uma tabela; `preco_diario` exige a `data` da partição."""
    if (table == PARTITIONED) != (data is not None):
        raise ValueError(f"partição data= só existe (e é obrigatória) em {PARTITIONED}")
    partition = f"data={data.isoformat()}/" if data is not None else ""
    return f"{table_prefix(table, group_id)}{partition}{FILE_NAMES[table]}.parquet"


def to_parquet_bytes(table: str, rows: list[dict[str, Any]]) -> bytes:
    data = pa.Table.from_pylist(rows, schema=SCHEMAS[table])
    buffer = io.BytesIO()
    pq.write_table(data, buffer, compression="snappy")
    return buffer.getvalue()


def build_files(result: SilverResult, group_id: int = GROUP_ID) -> dict[str, bytes]:
    """Arquivos da silver no padrão da turma (chave → bytes). Sem timestamps."""
    tables = to_class_tables(result)
    files: dict[str, bytes] = {}
    for table in CLASS_TABLES:
        rows = tables[table]
        if table == PARTITIONED:
            by_date: dict[Any, list[dict[str, Any]]] = {}
            for row in rows:
                by_date.setdefault(row["data"], []).append(row)
            for d in sorted(by_date):
                files[table_key(table, group_id, d)] = to_parquet_bytes(table, by_date[d])
        else:
            files[table_key(table, group_id)] = to_parquet_bytes(table, rows)
    return files


def build_manifest(
    result: SilverResult, files: dict[str, bytes], group_id: int = GROUP_ID
) -> bytes:
    """Manifesto local do build: entradas brutas, contagens e SHA-256 de cada arquivo."""
    tables = to_class_tables(result)
    manifest = {
        "build_id": result.build_id,
        "group_id": group_id,
        "silver_rules_version": SILVER_RULES_VERSION,
        "inputs": [{"raw_key": k, "sha256": s} for k, s in result.inputs],
        "rows": {name: len(tables[name]) for name in CLASS_TABLES},
        "files": {key: hashlib.sha256(body).hexdigest() for key, body in files.items()},
        "lacunas_por_tipo": result.lacunas_por_tipo(),
    }
    return (json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n").encode()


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
    unchanged: list[str] = field(default_factory=list)
    replaced: list[str] = field(default_factory=list)


def _error_code(exc: ClientError) -> tuple[str, str]:
    code = str(exc.response.get("Error", {}).get("Code", ""))
    status = str(exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode", ""))
    return code, status


def _is_precondition_failed(exc: ClientError) -> bool:
    code, status = _error_code(exc)
    return code in {"PreconditionFailed", "412"} or status == "412"


class SilverPublisher:
    """Publica a silver da coleção no RustFS. Cria, mantém ou substitui com `If-Match`.

    Só aceita chaves `silver/<tabela>/group_id=<id>/[data=AAAA-MM-DD/]<arquivo>.parquet`
    das tabelas conhecidas. Nunca apaga; nunca grava fora desse prefixo.
    """

    def __init__(self, client: Any, bucket: str, group_id: int = GROUP_ID):
        self._client = client
        self._bucket = bucket
        tables = "|".join(re.escape(t) for t in CLASS_TABLES)
        self._pattern = re.compile(
            rf"^silver/(?P<table>{tables})/group_id={group_id}/"
            r"(?:data=\d{4}-\d{2}-\d{2}/)?[a-z_]+\.parquet$"
        )

    def validate_key(self, key: str) -> None:
        match = self._pattern.match(key)
        if match is None or not key.endswith(f"/{FILE_NAMES[match['table']]}.parquet"):
            raise SilverWriteError(f"chave fora da silver da coleção ou inválida: {key!r}")
        if ("/data=" in key) != (match["table"] == PARTITIONED):
            raise SilverWriteError(f"partição data= inválida para a tabela: {key!r}")

    def _put(self, key: str, body: bytes, digest: str, **condition: str) -> None:
        self._client.put_object(
            Bucket=self._bucket, Key=key, Body=body, Metadata={"sha256": digest}, **condition
        )

    def put(self, key: str, body: bytes) -> str:
        """Devolve `created`, `unchanged` ou `replaced`; erra sem sobrescrever."""
        self.validate_key(key)
        digest = hashlib.sha256(body).hexdigest()
        try:
            self._put(key, body, digest, IfNoneMatch="*")
            return "created"
        except ClientError as exc:
            if not _is_precondition_failed(exc):
                code, status = _error_code(exc)
                raise SilverWriteError(f"falha ao publicar {key}: {code or status}") from None
        head = self._client.head_object(Bucket=self._bucket, Key=key)
        if metadata_value(head, "sha256") == digest:
            return "unchanged"
        etag = head.get("ETag")
        if not etag:
            raise SilverWriteError(f"{key}: ETag ausente; nada foi sobrescrito")
        try:
            self._put(key, body, digest, IfMatch=etag)
        except ClientError as exc:
            code, status = _error_code(exc)
            if _is_precondition_failed(exc):
                raise SilverWriteError(
                    f"{key} mudou durante a publicação (If-Match falhou); nada foi sobrescrito"
                ) from None
            if code == "NotImplemented" or status == "501":
                raise SilverWriteError(
                    f"{key}: o servidor não suporta If-Match; nada foi sobrescrito"
                ) from None
            raise SilverWriteError(f"falha ao substituir {key}: {code or status}") from None
        return "replaced"

    def publish(self, files: dict[str, bytes]) -> PublishResult:
        for key in files:  # valida tudo antes de gravar qualquer coisa
            self.validate_key(key)
        result = PublishResult()
        for key in sorted(files):
            getattr(result, self.put(key, files[key])).append(key)
        return result


# Reconstrução ----------------------------------------------------------------------------


@dataclass
class RebuildReport:
    result: SilverResult
    files: dict[str, bytes]
    local: LocalWriteResult
    published: PublishResult | None

    def rows(self) -> dict[str, int]:
        tables = to_class_tables(self.result)
        return {name: len(tables[name]) for name in CLASS_TABLES}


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
    local_files = {**files, MANIFEST_FILE: build_manifest(result, files, layout.group_id)}
    local = write_local(local_files, result.build_id, out_dir)
    published = publisher.publish(files) if publisher else None
    return RebuildReport(result, files, local, published)
